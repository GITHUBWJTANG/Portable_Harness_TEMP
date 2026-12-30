import re
from pathlib import Path

import pytest
import yaml
from conftest import all_files

COMBOS = [
    ([], {}),
    (["python"], {}),
    (["rails", "python"], {"ai_agent": True}),
    (["node", "godot"], {}),
]

SERVICE_DIRS = {
    ("python", False): "api",
    ("python", True): "agent",
}


def _expected_service_names(packs: list[str], ai: bool) -> set[str]:
    names: set[str] = set()
    if "rails" in packs:
        names |= {"web", "db"}
    if "node" in packs:
        names.add("node" if "rails" in packs else "web")
    if "python" in packs:
        names.add("agent" if ai else "api")
    return names


def _load_yaml(path: Path) -> dict:
    return yaml.safe_load(path.read_text(encoding="utf-8"))


@pytest.mark.parametrize(("packs", "data"), COMBOS)
def test_justfile_imports_only_selected_packs(render, packs, data):
    out = render(packs, **data)
    text = (out / "justfile").read_text(encoding="utf-8")
    imported = set(re.findall(r"^import 'just/(\w+)\.just'$", text, re.MULTILINE))
    assert imported == set(packs)
    for target in ("verify-env", "verify-fast", "verify-merge", "verify-security", "verify-nfr"):
        assert re.search(rf"^{target}:", text, re.MULTILINE), target
    for p in packs:
        assert (out / "just" / f"{p}.just").is_file()
    unselected = {"python", "node", "rails", "godot"} - set(packs)
    for p in unselected:
        assert not (out / "just" / f"{p}.just").exists()


@pytest.mark.parametrize(("packs", "data"), COMBOS)
def test_ci_jobs_match_selected_packs(render, packs, data):
    out = render(packs, **data)
    ci = _load_yaml(out / ".github/workflows/ci.yml")
    assert set(ci["jobs"]) == {"core", *packs}
    nfr = out / ".github/workflows/nfr.yml"
    if packs:
        assert set(_load_yaml(nfr)["jobs"]) == set(packs)
    else:
        assert not nfr.exists()


@pytest.mark.parametrize(("packs", "data"), COMBOS)
def test_compose_services_match_service_packs(render, packs, data):
    out = render(packs, **data)
    expected = _expected_service_names(packs, bool(data.get("ai_agent")))
    compose = out / "compose.yaml"
    release = out / ".github/workflows/release.yml"
    if expected:
        assert set(_load_yaml(compose)["services"]) == expected
        assert release.is_file()
    else:
        assert not compose.exists()
        assert not release.exists()


@pytest.mark.parametrize(("packs", "data"), COMBOS)
def test_dependabot_ecosystems_match(render, packs, data):
    out = render(packs, **data)
    cfg = _load_yaml(out / ".github/dependabot.yml")
    ecosystems = {u["package-ecosystem"] for u in cfg["updates"]}
    expected = {"github-actions"}
    if "python" in packs:
        expected |= {"uv", "docker"}
    if "node" in packs:
        expected |= {"npm", "docker"}
    if "rails" in packs:
        expected |= {"bundler", "docker"}
    assert ecosystems == expected


def test_claude_md_points_to_agents_md(render):
    out = render([])
    assert (out / "CLAUDE.md").read_text(encoding="utf-8").strip() == "@AGENTS.md"


def test_core_files_present(render):
    out = render([])
    for f in (
        ".pre-commit-config.yaml",
        ".gitignore",
        ".dockerignore",
        ".editorconfig",
        ".gitattributes",
        ".env.example",
        "README.md",
        ".github/pull_request_template.md",
    ):
        assert (out / f).is_file(), f


SECRET_PATTERNS = [
    re.compile(r"AKIA[0-9A-Z]{16}"),
    re.compile(r"sk-[A-Za-z0-9]{20,}"),
    re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----"),
    re.compile(r"ghp_[A-Za-z0-9]{36}"),
]


def test_no_secret_patterns_in_output(render):
    out = render(["python", "node", "rails", "godot"], ai_agent=True)
    for f in all_files(out):
        try:
            text = f.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            continue
        for pat in SECRET_PATTERNS:
            assert not pat.search(text), f"{pat.pattern} in {f}"


SECRET_KEY_RE = re.compile(r"(?:^|_)(?:KEY|SECRET|TOKEN|PASSWORD|PASSWD|CREDENTIALS?)(?:_|$)")


def test_env_example_has_only_empty_placeholders(render):
    out = render(["python", "rails"], ai_agent=True)
    for line in (out / ".env.example").read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        key, _, value = line.partition("=")
        if SECRET_KEY_RE.search(key):
            assert value == "", f"{key} must be empty in .env.example"


@pytest.mark.parametrize(("packs", "data"), COMBOS)
def test_rendered_files_end_with_single_newline(render, packs, data):
    out = render(packs, **data)
    for f in all_files(out):
        raw = f.read_bytes()
        if not raw:
            continue
        assert raw.endswith(b"\n"), f"Missing trailing newline: {f}"
        assert not raw.endswith((b"\n\n", b"\r\n\r\n")), f"Extra trailing blank line: {f}"
