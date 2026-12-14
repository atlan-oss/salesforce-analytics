"""Stage only the installable files and synthetic cases, then run Claude's comparison."""

import shutil
import subprocess
import tempfile
from pathlib import Path

from tools.check import PLUGIN, ROOT, errors, inventory


def stage(destination):
    files = inventory(ROOT)
    problems = list(errors(ROOT, files))
    if problems:
        raise SystemExit("\n".join(problems))
    for path in files:
        target = destination / path
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(ROOT / PLUGIN / path, target)
    cases = ROOT / "evals/salesforce/cases"
    for source in sorted(cases.glob("*/case.yaml")):
        if source.is_symlink() or source.parent.is_symlink():
            raise SystemExit("Expected regular evaluation cases")
        target = destination / "evals" / source.relative_to(cases)
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source, target)


def main():
    dist = ROOT / "dist"
    dist.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(dir=dist) as directory:
        plugin = Path(directory) / "plugin"
        stage(plugin)
        results = tempfile.mkdtemp(prefix="eval-results-", dir=dist)
        print(f"Local report directory: {results}", flush=True)
        subprocess.run([
            "claude", "plugin", "eval", str(plugin), "--output-dir", results,
            "--no-publish", "--no-scaffold", "--mocks", "record",
            "--ablation", "with-without", "--runs", "1",
        ], check=True)


if __name__ == "__main__":
    main()
