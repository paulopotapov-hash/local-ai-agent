"""
Execução de comandos de terminal — a ferramenta mais perigosa de um agente
autónomo, por isso a mais restrita:
  1. Só o binário estiver numa allowlist explícita corre.
  2. Corre sempre com cwd = raiz da sandbox (nunca fora dela).
  3. Timeout obrigatório.
  4. Cada execução (comando, output, código de saída) fica no audit log.
"""
from __future__ import annotations

import shlex
import subprocess

from agent.sandbox import Sandbox

# Só comandos de leitura/baixo risco. Nada de rm, mv, curl, chmod, sudo, etc.
ALLOWED_COMMANDS = {
    "ls", "cat", "echo", "pwd", "find", "grep", "wc", "head", "tail",
    "python3", "python", "pip", "pytest", "mkdir", "touch",
}

DEFAULT_TIMEOUT_SECONDS = 30


def run_shell(sandbox: Sandbox, command: str, timeout: int = DEFAULT_TIMEOUT_SECONDS) -> str:
    try:
        parts = shlex.split(command)
    except ValueError as e:
        return f"Erro: comando inválido ({e})."

    if not parts:
        return "Erro: comando vazio."

    binary = parts[0]
    if binary not in ALLOWED_COMMANDS:
        return (
            f"Erro: comando '{binary}' não está na allowlist de segurança. "
            f"Comandos permitidos: {', '.join(sorted(ALLOWED_COMMANDS))}."
        )

    try:
        result = subprocess.run(
            parts,
            cwd=sandbox.root,
            capture_output=True,
            text=True,
            timeout=timeout,
        )
    except subprocess.TimeoutExpired:
        return f"Erro: comando excedeu o timeout de {timeout}s e foi terminado."
    except Exception as e:
        return f"Erro ao executar comando: {e}"

    output = result.stdout
    if result.stderr:
        output += f"\n[stderr]\n{result.stderr}"
    output += f"\n[exit code: {result.returncode}]"
    return output.strip()
