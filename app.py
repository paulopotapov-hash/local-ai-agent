"""Interface Streamlit — mostra o raciocínio do agente passo a passo, em tempo real."""
import tempfile
from pathlib import Path

import streamlit as st
from dotenv import load_dotenv

from agent.agent import Agent
from agent.audit import AuditLog
from agent.llm_backends import build_backend
from agent.sandbox import Sandbox

load_dotenv()

st.set_page_config(page_title="Local AI Agent", page_icon="🧠", layout="wide")

st.title("🧠 Local AI Agent")
st.caption(
    "Dá uma tarefa em linguagem natural. O agente planeia, usa ferramentas "
    "(ficheiros, terminal, Python, web) e mostra cada passo do raciocínio — tudo numa sandbox isolada."
)

with st.sidebar:
    st.subheader("⚙️ Configuração")
    backend_choice = st.selectbox("Backend do LLM", ["anthropic", "ollama"])
    model = st.text_input(
        "Modelo",
        value="claude-sonnet-4-6" if backend_choice == "anthropic" else "llama3.1",
    )
    max_steps = st.slider("Máximo de passos", 1, 20, 10)
    st.divider()
    st.markdown(
        "**🔒 Segurança:** o agente só consegue tocar em ficheiros dentro da "
        "pasta sandbox abaixo, e só corre comandos de terminal numa allowlist. "
        "Cada ação fica registada num audit log."
    )

if "sandbox_dir" not in st.session_state:
    st.session_state.sandbox_dir = tempfile.mkdtemp(prefix="agent_sandbox_")

st.text_input("📁 Pasta sandbox", value=st.session_state.sandbox_dir, disabled=True)

task = st.text_area(
    "Tarefa",
    placeholder="Ex: Cria um ficheiro notas.txt com 3 ideias de projetos Python para portfólio.",
)
run_button = st.button("▶️ Executar", type="primary")

if run_button and task.strip():
    sandbox = Sandbox(st.session_state.sandbox_dir)
    audit_log = AuditLog(sandbox.root / ".agent_audit.jsonl")

    try:
        backend = build_backend(backend_choice, model=model)
    except ValueError as e:
        st.error(str(e))
        st.stop()

    agent = Agent(backend=backend, sandbox=sandbox, audit_log=audit_log, max_steps=max_steps)

    with st.status("Agente a trabalhar...", expanded=True) as status:
        run = agent.run(task)
        for i, step in enumerate(run.steps, start=1):
            if step.tool_name:
                st.write(f"**Passo {i}** — 💭 {step.thought}")
                st.code(f"{step.tool_name}({step.tool_input})", language="python")
                with st.expander(f"👁️ Observação do passo {i}"):
                    st.text(step.observation)
        status.update(
            label="Concluído ✅" if run.final_answer else "Parou sem terminar ⚠️",
            state="complete" if run.final_answer else "error",
        )

    st.divider()
    if run.final_answer:
        st.subheader("✅ Resposta final")
        st.write(run.final_answer)
    else:
        st.subheader("⚠️ Agente não concluiu")
        st.write(run.stopped_reason)

    st.divider()
    st.subheader("📋 Ficheiros na sandbox")
    files = list(sandbox.root.rglob("*"))
    files = [f for f in files if f.is_file() and f.name != ".agent_audit.jsonl"]
    if files:
        for f in files:
            with st.expander(f.relative_to(sandbox.root).as_posix()):
                try:
                    st.code(f.read_text(encoding="utf-8", errors="replace"))
                except Exception:
                    st.write("(ficheiro binário)")
    else:
        st.caption("Nenhum ficheiro criado ainda.")

elif run_button:
    st.warning("Escreve uma tarefa primeiro.")
