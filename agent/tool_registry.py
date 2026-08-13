"""
Registo central de ferramentas. Cada ferramenta tem um nome, descrição,
schema de input (para o LLM saber o que passar) e a função que a executa.
Manter isto centralizado facilita adicionar novas ferramentas sem tocar
no loop do agente.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Callable

from agent.sandbox import Sandbox
from agent.tools.filesystem import list_files, read_file, write_file
from agent.tools.python_exec import run_python
from agent.tools.shell import run_shell
from agent.tools.web import fetch_url


@dataclass
class Tool:
    name: str
    description: str
    input_schema: dict
    func: Callable[..., str]
    untrusted_output: bool = False
    """True quando o resultado desta ferramenta vem de uma fonte externa que o
    agente não controla (ex: uma página web). Ferramentas marcadas assim têm o
    resultado isolado com delimitadores explícitos antes de voltar ao loop —
    ver `agent/guardrails.py` para o porquê."""


def build_tool_registry(sandbox: Sandbox) -> dict[str, Tool]:
    tools = [
        Tool(
            name="list_files",
            description="Lista ficheiros e pastas num caminho relativo à sandbox.",
            input_schema={"path": "string (opcional, default '.')"},
            func=lambda path=".": list_files(sandbox, path),
        ),
        Tool(
            name="read_file",
            description="Lê o conteúdo de um ficheiro de texto na sandbox.",
            input_schema={"path": "string"},
            func=lambda path: read_file(sandbox, path),
        ),
        Tool(
            name="write_file",
            description="Escreve conteúdo num ficheiro na sandbox (cria ou substitui).",
            input_schema={"path": "string", "content": "string"},
            func=lambda path, content: write_file(sandbox, path, content),
        ),
        Tool(
            name="run_shell",
            description=(
                "Corre um comando de terminal simples dentro da sandbox. "
                "Só comandos de leitura/baixo risco são permitidos "
                "(ls, cat, grep, python3, pytest, etc.)."
            ),
            input_schema={"command": "string"},
            func=lambda command: run_shell(sandbox, command),
        ),
        Tool(
            name="run_python",
            description="Corre um bloco de código Python num subprocesso isolado dentro da sandbox.",
            input_schema={"code": "string"},
            func=lambda code: run_python(sandbox, code),
        ),
        Tool(
            name="fetch_url",
            description="Faz GET a um URL http/https e devolve o conteúdo (texto).",
            input_schema={"url": "string"},
            func=lambda url: fetch_url(url),
            untrusted_output=True,
        ),
    ]
    return {t.name: t for t in tools}


def tools_prompt_description(tools: dict[str, Tool]) -> str:
    """Formata a lista de ferramentas para incluir no prompt do sistema."""
    lines = []
    for tool in tools.values():
        schema = ", ".join(f"{k}: {v}" for k, v in tool.input_schema.items())
        lines.append(f"- {tool.name}({schema}): {tool.description}")
    return "\n".join(lines)
