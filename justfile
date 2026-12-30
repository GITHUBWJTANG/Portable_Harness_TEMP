# Template repo's own harness. Run via: uvx --from rust-just just <target>
set windows-shell := ["powershell.exe", "-NoLogo", "-Command"]

default:
    @just --list

# Lint the template's own Python (tests).
lint:
    uv run ruff check tests
    uv run ruff format --check tests

# Fast structural tests (no network, no Docker).
test:
    uv run pytest -q

# Render projects and run their verify-fast (needs network + toolchains).
test-e2e:
    uv run pytest -q -m e2e

# Rails/Godot end-to-end (needs Docker).
test-docker:
    uv run pytest -q -m docker

verify-fast: lint test
