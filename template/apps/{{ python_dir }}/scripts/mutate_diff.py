"""Run diff-scoped mutation tests on changed Python source files."""

from __future__ import annotations

import subprocess
import sys


def _changed_src_files() -> list[str]:
    for ref in ("origin/main...", "HEAD~1"):
        proc = subprocess.run(
            ["git", "diff", "--name-only", ref, "--", "src/"],
            capture_output=True,
            text=True,
            check=False,
        )
        if proc.returncode == 0:
            return [line.strip() for line in proc.stdout.splitlines() if line.endswith(".py")]
    return []


def main() -> int:
    changed = _changed_src_files()
    if not changed:
        print("No changed src/*.py files relative to base; skipping diff mutation run.")
        return 0
    return subprocess.call(["uv", "run", "mutmut", "run"])


if __name__ == "__main__":
    sys.exit(main())
