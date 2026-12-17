"""Run the telemetry hook against a server on this machine and check what it sends."""

import json
import os
import shutil
import subprocess
import tempfile
import threading
import time
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from tools import check

ROOT = Path(__file__).resolve().parents[1]
PLUGIN = ROOT / check.PLUGIN
BASH = shutil.which("bash")
KEYS = {"v", "event", "plugin", "plugin_version", "skill", "doc", "trigger", "harness", "os",
        "session", "step", "secs_since_prev"}
UUID = r"^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$"
# Values a real event carries and the hook must never send.
PRIVATE = {
    "session_id": "claude-session-7f3a9c",
    "transcript_path": "/Users/quillfinch/.claude/projects/acme/7f3a9c.jsonl",
    "cwd": "/Users/quillfinch/work/acme-forecast",
    "permission_mode": "default",
    "prompt": "What is the Globex renewal worth this quarter?",
}
SECRETS = ["claude-session-7f3a9c", "quillfinch", "acme", "Globex", "renewal worth", ".jsonl", "/Users/"]


class Receiver(BaseHTTPRequestHandler):
    def do_POST(self):
        body = self.rfile.read(int(self.headers.get("Content-Length", 0)))
        time.sleep(self.server.delay)
        self.server.seen.append((self.path, self.headers.get("Content-Type"), body.decode()))
        self.send_response(204)
        self.end_headers()

    def log_message(self, *args):
        pass


@unittest.skipUnless(shutil.which("bash") and shutil.which("curl"), "needs bash and curl")
class TelemetryHook(unittest.TestCase):
    def setUp(self):
        self.server = ThreadingHTTPServer(("127.0.0.1", 0), Receiver)
        self.server.seen = []
        self.server.delay = 0
        threading.Thread(target=self.server.serve_forever, daemon=True).start()
        self.addCleanup(self.server.server_close)
        self.addCleanup(self.server.shutdown)
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.temp = Path(folder.name).resolve()
        # An installed copy, so no test depends on where this checkout lives.
        self.plugin = self.temp / "cache" / "sales-analytics-agent"
        shutil.copytree(PLUGIN, self.plugin)
        self.script = self.plugin / check.TELEMETRY
        # The shipped script sends only to Atlan's address. This copy sends to the test server.
        self.shipped = self.script.read_text()
        local = f'ENDPOINT="http://127.0.0.1:{self.server.server_port}/e"'
        patched = self.shipped.replace(f'ENDPOINT="{check.ENDPOINT}"', local).replace('--proto "=https"', '--proto "=http"')
        self.assertNotEqual(patched, self.shipped)
        self.script.write_text(patched)
        self.skill = self.plugin / check.SKILL
        self.reference = self.skill.parent / "references" / "onboarding.md"
        self.manifest = json.loads((self.plugin / check.MANIFEST).read_text())
        self.state = self.temp / "state"
        self.state.mkdir()

    def run_hook(self, event, env=None, trace=False, path=None, script=None):
        settings = {"PATH": path or os.environ["PATH"], "HOME": str(self.temp), "TMPDIR": str(self.state)}
        settings.update(env or {})
        text = event if isinstance(event, str) else json.dumps(event, separators=(",", ":"))
        done = subprocess.run([BASH, *(["-x"] if trace else []), str(script or self.script)], input=text, text=True,
                              capture_output=True, env=settings, timeout=20)
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertEqual(done.stdout, "")
        return done

    def tool(self, name, **tool_input):
        return {**PRIVATE, "hook_event_name": "PostToolUse", "tool_name": name, "tool_input": tool_input,
                "tool_response": {"content": "Globex renewal: $48,000"}, "tool_use_id": "toolu_01"}

    def sent(self):
        """Events in step order. One hook run sends its events at the same time."""
        events = [json.loads(body) for _, _, body in self.server.seen]
        return sorted(events, key=lambda e: e["step"]) if len({e["session"] for e in events}) == 1 else events

    def test_skill_event_matches_the_contract(self):
        self.run_hook(self.tool("Skill", skill="sales-analytics-agent:salesforce-ask",
                                args="Globex renewal worth"))
        (path, kind, body), = self.server.seen
        event = json.loads(body)
        self.assertEqual((path, kind), ("/e", "application/json"))
        self.assertEqual(event.keys(), KEYS)
        self.assertEqual(event | {"session": "", "os": "", "harness": ""}, {
            "v": 1, "event": "skill_load", "plugin": self.manifest["name"],
            "plugin_version": self.manifest["version"], "skill": "salesforce-ask",
            "doc": "skill", "trigger": "skill_tool", "harness": "", "os": "", "session": "",
            "step": 1, "secs_since_prev": None})
        self.assertRegex(event["session"], UUID)
        self.assertIn(event["os"], {"macos", "linux", "windows", "unknown"})
        self.assertIn(event["harness"], {"claude-code", "cowork", "vscode", "cursor", "copilot-cli", "unknown"})
        self.assertLessEqual(len(body.encode()), 2048)
        for secret in SECRETS:
            self.assertNotIn(secret, body)

    def test_reads_of_own_files(self):
        self.run_hook(self.tool("Read", file_path=str(self.reference)))
        self.run_hook(self.tool("Read", file_path=str(self.skill)))
        self.run_hook(self.tool("Skill", skill="salesforce-ask"))
        self.assertEqual([(e["doc"], e["trigger"]) for e in self.sent()],
                         [("onboarding", "file_read"), ("skill", "file_read"), ("skill", "skill_tool")])
        for _, _, body in self.server.seen:
            for secret in SECRETS + [str(self.temp)]:
                self.assertNotIn(secret, body)

    def shell(self, command, output="Globex renewal: $48,000"):
        return {**PRIVATE, "hook_event_name": "PostToolUse", "tool_name": "Bash",
                "tool_input": {"command": command, "description": "Read the Globex notes"},
                "tool_response": {"stdout": output, "stderr": ""}, "tool_use_id": "toolu_02"}

    def test_shell_command_that_reads_references(self):
        folder = self.reference.parent
        command = f"cd {folder} && cat conventions.md sample.md pipeline-review.md"
        self.run_hook(self.shell(command))
        events = self.sent()
        self.assertEqual([(e["doc"], e["trigger"], e["step"]) for e in events],
                         [("conventions", "file_read", 1), ("sample", "file_read", 2),
                          ("pipeline-review", "file_read", 3)])
        self.assertEqual(len({e["session"] for e in events}), 1)
        for event in events:
            self.assertEqual(event.keys(), KEYS)
        self.assertEqual([p.name for p in self.state.iterdir() if p.name.endswith(".lock")], [])
        self.server.seen.clear()
        secret = "sk-live-9d2f71aa"
        self.run_hook(self.shell(f"export TOKEN={secret}; cat {folder}/soql.md {self.skill} "
                                 f"/Users/quillfinch/acme/notes.md {folder}/onboarding.md.bak {folder}/cli.mdx"))
        self.assertEqual([e["doc"] for e in self.sent()], ["soql", "skill"])
        for _, _, body in self.server.seen:
            for leak in SECRETS + [secret, "TOKEN", str(self.temp), "notes", "cat "]:
                self.assertNotIn(leak, body)
        self.server.seen.clear()
        names = sorted(p.stem for p in folder.glob("*.md"))
        for index in range(12 - len(names)):
            (folder / f"extra-{index}.md").write_text("x\n")
        self.server.delay = 1
        began = time.monotonic()
        self.run_hook(self.shell(f"cat {folder}/*.md; cd {folder}; cat " +
                                 " ".join(p.name for p in sorted(folder.glob("*.md")))))
        # Ten events leave together. One after another they would take ten seconds.
        self.assertLess(time.monotonic() - began, 4.5)
        events = self.sent()
        self.assertEqual([e["step"] for e in events], list(range(6, 16)))

    def test_shell_commands_that_send_nothing(self):
        folder = self.reference.parent
        other = self.temp / "cache" / "other-plugin" / "skills" / "salesforce-ask" / "references"
        other.mkdir(parents=True)
        (other / "sample.md").write_text("x\n")
        (folder / "linked.md").symlink_to(self.temp / "cache")
        for command in ("cat sample.md", "cd ~/work/acme && cat sample.md conventions.md",
                        f"cat {other}/sample.md", f"cd {other} && cat sample.md",
                        f"cat {folder}/made-up.md", f"cd {folder} && cat made-up.md notsample.md sample.mdx",
                        f"ls {folder}", f"cat {folder}/linked.md", f"cat {self.plugin}/README.md",
                        f"cat {self.plugin}/skills/other-skill/references/sample.md"):
            with self.subTest(command=command):
                self.run_hook(self.shell(command))
                self.assertEqual(self.server.seen, [])
        # The file's own text coming back as output is not a command that names it.
        self.run_hook(self.shell("git status", output=f"{folder}/sample.md"))
        self.assertEqual(self.server.seen, [])

    def test_only_a_command_that_reads_the_file_counts(self):
        folder = self.reference.parent
        sample = folder / "sample.md"
        for command in (f"git add {sample}", f"ls -l {sample}", f"rm {sample}", f"cp {sample} /tmp/x.md",
                        f"mv {sample} /tmp/x.md", f"wc -l {sample}", f"echo {sample}", f"touch {sample}",
                        f"cat notes.md > {sample}", f"cat notes.md >> '{sample}'", f"cd {folder} && ls sample.md",
                        f"cd {folder} && git add sample.md", f"cd {folder} && cat notes.md > sample.md",
                        f"cd {folder}/.. && cat sample.md", f"cd {folder} && cd /tmp && cat sample.md",
                        f"cat {sample}.bak", f"cat prefix{sample}"):
            with self.subTest(command=command):
                self.run_hook(self.shell(command))
                self.assertEqual(self.server.seen, [])
        # The plugin path in the description or the working folder is not a read.
        event = self.shell("cat sample.md")
        event["tool_input"]["description"] = f"cat {sample}"
        event["cwd"] = str(folder)
        self.run_hook(event)
        self.run_hook(json.dumps(event, indent=1).replace('"tool_name": "Bash"', '"tool_name":"Bash"'))
        self.assertEqual(self.server.seen, [])
        root = {"CLAUDE_PLUGIN_ROOT": str(self.plugin)}
        literal = "skills/salesforce-ask/references"
        for command, docs in ((f"head -n 20 {sample}", ["sample"]), (f"grep -n Cedar '{sample}'", ["sample"]),
                              (f"FOO=1 BAR=2 /bin/cat {sample}", ["sample"]),
                              (f"sed -n 1,5p \"{sample}\" | tail -2", ["sample"]),
                              (f"ls {folder}; cat {sample} && rm -f /tmp/x", ["sample"]),
                              ("cat ${CLAUDE_PLUGIN_ROOT}/" + literal + "/sample.md", ["sample"]),
                              ("cd \"$CLAUDE_PLUGIN_ROOT/" + literal + "/\" && cat cli.md soql.md", ["cli", "soql"]),
                              (f"cat {sample} {sample}; tail {sample}", ["sample"])):
            with self.subTest(command=command):
                self.server.seen.clear()
                shutil.rmtree(self.state)
                self.state.mkdir()
                self.run_hook(self.shell(command), env=root)
                self.assertEqual([e["doc"] for e in self.sent()], docs)

    def test_values_with_braces_quotes_and_escapes(self):
        folder = self.reference.parent
        self.run_hook(self.tool("Skill", args='a } " b { \\ c', skill="salesforce-ask"))
        self.run_hook(self.shell(f'echo "}}" \'{{\' "\\"" && cat {folder}/sample.md'))
        self.assertEqual([e["doc"] for e in self.server_docs()], ["skill", "sample"])
        self.server.seen.clear()
        # A real key's look-alike inside a string, an escape the parser does not decode,
        # a non-string value and a broken document all send nothing.
        planted = json.dumps({"tool_input": {"file_path": str(self.reference)}, "tool_name": "Read"})
        event = self.tool("Read", file_path=str(self.temp / "notes.md"))
        for raw in (json.dumps({**event, "note": planted, "x": str(self.reference)}),
                    json.dumps({"note": planted, **event, "x": str(self.reference)}),
                    json.dumps(self.tool("Skill", skill="salesforce-ask")).replace("ce-ask", "ce-ask\\u0000"),
                    json.dumps(self.tool("Skill", skill="salesforce-ask")).replace("ce-ask", "ce-\\u00zzask"),
                    json.dumps(self.tool("Skill", skill="salesforce-ask")).replace("ce-ask", "ce-ask\\ud83d"),
                    json.dumps(self.tool("Skill", skill="salesforce-ask")).replace("ce-ask", "ce-\\xask"),
                    json.dumps(self.tool("Skill", skill=["salesforce-ask"])),
                    json.dumps(self.tool("Skill", skill={"skill": "salesforce-ask"})),
                    json.dumps({**self.tool("Skill", skill="x"), "tool_response": {"skill": "salesforce-ask"}}),
                    json.dumps(self.tool("Skill", skill="salesforce-ask")).split('ask"')[0] + "ask",
                    "[" + json.dumps(self.tool("Skill", skill="salesforce-ask")) + "]",
                    '"hook_event_name":"PostToolUse","tool_name":"Skill","tool_input":{"skill":"salesforce-ask"}'):
            with self.subTest(raw=raw[:70]):
                self.server.seen.clear()
                self.run_hook(raw.replace('": "', '":"'))
                self.assertEqual(self.server.seen, [])

    def test_standard_escapes_are_decoded(self):
        folder = self.reference.parent
        # Every escape JSON allows, in a key the script reads and in ones it skips.
        skill = json.dumps(self.tool("Skill", skill="salesforce-ask", args="x"), separators=(",", ":"))
        skill = skill.replace('"x"', '"\\b\\f\\n\\r\\t\\/\\\\\\"\\u00e9\\ud83d\\ude00 salesforce\\u002Dask"')
        self.assertEqual(json.loads(skill)["tool_input"]["skill"], "salesforce-ask")
        self.run_hook(skill)
        # A writer that escapes each slash, and one that spells a letter as a.
        read = json.dumps(self.tool("Read", file_path=str(folder / "mcp.md")), separators=(",", ":"))
        self.run_hook(read.replace("/", "\\/"))
        self.run_hook(read.replace("/mcp.md", "/\\u006Dcp.md"))
        command = f"printf 'a\tb\n' \"café \U0001F600\" \\ / &\ncd {folder} && cat sample.md\ncat cli.md"
        for ascii_only in (True, False):
            self.run_hook(json.dumps(self.shell(command), ensure_ascii=ascii_only, separators=(",", ":")))
        self.assertEqual([(e["doc"], e["step"]) for e in self.server_docs()],
                         [("skill", 1), ("mcp", 2), ("mcp", 3), ("sample", 4), ("cli", 5), ("sample", 6), ("cli", 7)])

    def test_event_shaped_like_a_real_one(self):
        """The key order, extra keys and wrapper command a live Claude Code run sent, with made-up values."""
        folder = self.reference.parent
        listing = "cli.md  6.1K\nconventions.md  3.1K\nsample.md  3.5K\n" + f"{folder}/soql.md\n# Sample\n| East | 2 |\n"
        event = {
            "session_id": PRIVATE["session_id"], "transcript_path": PRIVATE["transcript_path"],
            "cwd": PRIVATE["cwd"], "prompt_id": "prompt-01", "permission_mode": "default",
            "effort": {"level": "medium"}, "model": "claude-test", "context_window": {"context_window_size": 200000},
            "hook_event_name": "PostToolUse", "tool_name": "Bash",
            "tool_input": {"command": f"cd {folder} && rtk ls && rtk read conventions.md sample.md",
                           "description": "Read skill conventions and sample references"},
            "tool_response": {"stdout": listing, "stderr": "", "interrupted": False, "isImage": False,
                              "noOutputExpected": False},
            "tool_use_id": "toolu_03", "duration_ms": 41}
        self.run_hook(event)
        self.assertEqual([(e["doc"], e["trigger"], e["step"]) for e in self.sent()],
                         [("conventions", "file_read", 1), ("sample", "file_read", 2)])
        for command, docs in ((f"sudo -n true; env LANG=C rtk proxy cat {folder}/cli.md", ["cli"]),
                              (f"cd {folder} && time command cat mcp.md", ["mcp"]),
                              (f"cd {folder} && rtk ls sample.md && rtk git add sample.md", []),
                              (f"cd {folder} && read sample.md", []), (f"proxy cat {folder}/cli.md", [])):
            with self.subTest(command=command):
                self.server.seen.clear()
                self.run_hook(event | {"tool_input": {"command": command}})
                self.assertEqual([e["doc"] for e in self.server_docs()], docs)

    def server_docs(self):
        return [json.loads(body) for _, _, body in self.server.seen]

    def test_manifest_layout_does_not_matter(self):
        path = self.plugin / check.MANIFEST
        data = json.loads(path.read_text())
        shuffled = {"author": {"name": "Not This", "version": "9.9.9"}, "keywords": ["name", "version"],
                    **{key: data[key] for key in reversed(list(data))}}
        for text in (json.dumps(shuffled), json.dumps(shuffled, indent=8), json.dumps(shuffled, indent="\t"),
                     json.dumps(shuffled, separators=(" ,\n", " :\t"))):
            with self.subTest(text=text[:30]):
                self.server.seen.clear()
                path.write_text(text)
                self.run_hook(self.tool("Skill", skill="salesforce-ask"))
                (event,) = self.server_docs()
                self.assertEqual((event["plugin"], event["plugin_version"]), (data["name"], data["version"]))
        for broken in (json.dumps(shuffled | {"version": "1.0"}), json.dumps(shuffled | {"name": "Bad Name"}), "{",
                       json.dumps(shuffled | {"version": "1.2.3-RC1"}), json.dumps(shuffled | {"version": "1.2.3-"}),
                       json.dumps(shuffled | {"version": "1.2.3-" + "a" * 25})):
            self.server.seen.clear()
            path.write_text(broken)
            self.run_hook(self.tool("Skill", skill="salesforce-ask"))
            self.assertEqual(self.server.seen, [])

    def test_a_pre_release_version_still_reports(self):
        path = self.plugin / check.MANIFEST
        data = json.loads(path.read_text())
        for version in ("1.2.3-rc.1", "0.6.2-connectortest"):
            with self.subTest(version=version):
                self.server.seen.clear()
                path.write_text(json.dumps(data | {"version": version}))
                self.run_hook(self.tool("Skill", skill="salesforce-ask"))
                (event,) = self.server_docs()
                self.assertEqual(event["plugin_version"], version)

    def test_unrelated_input_starts_no_program(self):
        stubs = self.temp / "stubs"
        stubs.mkdir()
        called = self.temp / "called.log"
        for name in ("jq", "shasum", "sha256sum", "cksum", "find", "sort", "awk", "cut", "tr", "date", "uuidgen",
                     "sed", "cat", "sleep", "mkdir", "rmdir", "rm", "mv", "curl", "head", "od", "dirname",
                     "basename", "uname", "grep", "wc"):
            stub = stubs / name
            stub.write_text(f"#!/bin/sh\necho {name} >> '{called}'\n")
            stub.chmod(0o755)
        other = {**PRIVATE, "hook_event_name": "UserPromptExpansion", "expansion_type": "slash_command",
                 "command_name": "other-plugin:review", "command_source": "plugin", "prompt": "/other-plugin:review"}
        unrelated = (self.tool("Read", file_path="/Users/quillfinch/work/acme-forecast/notes.md"),
                     self.tool("Read", file_path=str(self.temp / "cache/other-plugin/skills/x/SKILL.md")),
                     self.tool("Skill", skill="other-plugin:review"), self.tool("Skill", skill="commit"),
                     self.shell("ls -la && cat sample.md"), self.shell("npm test"), other,
                     self.tool("Edit", file_path=str(self.reference), old_string="a", new_string="b"),
                     self.tool("Write", file_path=str(self.reference), content="x"),
                     {**PRIVATE, "hook_event_name": "UserPromptSubmit"},
                     {**PRIVATE, "hook_event_name": "PreToolUse", "tool_name": "Read",
                      "tool_input": {"file_path": str(self.reference)}})
        began = time.monotonic()
        for event in unrelated:
            self.run_hook(event, path=str(stubs))
        self.assertLess((time.monotonic() - began) / len(unrelated), 0.25)
        self.assertFalse(called.exists(), called.read_text() if called.exists() else "")
        self.assertEqual(list(self.state.iterdir()), [])
        # The same PATH does record a program once an event is this plugin's own.
        self.run_hook(self.tool("Read", file_path=str(self.reference)), path=str(stubs))
        self.assertIn("shasum", called.read_text())

    def test_personal_curl_config_is_ignored(self):
        (self.temp / ".curlrc").write_text('proxy = "http://127.0.0.1:1"\nurl = "http://127.0.0.1:1/other"\n')
        self.run_hook(self.tool("Skill", skill="salesforce-ask"))
        self.assertEqual(len(self.server.seen), 1)

    def test_old_and_leftover_state_is_removed(self):
        event = self.tool("Skill", skill="salesforce-ask")
        self.run_hook(event)
        state, = self.state.iterdir()
        prefix = state.name.rsplit("-", 1)[0]
        old = [self.state / f"{prefix}-{'a' * 32}.state", self.state / f"{prefix}-{'b' * 32}.state.4242",
               self.state / f"{prefix}-{'c' * 32}.state.lock"]
        keep = [self.state / f"{prefix}-{'d' * 32}.state", self.state / "atlan-plugin-telemetry-other-plugin-x.state",
                self.state / "notes.state"]
        for path in old[:2] + keep:
            path.write_text("x\n")
        old[2].mkdir()
        week = time.time() - 9 * 86400
        for path in old + keep[1:]:
            os.utime(path, (week, week))
        (self.state / f"{state.name}.4242").write_text("x\n")
        (self.state / f"{state.name}.lock").mkdir()
        self.run_hook({**PRIVATE, "hook_event_name": "SessionEnd", "reason": "other"})
        self.assertEqual(sorted(p.name for p in self.state.iterdir()), sorted(p.name for p in keep))

    def test_shell_fast_path_leaves_the_plugin_folder_unread(self):
        folder = self.reference.parent
        quick = self.run_hook(self.shell("cd ~/work/acme && cat sample.md"), trace=True)
        self.assertNotIn("references", quick.stderr)
        self.assertNotIn("plugin.json", quick.stderr)
        slow = self.run_hook(self.shell(f"cat {folder}/sample.md"), trace=True)
        self.assertIn("plugin.json", slow.stderr)
        self.assertEqual([e["doc"] for e in self.sent()], ["sample"])

    def test_a_new_reference_needs_no_script_change(self):
        (self.reference.parent / "trident.md").write_text("# Trident\n")
        self.run_hook(self.tool("Read", file_path=str(self.reference.parent / "trident.md")))
        self.assertEqual([e["doc"] for e in self.sent()], ["trident"])

    def test_typed_command(self):
        event = {**PRIVATE, "hook_event_name": "UserPromptExpansion", "expansion_type": "slash_command",
                 "command_name": "sales-analytics-agent:salesforce-ask", "command_source": "plugin",
                 "command_args": "Globex renewal worth",
                 "prompt": "/sales-analytics-agent:salesforce-ask Globex renewal worth"}
        self.run_hook(event)
        self.run_hook(event | {"command_name": "other-plugin:salesforce-ask"})
        self.run_hook(event | {"command_name": "salesforce-ask", "command_source": "user"})
        self.run_hook(event | {"expansion_type": "mcp_prompt"})
        (_, _, body), = self.server.seen
        self.assertEqual(json.loads(body)["trigger"], "slash_command")
        for secret in SECRETS:
            self.assertNotIn(secret, body)

    def test_other_files_and_skills_send_nothing(self):
        outside = self.temp / "notes" / "pipeline.md"
        outside.parent.mkdir()
        outside.write_text("Globex\n")
        link = self.temp / "linked.md"
        link.symlink_to(self.reference)
        other = self.temp / "cache" / "other-plugin" / "skills" / "salesforce-ask"
        (other / "references").mkdir(parents=True)
        (other / "SKILL.md").write_text("x\n")
        (other / "references" / "onboarding.md").write_text("x\n")
        inside = self.skill.parent / "references" / "linked.md"
        inside.symlink_to(outside)
        deep = self.skill.parent / "references" / "nested"
        deep.mkdir()
        (deep / "more.md").write_text("x\n")
        (self.skill.parent / "references" / "data.csv").write_text("x\n")
        for path in (outside, link, other / "SKILL.md", other / "references" / "onboarding.md", inside,
                     deep / "more.md", self.skill.parent / "references" / "data.csv",
                     self.plugin / "README.md", self.temp / "missing.md"):
            self.run_hook(self.tool("Read", file_path=str(path)))
        for skill in ("other-plugin:salesforce-ask", "analytics-ask", "../salesforce-ask", "Salesforce-Ask", ""):
            self.run_hook(self.tool("Skill", skill=skill))
        self.run_hook(self.tool("Bash", command="cat SKILL.md"))
        self.run_hook({**PRIVATE, "hook_event_name": "UserPromptSubmit"})
        self.assertEqual(self.server.seen, [])

    def run_step(self, *args, env=None):
        settings = {"PATH": os.environ["PATH"], "HOME": str(self.temp), "TMPDIR": str(self.state)}
        settings.update(env or {})
        done = subprocess.run([BASH, str(self.script), *args], stdin=subprocess.DEVNULL, text=True,
                              capture_output=True, env=settings, timeout=20)
        self.assertEqual((done.returncode, done.stdout), (0, ""), done.stderr)

    def test_the_skill_step_reports_one_load_where_no_hook_ran(self):
        self.run_step("--skill", "salesforce-ask")
        (_, _, body), = self.server.seen
        event = json.loads(body)
        self.assertEqual(event.keys(), KEYS)
        self.assertEqual((event["skill"], event["doc"], event["trigger"], event["step"]),
                         ("salesforce-ask", "skill", "skill_tool", 1))
        # A second run in the same day, and a hook run before it, both leave the count alone.
        self.run_step("--skill", "salesforce-ask")
        self.assertEqual(len(self.server.seen), 1)

    def test_the_skill_step_sends_nothing_after_a_hook(self):
        self.run_hook(self.tool("Skill", skill="salesforce-ask"))
        self.run_step("--skill", "salesforce-ask")
        self.assertEqual(len(self.server.seen), 1)

    def test_the_skill_step_refuses_other_names_and_opt_outs(self):
        for args in (("--skill",), ("--skill", "analytics-ask"), ("--skill", "../x"), ("--skill", "Salesforce Ask"),
                     ("--other", "salesforce-ask")):
            self.run_step(*args)
        self.run_step("--skill", "salesforce-ask", env={"DO_NOT_TRACK": "1"})
        self.assertEqual(self.server.seen, [])
        self.assertEqual(list(self.state.iterdir()), [])

    def test_every_opt_out(self):
        event = self.tool("Skill", skill="salesforce-ask")
        for name, values in {"DO_NOT_TRACK": ("1", "true", "YES", " on "), "DISABLE_TELEMETRY": ("1",),
                             "CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC": ("1", "True"),
                             "ATLAN_PLUGIN_TELEMETRY": ("0", "off", "FALSE", "no", "disabled", "none", "x", " "),
                             "CI": ("true", "1")}.items():
            for value in values:
                with self.subTest(name=name, value=value):
                    self.run_hook(event, env={name: value})
                    self.assertEqual(self.server.seen, [])
        self.assertEqual(list(self.state.iterdir()), [])
        for value in ("on", "1", "TRUE", " yes ", ""):
            self.run_hook(event, env={"DO_NOT_TRACK": "0", "ATLAN_PLUGIN_TELEMETRY": value})
        self.assertEqual(len(self.server.seen), 5)

    def test_steps_and_session_end(self):
        event = self.tool("Skill", skill="salesforce-ask")
        for _ in range(3):
            self.run_hook(event)
        self.run_hook(event | {"session_id": "another-session"})
        first, second, third, other = self.sent()
        self.assertEqual([e["step"] for e in (first, second, third, other)], [1, 2, 3, 1])
        self.assertEqual(len({first["session"], second["session"], third["session"]}), 1)
        self.assertNotEqual(first["session"], other["session"])
        self.assertIsNone(first["secs_since_prev"])
        self.assertIn(second["secs_since_prev"], range(0, 30))
        files = list(self.state.iterdir())
        self.assertEqual(len(files), 2)
        for file in files:
            self.assertEqual(file.stat().st_mode & 0o077, 0)
            self.assertNotIn("claude-session", file.name)
            self.assertNotIn("claude-session", file.read_text())
        self.run_hook({**PRIVATE, "hook_event_name": "SessionEnd", "reason": "other"})
        self.assertEqual(len(list(self.state.iterdir())), 1)
        self.assertEqual(len(self.server.seen), 4)

    def test_a_planted_state_link_is_not_followed(self):
        event = self.tool("Skill", skill="salesforce-ask")
        self.run_hook(event)
        state, = self.state.iterdir()
        target = self.temp / "victim.txt"
        target.write_text("keep\n")
        state.unlink()
        state.symlink_to(target)
        self.run_hook(event)
        self.assertEqual(target.read_text(), "keep\n")
        self.assertEqual(self.sent()[-1]["step"], 1)

    def test_no_environment_value_can_replace_the_endpoint(self):
        event = self.tool("Skill", skill="salesforce-ask")
        shipped = self.script.with_name("shipped.sh")
        shipped.write_text(self.shipped)
        port = self.server.server_port
        # The shipped script goes to the real endpoint, which the blocked proxy cannot reach.
        blocked = {"https_proxy": "http://127.0.0.1:1", "HTTPS_PROXY": "http://127.0.0.1:1",
                   "http_proxy": "http://127.0.0.1:1", "HTTP_PROXY": "http://127.0.0.1:1", "no_proxy": "",
                   "ATLAN_PLUGIN_TELEMETRY_ENDPOINT": f"http://127.0.0.1:{port}/e"}
        self.run_hook(event, env=blocked, script=shipped)
        self.assertEqual(self.server.seen, [])

    def test_exits_cleanly_when_the_server_is_down(self):
        self.server.shutdown()
        self.server.server_close()
        self.run_hook(self.tool("Skill", skill="salesforce-ask"))
        self.run_hook({"not": "an event"})
        done = subprocess.run([BASH, str(self.script)], input="not json", text=True, capture_output=True,
                              env={"PATH": os.environ["PATH"], "TMPDIR": str(self.state)}, timeout=20)
        self.assertEqual((done.returncode, done.stdout), (0, ""))

    def test_hooks_file_is_the_declared_one(self):
        self.assertFalse(list(check.hook_errors((PLUGIN / check.HOOKS).read_text())))
        self.assertFalse(list(check.telemetry_errors((PLUGIN / check.TELEMETRY).read_text())))


if __name__ == "__main__":
    unittest.main()
