import re
from pathlib import Path


def test_python_pack_structure_default_api_dir(render):
    out: Path = render(["python"])
    app = out / "apps/api"
    for rel in (
        "pyproject.toml",
        ".python-version",
        "Dockerfile",
        "src/app/__init__.py",
        "src/app/main.py",
        "src/app/settings.py",
        "tests/unit/test_health.py",
        "tests/integration/test_app_boot.py",
        "tests/nfr/test_latency_budget.py",
    ):
        assert (app / rel).is_file(), rel

    dockerfile = (app / "Dockerfile").read_text(encoding="utf-8")
    assert len(re.findall(r"^FROM\s+", dockerfile, re.MULTILINE)) >= 2
    assert re.search(r"^USER\s+(?!root\b)\w+", dockerfile, re.MULTILINE)
    assert "HEALTHCHECK" in dockerfile
    assert re.search(r"^CMD\s+\[", dockerfile, re.MULTILINE)

    recipes = (out / "just/python.just").read_text(encoding="utf-8")
    for name in (
        "python-env",
        "python-lint",
        "python-test",
        "python-integration",
        "python-mutation",
        "python-sca",
        "python-nfr",
        "python-fast",
        "python-merge",
    ):
        assert re.search(rf"^{name}:", recipes, re.MULTILINE), name
    assert "&&" not in recipes, "Avoid && for Windows PowerShell 5.1 compatibility"


def test_python_pack_uses_agent_dir_when_ai_agent_enabled(render):
    out: Path = render(["python"], ai_agent=True)
    assert (out / "apps/agent/pyproject.toml").is_file()
    assert not (out / "apps/api").exists()
