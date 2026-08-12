"""Ferramentas de sistema de ficheiros — todas restritas à sandbox."""
from __future__ import annotations

from agent.sandbox import Sandbox

MAX_READ_BYTES = 200_000  # evita encher o contexto do LLM com ficheiros gigantes
MAX_WRITE_BYTES = 500_000


def list_files(sandbox: Sandbox, path: str = ".") -> str:
    target = sandbox.resolve(path)
    if not target.exists():
        return f"Erro: '{path}' não existe."
    if not target.is_dir():
        return f"Erro: '{path}' não é uma pasta."
    entries = sorted(target.iterdir(), key=lambda p: (not p.is_dir(), p.name))
    lines = []
    for entry in entries:
        marker = "/" if entry.is_dir() else ""
        lines.append(f"{entry.name}{marker}")
    return "\n".join(lines) if lines else "(pasta vazia)"


def read_file(sandbox: Sandbox, path: str) -> str:
    target = sandbox.resolve(path)
    if not target.exists():
        return f"Erro: '{path}' não existe."
    if not target.is_file():
        return f"Erro: '{path}' não é um ficheiro."
    if target.stat().st_size > MAX_READ_BYTES:
        return f"Erro: ficheiro demasiado grande (> {MAX_READ_BYTES} bytes). Não lido."
    try:
        return target.read_text(encoding="utf-8", errors="replace")
    except Exception as e:
        return f"Erro ao ler ficheiro: {e}"


def write_file(sandbox: Sandbox, path: str, content: str) -> str:
    if len(content.encode("utf-8")) > MAX_WRITE_BYTES:
        return f"Erro: conteúdo demasiado grande (> {MAX_WRITE_BYTES} bytes). Não escrito."
    target = sandbox.resolve(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(content, encoding="utf-8")
    return f"Ficheiro '{path}' escrito com sucesso ({len(content)} caracteres)."
