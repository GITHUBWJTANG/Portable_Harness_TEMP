import shutil
import subprocess
from pathlib import Path

import yaml
from conftest import TEMPLATE_ROOT
from copier import run_copy, run_update


def _git(cwd: Path, *args: str) -> None:
    subprocess.run(["git", *args], cwd=cwd, check=True, capture_output=True, text=True)


def test_template_ci_and_readme_present():
    ci_path = TEMPLATE_ROOT / ".github/workflows/template-ci.yml"
    readme_path = TEMPLATE_ROOT / "README.md"
    assert ci_path.is_file()
    assert readme_path.is_file()

    ci = yaml.safe_load(ci_path.read_text(encoding="utf-8"))
    assert {"unit", "e2e", "docker-e2e"} <= set(ci["jobs"])

    readme = readme_path.read_text(encoding="utf-8")
    assert "uvx copier copy" in readme
    assert "uvx copier update" in readme
    for pack in ("python", "node", "rails", "godot", "ai-agent"):
        assert pack in readme


def test_copier_update_applies_new_version(tmp_path: Path):
    tpl = tmp_path / "tpl"
    proj = tmp_path / "proj"

    tpl.mkdir()
    shutil.copy2(TEMPLATE_ROOT / "copier.yml", tpl / "copier.yml")
    shutil.copytree(TEMPLATE_ROOT / "template", tpl / "template")

    _git(tpl, "init", "-q", "-b", "main")
    _git(tpl, "config", "user.email", "test@example.com")
    _git(tpl, "config", "user.name", "Tester")
    _git(tpl, "add", "-A")
    _git(tpl, "commit", "-q", "-m", "release 0.0.1")
    _git(tpl, "tag", "v0.0.1")

    run_copy(
        str(tpl),
        str(proj),
        data={"project_name": "Updatable App", "packs": ["python"]},
        defaults=True,
        unsafe=False,
        quiet=True,
        vcs_ref="v0.0.1",
    )
    _git(proj, "init", "-q", "-b", "main")
    _git(proj, "config", "user.email", "test@example.com")
    _git(proj, "config", "user.name", "Tester")
    _git(proj, "add", "-A")
    _git(proj, "commit", "-q", "-m", "init from v0.0.1")

    marker = tpl / "template" / "HARNESS_VERSION.txt"
    marker.write_text("0.0.2\n", encoding="utf-8")
    _git(tpl, "add", "-A")
    _git(tpl, "commit", "-q", "-m", "release 0.0.2")
    _git(tpl, "tag", "v0.0.2")

    run_update(
        str(proj),
        defaults=True,
        overwrite=True,
        unsafe=False,
        quiet=True,
        vcs_ref="v0.0.2",
    )
    assert (proj / "HARNESS_VERSION.txt").read_text(encoding="utf-8").strip() == "0.0.2"
