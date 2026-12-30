from pathlib import Path

from conftest import all_files


def test_core_only_renders(render):
    out: Path = render([])
    assert (out / "AGENTS.md").is_file()
    assert (out / "justfile").is_file()
    assert not (out / "apps").exists() or not any((out / "apps").iterdir())


def test_ai_agent_forced_false_without_python_or_node(render):
    out: Path = render(["rails"], ai_agent=True)
    assert not any("guardrails" in p.as_posix() for p in all_files(out))
    answers = (out / ".copier-answers.yml").read_text(encoding="utf-8")
    assert "ai_agent: true" not in answers


def test_app_dirs_follow_layout_rules(render):
    out = render(["rails", "node", "python", "godot"], ai_agent=True)
    for d in ("apps/web", "apps/node", "apps/agent", "apps/game"):
        assert (out / d).is_dir(), d
    out2 = render(["node", "python"])
    assert (out2 / "apps/web").is_dir()
    assert (out2 / "apps/api").is_dir()
