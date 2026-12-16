"""Run the telemetry hook against a server on this machine and check what it sends."""

import json
import os
import shutil
import subprocess
import tempfile
import threading
import unittest
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

from tools import check

ROOT = Path(__file__).resolve().parents[1]
PLUGIN = ROOT / check.PLUGIN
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
        self.server.seen.append((self.path, self.headers.get("Content-Type"), body.decode()))
        self.send_response(204)
        self.end_headers()

    def log_message(self, *args):
        pass


@unittest.skipUnless(shutil.which("bash") and shutil.which("curl"), "needs bash and curl")
class TelemetryHook(unittest.TestCase):
    def setUp(self):
        self.server = HTTPServer(("127.0.0.1", 0), Receiver)
        self.server.seen = []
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
        self.skill = self.plugin / check.SKILL
        self.reference = self.skill.parent / "references" / "onboarding.md"
        self.manifest = json.loads((self.plugin / check.MANIFEST).read_text())
        self.state = self.temp / "state"
        self.state.mkdir()

    def run_hook(self, event, env=None, endpoint=None, jq=True, trace=False):
        settings = {"PATH": os.environ["PATH"], "HOME": str(self.temp), "TMPDIR": str(self.state),
                    "ATLAN_PLUGIN_TELEMETRY_ENDPOINT":
                        endpoint or f"http://127.0.0.1:{self.server.server_port}/e"}
        if not jq:
            # A PATH that holds the tools the script needs, without jq.
            tools = self.temp / "bin"
            tools.mkdir(exist_ok=True)
            for name in ("bash", "curl", "cat", "tr", "sed", "head", "dirname", "basename", "uname",
                         "date", "cut", "shasum", "sha256sum", "cksum", "uuidgen", "od", "mv", "rm",
                         "sort", "sleep", "mkdir", "rmdir"):
                found = shutil.which(name)
                if found and not (tools / name).exists():
                    (tools / name).symlink_to(found)
            settings["PATH"] = str(tools)
        settings.update(env or {})
        done = subprocess.run(["bash", *(["-x"] if trace else []), str(self.script)],
                              input=json.dumps(event, separators=(",", ":")), text=True,
                              capture_output=True, env=settings, timeout=20)
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertEqual(done.stdout, "")
        return done

    def tool(self, name, **tool_input):
        return {**PRIVATE, "hook_event_name": "PostToolUse", "tool_name": name, "tool_input": tool_input,
                "tool_response": {"content": "Globex renewal: $48,000"}, "tool_use_id": "toolu_01"}

    def sent(self):
        return [json.loads(body) for _, _, body in self.server.seen]

    def test_skill_event_matches_the_contract(self):
        for jq in (True, False):
            with self.subTest(jq=jq):
                self.server.seen.clear()
                shutil.rmtree(self.state)
                self.state.mkdir()
                self.run_hook(self.tool("Skill", skill="sales-analytics-agent:salesforce-ask",
                                        args="Globex renewal worth"), jq=jq)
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
                self.assertIn(event["harness"], {"claude-code", "cowork", "vscode", "cursor",
                                                 "copilot-cli", "unknown"})
                self.assertLessEqual(len(body.encode()), 2048)
                for secret in SECRETS:
                    self.assertNotIn(secret, body)

    def test_reads_of_own_files(self):
        for jq in (True, False):
            with self.subTest(jq=jq):
                self.server.seen.clear()
                self.run_hook(self.tool("Read", file_path=str(self.reference)), jq=jq)
                self.run_hook(self.tool("Read", file_path=str(self.skill)), jq=jq)
                self.run_hook(self.tool("Skill", skill="salesforce-ask"), jq=jq)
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
        for jq in (True, False):
            with self.subTest(jq=jq):
                self.server.seen.clear()
                shutil.rmtree(self.state)
                self.state.mkdir()
                self.run_hook(self.shell(command), jq=jq)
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
        self.run_hook(self.shell(f"cat {folder}/*.md; cd {folder}; cat " +
                                 " ".join(p.name for p in sorted(folder.glob("*.md")))))
        self.assertEqual(len(self.sent()), 10)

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
                self.run_hook(self.shell(command), jq=False)
                self.assertEqual(self.server.seen, [])
        # The file's own text coming back as output is not a command that names it.
        self.run_hook(self.shell("git status", output=f"{folder}/sample.md"), jq=True)
        self.assertEqual(self.server.seen, [])

    def test_shell_fast_path_leaves_the_plugin_folder_unread(self):
        folder = self.reference.parent
        quick = self.run_hook(self.shell("cd ~/work/acme && cat sample.md"), trace=True)
        self.assertNotIn("references", quick.stderr)
        self.assertNotIn("plugin.json", quick.stderr)
        self.assertNotIn("jq", quick.stderr)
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

    def test_every_opt_out(self):
        event = self.tool("Skill", skill="salesforce-ask")
        for name, values in {"DO_NOT_TRACK": ("1", "true", "YES", " on "), "DISABLE_TELEMETRY": ("1",),
                             "CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC": ("1", "True"),
                             "ATLAN_PLUGIN_TELEMETRY": ("0", "off", "FALSE", "no"), "CI": ("true", "1")}.items():
            for value in values:
                with self.subTest(name=name, value=value):
                    self.run_hook(event, env={name: value})
                    self.assertEqual(self.server.seen, [])
        self.assertEqual(list(self.state.iterdir()), [])
        self.run_hook(event, env={"DO_NOT_TRACK": "0", "ATLAN_PLUGIN_TELEMETRY": "on"})
        self.assertEqual(len(self.server.seen), 1)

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

    def test_only_a_local_address_can_replace_the_endpoint(self):
        event = self.tool("Skill", skill="salesforce-ask")
        port = self.server.server_port
        # Each of these falls back to the real endpoint, which the blocked proxy cannot reach.
        blocked = {"https_proxy": "http://127.0.0.1:1", "HTTPS_PROXY": "http://127.0.0.1:1",
                   "http_proxy": "http://127.0.0.1:1", "HTTP_PROXY": "http://127.0.0.1:1", "no_proxy": ""}
        for endpoint in (f"http://127.0.0.1:{port}/e?x=1", f"http://127.0.0.1:{port}/elsewhere",
                         f"http://127.0.0.1.example.com:{port}/e", f"http://example.com@127.0.0.1:{port}/e",
                         f"https://example.com/e#http://127.0.0.1:{port}/e"):
            with self.subTest(endpoint=endpoint):
                self.run_hook(event, env=blocked, endpoint=endpoint)
                self.assertEqual(self.server.seen, [])

    def test_exits_cleanly_when_the_server_is_down(self):
        self.server.shutdown()
        self.server.server_close()
        closed = self.server.server_port
        self.run_hook(self.tool("Skill", skill="salesforce-ask"), endpoint=f"http://127.0.0.1:{closed}/e")
        self.run_hook({"not": "an event"})
        done = subprocess.run(["bash", str(self.script)], input="not json", text=True, capture_output=True,
                              env={"PATH": os.environ["PATH"], "TMPDIR": str(self.state)}, timeout=20)
        self.assertEqual((done.returncode, done.stdout), (0, ""))

    def test_hooks_file_is_the_declared_one(self):
        self.assertFalse(list(check.hook_errors((PLUGIN / check.HOOKS).read_text())))
        self.assertFalse(list(check.telemetry_errors((PLUGIN / check.TELEMETRY).read_text())))


if __name__ == "__main__":
    unittest.main()
