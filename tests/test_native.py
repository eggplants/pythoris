"""Keep tests/native.py, the runner the Imre build uses, in step with the shared tests."""

from __future__ import annotations

import ast
from pathlib import Path

import pytest

TESTS = Path(__file__).parent
SHARED = ["test_game", "test_keys", "test_play", "test_rng", "test_theme"]


def listed_in_runner() -> set[str]:
    """Return the `module.test` names native.py runs, from its `run(name, ...)` calls."""
    tree = ast.parse((TESTS / "native.py").read_text(encoding="utf-8"))
    names: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and node.func.attr == "run":
            name, test = node.args
            assert isinstance(name, ast.Constant)
            assert isinstance(name.value, str)
            assert isinstance(test, ast.Attribute)
            assert isinstance(test.value, ast.Name)
            assert name.value == f"{test.value.id}.{test.attr}", "the label must name the test it runs"
            names.add(name.value)
    return names


def defined_in(module: str) -> set[str]:
    """Return the `module.test` names of the test functions `module` defines."""
    tree = ast.parse((TESTS / f"{module}.py").read_text(encoding="utf-8"))
    return {
        f"{module}.{node.name}"
        for node in tree.body
        if isinstance(node, ast.FunctionDef) and node.name.startswith("test_")
    }


@pytest.mark.parametrize("module", SHARED)
def test_runner_lists_every_shared_test(module):
    listed = {name for name in listed_in_runner() if name.startswith(f"{module}.")}
    assert listed == defined_in(module)


def test_runner_passes_on_cpython(capsys):
    import native  # noqa: PLC0415 -- imported here so that collecting it does not run anything

    assert native.main() == 0
    out = capsys.readouterr().out
    assert "not ok" not in out
    assert out.endswith(f"{len(listed_in_runner())} tests, 0 failures\n")
