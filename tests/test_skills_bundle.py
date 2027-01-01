from pathlib import Path

from conftest import TEMPLATE_ROOT

EXPECTED_SKILLS = (
    "harness-bootstrap",
    "quality-gates",
    "container-cicd",
    "security-hardening",
    "database-design",
)


def test_template_repo_ships_all_five_skills():
    for name in EXPECTED_SKILLS:
        skill_file = TEMPLATE_ROOT / ".agents" / "skills" / name / "SKILL.md"
        assert skill_file.is_file(), f"Missing repo-level skill: {name}"
        text = skill_file.read_text(encoding="utf-8")
        assert text.startswith("---\nname: " + name + "\n")


def test_rendered_project_includes_agent_skills_by_default(render):
    out: Path = render([])
    for name in EXPECTED_SKILLS:
        rendered = out / ".agents" / "skills" / name / "SKILL.md"
        assert rendered.is_file(), f"Missing rendered skill: {name}"
    agents_md = (out / "AGENTS.md").read_text(encoding="utf-8")
    assert "harness-bootstrap" in agents_md


def test_rendered_project_omits_agent_skills_when_disabled(render):
    out: Path = render(["python"], include_agent_skills=False)
    assert not (out / ".agents").exists()
    agents_md = (out / "AGENTS.md").read_text(encoding="utf-8")
    assert ".agents/skills/" not in agents_md
