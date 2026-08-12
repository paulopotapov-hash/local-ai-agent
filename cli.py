"""CLI: python cli.py "tarefa em linguagem natural" --sandbox ./workdir"""
from __future__ import annotations

import argparse
import sys

from agent.agent import Agent
from agent.audit import AuditLog
from agent.llm_backends import build_backend
from agent.sandbox import Sandbox


def main() -> None:
    parser = argparse.ArgumentParser(description="Local AI Agent — executa tarefas autonomamente numa sandbox.")
    parser.add_argument("task", help="Tarefa em linguagem natural, ex: 'lista os ficheiros .py e conta as linhas'")
    parser.add_argument("--sandbox", default="./workdir", help="Pasta sandbox (default: ./workdir)")
    parser.add_argument("--backend", choices=["ollama", "anthropic"], default="ollama")
    parser.add_argument("--model", default=None, help="Nome do modelo (default depende do backend)")
    parser.add_argument("--max-steps", type=int, default=10)
    args = parser.parse_args()

    sandbox = Sandbox(args.sandbox)
    audit_log = AuditLog(sandbox.root / ".agent_audit.jsonl")

    try:
        backend = build_backend(args.backend, model=args.model)
    except ValueError as e:
        print(f"Erro: {e}", file=sys.stderr)
        sys.exit(1)

    agent = Agent(backend=backend, sandbox=sandbox, audit_log=audit_log, max_steps=args.max_steps)

    print(f"🧠 Tarefa: {args.task}")
    print(f"📁 Sandbox: {sandbox.root}")
    print(f"🤖 Backend: {args.backend} ({args.model or 'default'})\n")

    run = agent.run(args.task)

    for i, step in enumerate(run.steps, start=1):
        if step.tool_name:
            print(f"--- Passo {i} ---")
            print(f"💭 {step.thought}")
            print(f"🔧 {step.tool_name}({step.tool_input})")
            print(f"👁️  {step.observation}\n")

    if run.final_answer:
        print(f"✅ Resposta final:\n{run.final_answer}")
    else:
        print(f"⚠️  Agente parou sem resposta final: {run.stopped_reason}")

    print(f"\n📋 Audit log completo em: {audit_log.log_path}")


if __name__ == "__main__":
    main()
