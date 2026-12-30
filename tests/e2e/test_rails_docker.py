import os
import subprocess
from pathlib import Path

import pytest


@pytest.mark.docker
def test_rails_new_and_verify_fast_in_docker(render):
    out: Path = render(["rails"])
    subprocess.run(["git", "init", "-q"], cwd=out, check=True)
    subprocess.run(["git", "add", "-A"], cwd=out, check=True)
    env = {k: v for k, v in os.environ.items() if k != "VIRTUAL_ENV"}
    for target in ("rails-new", "rails-fast"):
        res = subprocess.run(
            ["uvx", "--from", "rust-just", "just", target],
            cwd=out,
            env=env,
            capture_output=True,
            text=True,
            check=False,
        )
        assert res.returncode == 0, f"{target} STDOUT:\n{res.stdout}\nSTDERR:\n{res.stderr}"
