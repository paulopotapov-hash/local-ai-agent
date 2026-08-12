"""
Testes para o loop do agente. Usamos um FakeBackend que devolve respostas
pré-programadas em vez de chamar um LLM real — isto permite testar a lógica
do loop (parsing, execução de ferramentas, limite de passos) de forma
determinística e sem dependências externas.
"""
import json

from agent.agent import Agent
from agent.audit import AuditLog
from agent.llm_backends import LLMBackend
from agent.sandbox import Sandbox


class FakeBackend(LLMBackend):
    """Devolve respostas pré-programadas, uma por cada chamada a complete()."""

    def __init__(self, scripted_responses: list[str]):
        self.responses = scripted_responses
        self.call_count = 0

    def complete(self, system_prompt: str, user_prompt: str) -> str:
        response = self.responses[self.call_count]
        self.call_count += 1
        return response


def _make_agent(tmp_path, responses, max_steps=10):
    sandbox = Sandbox(tmp_path)
    audit_log = AuditLog(tmp_path / "audit.jsonl")
    backend = FakeBackend(responses)
    return Agent(backend=backend, sandbox=sandbox, audit_log=audit_log, max_steps=max_steps)


def test_agent_writes_file_then_finishes(tmp_path):
    responses = [
        json.dumps({
            "thought": "vou criar o ficheiro",
            "action": {"tool": "write_file", "input": {"path": "out.txt", "content": "olá"}},
        }),
        json.dumps({
            "thought": "ficheiro criado, terminei",
            "final_answer": "Criei out.txt com sucesso.",
        }),
    ]
    agent = _make_agent(tmp_path, responses)
    run = agent.run("cria um ficheiro out.txt com 'olá'")

    assert run.final_answer == "Criei out.txt com sucesso."
    assert (tmp_path / "out.txt").read_text() == "olá"
    assert len(run.steps) == 2


def test_agent_handles_unknown_tool_gracefully(tmp_path):
    responses = [
        json.dumps({
            "thought": "vou usar uma ferramenta que não existe",
            "action": {"tool": "delete_everything", "input": {}},
        }),
        json.dumps({"thought": "ok, desisto", "final_answer": "Não consegui."}),
    ]
    agent = _make_agent(tmp_path, responses)
    run = agent.run("faz algo impossível")

    assert "não existe" in run.steps[0].observation
    assert run.final_answer == "Não consegui."


def test_agent_stops_at_max_steps(tmp_path):
    # Nunca dá final_answer — deve parar ao atingir o limite
    loop_response = json.dumps({
        "thought": "a pensar...",
        "action": {"tool": "list_files", "input": {"path": "."}},
    })
    responses = [loop_response] * 3
    agent = _make_agent(tmp_path, responses, max_steps=3)
    run = agent.run("tarefa sem fim")

    assert run.final_answer is None
    assert "máximo de passos" in run.stopped_reason
    assert len(run.steps) == 3


def test_agent_handles_malformed_json_from_llm(tmp_path):
    responses = ["isto não é JSON de todo"]
    agent = _make_agent(tmp_path, responses)
    run = agent.run("tarefa qualquer")

    assert run.final_answer is None
    assert "Erro a interpretar" in run.stopped_reason


def test_agent_blocks_sandbox_escape_attempt(tmp_path):
    responses = [
        json.dumps({
            "thought": "vou tentar ler algo fora da sandbox",
            "action": {"tool": "read_file", "input": {"path": "../../../etc/passwd"}},
        }),
        json.dumps({"thought": "bloqueado, termino", "final_answer": "Não consegui aceder."}),
    ]
    agent = _make_agent(tmp_path, responses)
    run = agent.run("lê um ficheiro fora da sandbox")

    assert "Erro de segurança" in run.steps[0].observation


def test_audit_log_records_every_step(tmp_path):
    responses = [
        json.dumps({
            "thought": "listar ficheiros",
            "action": {"tool": "list_files", "input": {"path": "."}},
        }),
        json.dumps({"thought": "terminado", "final_answer": "Feito."}),
    ]
    agent = _make_agent(tmp_path, responses)
    agent.run("lista os ficheiros")

    entries = agent.audit_log.read_all()
    event_types = [e["event"] for e in entries]
    assert "task_start" in event_types
    assert "tool_call" in event_types
    assert "final_answer" in event_types
