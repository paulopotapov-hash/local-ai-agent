"""
Sandbox: garante que o agente só consegue tocar em ficheiros dentro de uma
pasta raiz explícita. Esta é a peça central de segurança de todo o projeto —
sem isto, um agente autónomo com acesso a ficheiro/terminal é uma arma
apontada ao resto do disco do utilizador.
"""
from __future__ import annotations

from pathlib import Path


class SandboxViolation(Exception):
    """Levantada quando uma operação tenta sair da pasta sandbox."""


class Sandbox:
    def __init__(self, root: str | Path):
        self.root = Path(root).resolve()
        self.root.mkdir(parents=True, exist_ok=True)

    def resolve(self, relative_path: str) -> Path:
        """
        Resolve um caminho relativo dentro da sandbox e garante que o
        resultado final não escapa da pasta raiz (bloqueia '../../etc/passwd',
        symlinks maliciosos, caminhos absolutos fora da sandbox, etc.).
        """
        candidate = (self.root / relative_path).resolve()
        try:
            candidate.relative_to(self.root)
        except ValueError:
            raise SandboxViolation(
                f"Caminho '{relative_path}' resolve para fora da sandbox ({self.root})."
            ) from None
        return candidate

    def is_inside(self, path: Path) -> bool:
        try:
            path.resolve().relative_to(self.root)
            return True
        except ValueError:
            return False
