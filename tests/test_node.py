import re
from pathlib import Path


def test_node_pack_dir_alone_and_with_rails(render):
    alone: Path = render(["node"])
    assert (alone / "apps/web/package.json").is_file()
    assert not (alone / "apps/node").exists()

    combo: Path = render(["rails", "node"])
    assert (combo / "apps/node/package.json").is_file()


def test_node_pack_structure(render):
    out: Path = render(["node"])
    app = out / "apps/web"
    for rel in (
        "package.json",
        "tsconfig.json",
        "eslint.config.js",
        "vitest.config.ts",
        "stryker.config.json",
        ".nvmrc",
        "Dockerfile",
        "src/server.ts",
        "test/health.test.ts",
        "test/nfr.test.ts",
    ):
        assert (app / rel).is_file(), rel

    pkg = (app / "package.json").read_text(encoding="utf-8")
    assert '"packageManager": "pnpm@' in pkg

    dockerfile = (app / "Dockerfile").read_text(encoding="utf-8")
    assert len(re.findall(r"^FROM\s+", dockerfile, re.MULTILINE)) >= 2
    assert re.search(r"^USER\s+(?!root\b)\w+", dockerfile, re.MULTILINE)
    assert "HEALTHCHECK" in dockerfile
    assert re.search(r"^CMD\s+\[", dockerfile, re.MULTILINE)

    recipes = (out / "just/node.just").read_text(encoding="utf-8")
    for name in (
        "node-env",
        "node-lint",
        "node-test",
        "node-integration",
        "node-mutation",
        "node-sca",
        "node-nfr",
        "node-fast",
        "node-merge",
    ):
        assert re.search(rf"^{name}:", recipes, re.MULTILINE), name
    assert "&&" not in recipes
