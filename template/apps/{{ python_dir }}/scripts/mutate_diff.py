"""Run diff-scoped mutation tests on changed Python source files."""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import PurePosixPath


def to_module_globs(paths: list[str]) -> list[str]:
    """Convert changed `src/<pkg>/<mod>.py` paths into `mutmut` target globs (`<pkg>.<mod>*`)."""
    globs: list[str] = []
    for raw in paths:
        norm = PurePosixPath(raw.replace("\\", "/"))
        parts = norm.parts
        if len(parts) < 2 or parts[0] != "src" or not parts[-1].endswith(".py"):
            continue
        if parts[-1] == "__init__.py":
            pkg = ".".join(parts[1:-1])
            if pkg:
                globs.append(f"{pkg}*")
            continue
        stem = parts[-1][:-3]
        dotted = ".".join((*parts[1:-1], stem))
        if dotted:
            globs.append(f"{dotted}*")
    return sorted(set(globs))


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
    globs = to_module_globs(changed)
    if not globs:
        print("No changed src/*.py modules relative to base; skipping diff mutation run.")
        return 0
    if os.name == "nt":
        print("mutmut requires POSIX fork(); run python-mutation in Linux CI, WSL, or Docker.")
        return 0
    return subprocess.call(["uv", "run", "mutmut", "run", *globs])


if __name__ == "__main__":
    sys.exit(main())
