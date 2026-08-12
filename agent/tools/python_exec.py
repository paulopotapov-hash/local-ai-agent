"""
Execução de código Python — corre num subprocesso isolado (não no processo
do agente), com timeout e cwd fixo na sandbox. Não é um sandbox perfeito
(subprocess Python continua a poder aceder à rede, por exemplo), e isso está
documentado no README como limitação conhecida — mas isola de facto o
processo do agente de um crash ou de código malicioso a corromper o próprio
agente, e mantém tudo dentro da pasta sandbox.
"""
from __future__ import annotations

import subprocess
import sys
import tempfile
from pathlib import Path

from agent.sandbox import Sandbox

DEFAULT_TIMEOUT_SECONDS = 15


def run_python(sandbox: Sandbox, code: str, timeout: int = DEFAULT_TIMEOUT_SECONDS) -> str:
    with tempfile.NamedTemporaryFile(
        mode="w", suffix=".py", dir=sandbox.root, delete=False, encoding="utf-8"
    ) as tmp:
        tmp.write(code)
        tmp_path = Path(tmp.name)

    try:
        result = subprocess.run(
            [sys.executable, tmp_path.name],
            cwd=sandbox.root,
            capture_output=True,
            text=True,
            timeout=timeout,
        )
        output = result.stdout
        if result.stderr:
            output += f"\n[stderr]\n{result.stderr}"
        output += f"\n[exit code: {result.returncode}]"
        return output.strip()
    except subprocess.TimeoutExpired:
        return f"Erro: execução excedeu o timeout de {timeout}s e foi terminada."
    except Exception as e:
        return f"Erro ao executar código: {e}"
    finally:
        tmp_path.unlink(missing_ok=True)
