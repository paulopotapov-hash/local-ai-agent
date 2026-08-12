"""Testes para as ferramentas de ficheiro."""
from agent.sandbox import Sandbox
from agent.tools.filesystem import list_files, read_file, write_file


def test_write_then_read_file(tmp_path):
    sandbox = Sandbox(tmp_path)
    result = write_file(sandbox, "notes.txt", "olá mundo")
    assert "sucesso" in result
    assert read_file(sandbox, "notes.txt") == "olá mundo"


def test_read_nonexistent_file_returns_error(tmp_path):
    sandbox = Sandbox(tmp_path)
    result = read_file(sandbox, "missing.txt")
    assert "Erro" in result


def test_write_creates_parent_directories(tmp_path):
    sandbox = Sandbox(tmp_path)
    write_file(sandbox, "a/b/c.txt", "conteúdo")
    assert (tmp_path / "a" / "b" / "c.txt").read_text() == "conteúdo"


def test_list_files_shows_entries(tmp_path):
    sandbox = Sandbox(tmp_path)
    (tmp_path / "file1.txt").write_text("x")
    (tmp_path / "subdir").mkdir()
    result = list_files(sandbox, ".")
    assert "file1.txt" in result
    assert "subdir/" in result


def test_list_files_on_missing_path_returns_error(tmp_path):
    sandbox = Sandbox(tmp_path)
    result = list_files(sandbox, "nope")
    assert "Erro" in result


def test_write_file_rejects_oversized_content(tmp_path):
    sandbox = Sandbox(tmp_path)
    huge = "x" * 600_000
    result = write_file(sandbox, "big.txt", huge)
    assert "Erro" in result
    assert not (tmp_path / "big.txt").exists()
