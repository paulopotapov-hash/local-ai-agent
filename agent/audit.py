"""
Audit log: regista cada ação do agente (ferramenta usada, input, resultado,
timestamp) num ficheiro JSONL. Isto dá rastreabilidade total — se o agente
fizer algo inesperado, há sempre um registo exato do que aconteceu e porquê.
"""
from __future__ import annotations

import json
import time
from pathlib import Path
from typing import Any


class AuditLog:
    def __init__(self, log_path: str | Path):
        self.log_path = Path(log_path)
        self.log_path.parent.mkdir(parents=True, exist_ok=True)

    def record(self, event_type: str, **fields: Any) -> None:
        entry = {"timestamp": time.time(), "event": event_type, **fields}
        with open(self.log_path, "a", encoding="utf-8") as f:
            f.write(json.dumps(entry, ensure_ascii=False, default=str) + "\n")

    def read_all(self) -> list[dict]:
        if not self.log_path.exists():
            return []
        with open(self.log_path, encoding="utf-8") as f:
            return [json.loads(line) for line in f if line.strip()]
