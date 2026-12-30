import re
from pathlib import Path


def test_godot_pack_structure(render):
    out: Path = render(["godot"])
    app = out / "apps/game"
    for rel in (
        "project.godot",
        "gdlintrc",
        "Dockerfile.ci",
        "addons/.gitkeep",
        "scripts/health.gd",
        "tests/test_health.gd",
        "tests/nfr_frame_budget.gd",
    ):
        assert (app / rel).is_file(), rel

    # Godot is a native target (not a service container): no compose.yaml or release.yml
    assert not (out / "compose.yaml").exists()
    assert not (out / ".github/workflows/release.yml").exists()

    dockerfile = (app / "Dockerfile.ci").read_text(encoding="utf-8")
    assert re.search(r"^USER\s+(?!root\b)\w+", dockerfile, re.MULTILINE)

    recipes = (out / "just/godot.just").read_text(encoding="utf-8")
    for name in (
        "godot-env",
        "godot-lint",
        "godot-test",
        "godot-integration",
        "godot-mutation",
        "godot-sca",
        "godot-nfr",
        "godot-fast",
        "godot-merge",
    ):
        assert re.search(rf"^{name}:", recipes, re.MULTILINE), name
    assert "gdtoolkit" in recipes
    assert "&&" not in recipes
