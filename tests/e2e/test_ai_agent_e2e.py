import os
import subprocess
from pathlib import Path

import pytest


@pytest.mark.e2e
def test_python_ai_agent_agno_verify_fast_and_evals(render):
    out: Path = render(["python"], ai_agent=True, ai_framework="agno")
    subprocess.run(["git", "init", "-q"], cwd=out, check=True)
    subprocess.run(["git", "add", "-A"], cwd=out, check=True)
    env = {k: v for k, v in os.environ.items() if k != "VIRTUAL_ENV"}
    for target in ("verify-fast", "python-evals"):
        res = subprocess.run(
            ["uvx", "--from", "rust-just", "just", target],
            cwd=out,
            env=env,
            capture_output=True,
            text=True,
            check=False,
        )
        assert res.returncode == 0, f"{target} STDOUT:\n{res.stdout}\nSTDERR:\n{res.stderr}"


@pytest.mark.e2e
def test_node_ai_agent_verify_fast_and_evals(render):
    out: Path = render(["node"], ai_agent=True)
    subprocess.run(["git", "init", "-q"], cwd=out, check=True)
    subprocess.run(["git", "add", "-A"], cwd=out, check=True)
    env = {k: v for k, v in os.environ.items() if k != "VIRTUAL_ENV"}
    for target in ("verify-fast", "node-evals"):
        res = subprocess.run(
            ["uvx", "--from", "rust-just", "just", target],
            cwd=out,
            env=env,
            capture_output=True,
            text=True,
            check=False,
        )
        assert res.returncode == 0, f"{target} STDOUT:\n{res.stdout}\nSTDERR:\n{res.stderr}"
