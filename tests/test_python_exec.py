"""Testes para a execução isolada de código Python."""
from agent.sandbox import Sandbox
from agent.tools.python_exec import run_python


def test_runs_simple_code(tmp_path):
    sandbox = Sandbox(tmp_path)
    result = run_python(sandbox, "print('hello from sandbox')")
    assert "hello from sandbox" in result
    assert "exit code: 0" in result


def test_captures_errors(tmp_path):
    sandbox = Sandbox(tmp_path)
    result = run_python(sandbox, "raise ValueError('boom')")
    assert "ValueError" in result
    assert "boom" in result


def test_timeout_is_enforced(tmp_path):
    sandbox = Sandbox(tmp_path)
    result = run_python(sandbox, "import time; time.sleep(5)", timeout=1)
    assert "timeout" in result.lower()


def test_temp_file_is_cleaned_up(tmp_path):
    sandbox = Sandbox(tmp_path)
    run_python(sandbox, "print(1)")
    leftover = [p for p in tmp_path.iterdir() if p.suffix == ".py"]
    assert leftover == []
