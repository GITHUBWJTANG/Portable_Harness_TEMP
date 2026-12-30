import re
from pathlib import Path


def test_rails_pack_overlay_structure(render):
    out: Path = render(["rails"])
    app = out / "apps/web"
    for rel in (
        "Dockerfile",
        ".rubocop.yml",
        ".rspec",
        ".mutant.yml",
        "README-harness.md",
    ):
        assert (app / rel).is_file(), rel

    dockerfile = (app / "Dockerfile").read_text(encoding="utf-8")
    assert len(re.findall(r"^FROM\s+", dockerfile, re.MULTILINE)) >= 2
    assert re.search(r"^USER\s+(?!root\b)\w+", dockerfile, re.MULTILINE)
    assert "HEALTHCHECK" in dockerfile
    assert re.search(r"^CMD\s+\[", dockerfile, re.MULTILINE)

    recipes = (out / "just/rails.just").read_text(encoding="utf-8")
    for name in (
        "rails-new",
        "rails-env",
        "rails-lint",
        "rails-test",
        "rails-integration",
        "rails-mutation",
        "rails-sca",
        "rails-nfr",
        "rails-fast",
        "rails-merge",
    ):
        assert re.search(rf"^{name}:", recipes, re.MULTILINE), name
    assert "--skip-git" in recipes
    assert "--skip" in recipes
    assert "&&" not in recipes


def test_rails_plus_agno_combo_coexists(render):
    out: Path = render(["rails", "python"], ai_agent=True, ai_framework="agno")
    assert (out / "apps/web/Dockerfile").is_file()
    assert (out / "apps/agent/src/app/agent.py").is_file()
    compose = (out / "compose.yaml").read_text(encoding="utf-8")
    for svc in ("web:", "db:", "agent:"):
        assert svc in compose
