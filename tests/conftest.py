"""Shared fixtures for template self-tests."""

from __future__ import annotations

from pathlib import Path

import pytest
from copier import run_copy

TEMPLATE_ROOT = Path(__file__).resolve().parent.parent


def _render(dest: Path, packs: list[str], **data: object) -> Path:
    answers: dict[str, object] = {
        "project_name": "Demo App",
        "packs": packs,
    }
    answers.update(data)
    run_copy(
        str(TEMPLATE_ROOT),
        str(dest),
        data=answers,
        defaults=True,
        unsafe=False,
        quiet=True,
        vcs_ref="HEAD",
    )
    return dest


@pytest.fixture
def render(tmp_path: Path):
    """Render the template with the given packs into a fresh temp dir."""
    counter = {"n": 0}

    def _do(packs: list[str], **data: object) -> Path:
        counter["n"] += 1
        return _render(tmp_path / f"out{counter['n']}", packs, **data)

    return _do


def all_files(root: Path) -> list[Path]:
    return [p for p in root.rglob("*") if p.is_file() and ".git" not in p.parts]
