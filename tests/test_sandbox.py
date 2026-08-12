"""Testes para a sandbox — a peça de segurança mais crítica do projeto."""
import pytest

from agent.sandbox import Sandbox, SandboxViolation


def test_resolve_simple_relative_path(tmp_path):
    sandbox = Sandbox(tmp_path)
    resolved = sandbox.resolve("file.txt")
    assert resolved == (tmp_path.resolve() / "file.txt")


def test_resolve_nested_path(tmp_path):
    sandbox = Sandbox(tmp_path)
    resolved = sandbox.resolve("sub/dir/file.txt")
    assert resolved.parent.parent.parent == tmp_path.resolve()


def test_blocks_parent_directory_traversal(tmp_path):
    sandbox = Sandbox(tmp_path)
    with pytest.raises(SandboxViolation):
        sandbox.resolve("../../etc/passwd")


def test_blocks_absolute_path_outside_sandbox(tmp_path):
    sandbox = Sandbox(tmp_path)
    with pytest.raises(SandboxViolation):
        sandbox.resolve("/etc/passwd")


def test_allows_absolute_path_inside_sandbox(tmp_path):
    sandbox = Sandbox(tmp_path)
    inside_path = str(tmp_path / "ok.txt")
    resolved = sandbox.resolve(inside_path)
    assert resolved == (tmp_path.resolve() / "ok.txt")


def test_creates_root_directory_if_missing(tmp_path):
    new_root = tmp_path / "does_not_exist_yet"
    Sandbox(new_root)
    assert new_root.exists()


def test_is_inside_true_for_sandbox_path(tmp_path):
    sandbox = Sandbox(tmp_path)
    assert sandbox.is_inside(tmp_path / "anything.txt")


def test_is_inside_false_for_outside_path(tmp_path):
    sandbox = Sandbox(tmp_path / "sub")
    assert not sandbox.is_inside(tmp_path.parent)
