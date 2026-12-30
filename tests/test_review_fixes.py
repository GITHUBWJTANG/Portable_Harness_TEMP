import re
import sys
from pathlib import Path

import yaml


def test_rails_uses_non_privileged_port_and_writable_tmpfs(render):
    out: Path = render(["rails"])
    dockerfile = (out / "apps/web/Dockerfile").read_text(encoding="utf-8")
    assert "EXPOSE 3000" in dockerfile
    assert "EXPOSE 80" not in dockerfile
    assert "127.0.0.1:3000/up" in dockerfile
    assert '"3000"' in dockerfile

    compose = yaml.safe_load((out / "compose.yaml").read_text(encoding="utf-8"))
    web = compose["services"]["web"]
    assert "${RAILS_PORT:-3000}:3000" in web["ports"]
    assert "/rails/tmp" in web["tmpfs"]


def test_rails_new_parses_in_powershell_and_skips_overwrites(render):
    out: Path = render(["rails"])
    recipes = (out / "just/rails.just").read_text(encoding="utf-8")
    assert '\\"' not in recipes
    assert "bin/harness-rails-new.sh" in recipes

    script = (out / "apps/web/bin/harness-rails-new.sh").read_text(encoding="utf-8")
    assert "--skip-git" in script
    assert "rails new . " in script and "--skip" in script
    assert "rspec:install --skip" in script


def test_verify_fast_runs_pack_env_once_without_docker_gate(render):
    out: Path = render(["python"])
    justfile = (out / "justfile").read_text(encoding="utf-8")
    line = next(ln for ln in justfile.splitlines() if ln.startswith("verify-fast:"))
    assert "verify-env" not in line
    assert "core-lint" in line
    assert "python-fast" in line


def test_mutate_diff_scopes_to_changed_modules(render, monkeypatch):
    out: Path = render(["python"])
    scripts_dir = out / "apps/api/scripts"
    monkeypatch.syspath_prepend(str(scripts_dir))
    sys.modules.pop("mutate_diff", None)
    import mutate_diff

    assert mutate_diff.to_module_globs(["src/app/main.py", "src/app/settings.py"]) == [
        "app.main*",
        "app.settings*",
    ]


def test_rails_integration_checks_postgres_password_presence(render):
    out: Path = render(["rails"])
    recipes = (out / "just/rails.just").read_text(encoding="utf-8")
    assert "POSTGRES_PASSWORD" in recipes


def test_rails_and_godot_non_unit_targets_not_duplicate_stubs(render):
    rails_out: Path = render(["rails"])
    script = (rails_out / "apps/web/bin/harness-rails-new.sh").read_text(encoding="utf-8")
    assert "spec/requests" in script
    assert "spec/nfr" in script
    rails_recipes = (rails_out / "just/rails.just").read_text(encoding="utf-8")
    assert "spec/nfr" in rails_recipes

    godot_out: Path = render(["godot"])
    assert (godot_out / "apps/game/tests/adversarial_health.gd").is_file()
    godot_recipes = (godot_out / "just/godot.just").read_text(encoding="utf-8")
    assert "adversarial_health.gd" in godot_recipes


def test_agno_runner_handles_empty_numeric_env_and_wires_tools_and_dotenv(
    render, monkeypatch, tmp_path: Path
):
    out: Path = render(["python"], ai_agent=True, ai_framework="agno")
    app = out / "apps/agent"
    monkeypatch.syspath_prepend(str(app / "src"))
    for mod in [k for k in sys.modules if k == "app" or k.startswith("app.")]:
        sys.modules.pop(mod, None)

    monkeypatch.setenv("AGENT_MAX_STEPS", "")
    monkeypatch.setenv("AGENT_MAX_TOKENS", "")
    monkeypatch.setenv("MODEL_ID", "")
    monkeypatch.delenv("MODEL_API_KEY", raising=False)

    env_file = tmp_path / ".env"
    env_file.write_text("MODEL_API_KEY=from-dotenv-placeholder\n", encoding="utf-8")
    monkeypatch.chdir(tmp_path)

    from app.agent import GuardedAgentRunner
    from app.guardrails.input import GuardrailError
    from app.settings import Settings
    from pydantic import BaseModel

    cfg = Settings(required_secret_names=("MODEL_API_KEY",))
    assert cfg.is_ready() is True

    class PingArgs(BaseModel):
        host: str

    runner = GuardedAgentRunner(
        allowlist={"ping": PingArgs},
        responder=lambda p: f"ok:{p}",
    )
    assert runner.budget.max_steps == 10
    assert runner.budget.max_tokens == 20000
    assert runner.model_id == "gpt-4o-mini"
    assert runner.execute_tool("ping", {"host": "localhost"}, lambda m: m.host) == "localhost"

    try:
        runner.execute_tool("forbidden", {}, lambda m: m)
        raise AssertionError("Expected GuardrailError for unallowed tool")
    except GuardrailError:
        pass


def test_security_recipes_handle_no_git_image_scan_and_hadolint_apt(render):
    out: Path = render(["python", "rails"])
    justfile = (out / "justfile").read_text(encoding="utf-8")
    assert "--no-git" in justfile

    py_just = (out / "just/python.just").read_text(encoding="utf-8")
    assert "trivy_image" in py_just and " image " in py_just

    rails_df = (out / "apps/web/Dockerfile").read_text(encoding="utf-8")
    assert re.search(r"hadolint ignore=DL3008", rails_df)


def test_godot_docker_sets_writable_home_and_unix_uid(render):
    out: Path = render(["godot"])
    godot_just = (out / "just/godot.just").read_text(encoding="utf-8")
    assert "HOME=/tmp" in godot_just
    assert "--user" in godot_just
