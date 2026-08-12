"""Testes para a allowlist e sandboxing do run_shell."""
from agent.sandbox import Sandbox
from agent.tools.shell import run_shell


def test_allowed_command_runs(tmp_path):
    sandbox = Sandbox(tmp_path)
    (tmp_path / "file.txt").write_text("conteúdo")
    result = run_shell(sandbox, "ls")
    assert "file.txt" in result


def test_disallowed_command_is_blocked(tmp_path):
    sandbox = Sandbox(tmp_path)
    result = run_shell(sandbox, "rm -rf /")
    assert "não está na allowlist" in result


def test_curl_is_blocked(tmp_path):
    sandbox = Sandbox(tmp_path)
    result = run_shell(sandbox, "curl http://example.com")
    assert "não está na allowlist" in result


def test_empty_command_returns_error(tmp_path):
    sandbox = Sandbox(tmp_path)
    result = run_shell(sandbox, "   ")
    assert "Erro" in result


def test_command_runs_with_sandbox_as_cwd(tmp_path):
    sandbox = Sandbox(tmp_path)
    result = run_shell(sandbox, "pwd")
    assert str(tmp_path.resolve()) in result


def test_slow_command_times_out(tmp_path):
    sandbox = Sandbox(tmp_path)
    result = run_shell(sandbox, "python3 -c 'import time; time.sleep(5)'", timeout=1)
    assert "timeout" in result.lower()
