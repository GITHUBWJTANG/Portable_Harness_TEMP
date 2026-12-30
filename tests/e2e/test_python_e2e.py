import os
import subprocess
from pathlib import Path

import pytest


@pytest.mark.e2e
def test_python_verify_fast_passes(render):
    out: Path = render(["python"])
    subprocess.run(["git", "init", "-q"], cwd=out, check=True)
    subprocess.run(["git", "add", "-A"], cwd=out, check=True)
    env = {k: v for k, v in os.environ.items() if k != "VIRTUAL_ENV"}
    res = subprocess.run(
        ["uvx", "--from", "rust-just", "just", "verify-fast"],
        cwd=out,
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )
    assert res.returncode == 0, f"STDOUT:\n{res.stdout}\nSTDERR:\n{res.stderr}"
