# 🧠 Local AI Agent

![Tests](https://github.com/SEU_USER/local-ai-agent/actions/workflows/tests.yml/badge.svg)
![Python](https://img.shields.io/badge/python-3.10%2B-blue)

Um agente autónomo que recebe uma tarefa em linguagem natural, planeia os passos, e executa-os sozinho usando ferramentas (ficheiros, terminal, Python, web) — tudo dentro de uma **sandbox isolada com audit log completo**.

```
Tarefa
  ↓
Planner (ReAct loop)
  ↓
Ferramentas
  ├── filesystem   (ler/escrever/listar, restrito à sandbox)
  ├── run_python   (subprocesso isolado, com timeout)
  ├── run_shell    (allowlist de comandos, restrito à sandbox)
  └── fetch_url    (GET http/https, com limite de tamanho)
  ↓
Observação → volta ao Planner (até 'final_answer' ou limite de passos)
  ↓
Resultado + audit log completo (.agent_audit.jsonl)
```

> 🔗 **Demo:** _[adiciona aqui o link depois do deploy]_
>
> 📸 _adiciona aqui um screenshot/GIF do agente a resolver uma tarefa_

## Porque é que isto é diferente de "chamar a API e pedir para gerar código"

A maior parte dos "agentes" de portfólio júnior são um `while True: llm.generate()` sem qualquer proteção. Este projeto assume que um agente autónomo com acesso a ficheiros e terminal é, por definição, uma superfície de risco — e trata isso como o problema principal a resolver, não um detalhe:

- **Sandbox real** (`agent/sandbox.py`) — todos os caminhos são resolvidos e validados contra a pasta raiz antes de qualquer leitura/escrita. Bloqueia `../../etc/passwd`, caminhos absolutos fora da sandbox, etc. Testado explicitamente (`tests/test_sandbox.py`, `test_agent_blocks_sandbox_escape_attempt`).
- **Allowlist de comandos** (`agent/tools/shell.py`) — o agente só pode correr um conjunto explícito de comandos de baixo risco (`ls`, `cat`, `python3`, `pytest`, ...). Nada de `rm`, `curl`, `chmod`, `sudo`.
- **Timeouts em tudo** — execução de Python, comandos de shell e pedidos web têm todos limite de tempo, para o agente nunca ficar preso ou consumir recursos indefinidamente.
- **Audit log** (`agent/audit.py`) — cada ação (ferramenta, input, resultado, timestamp) fica registada em JSONL. Se o agente fizer algo inesperado, há sempre um rasto exato do que aconteceu.
- **Parsing robusto do LLM** — o loop não assume que o modelo devolve JSON perfeito; extrai o primeiro objeto JSON válido e lida com erros de parsing sem crashar.
- **Backend LLM plugável** — funciona 100% offline/grátis com Ollama local, ou com a API da Anthropic quando disponível, sem tocar no resto do código.

## Como funciona (ReAct loop)

O agente não usa function calling nativo — funciona com **qualquer modelo**, mesmo modelos pequenos via Ollama, porque força o LLM a responder sempre em JSON estrito com um destes dois formatos:

```json
{"thought": "...", "action": {"tool": "read_file", "input": {"path": "notas.txt"}}}
```
```json
{"thought": "...", "final_answer": "resumo do que foi feito"}
```

Cada ciclo: **Pensamento → Ação → Observação**, até o modelo decidir que terminou ou atingir o limite de passos (protege contra loops infinitos).

## Instalação

```bash
git clone <este-repo>
cd local-ai-agent
python3 -m venv venv
source venv/bin/activate   # Windows: venv\Scripts\activate
pip install -r requirements.txt
```

### Opção A — Ollama (local, grátis, offline)

```bash
# instala o Ollama: https://ollama.com
ollama pull llama3.1
```

### Opção B — Anthropic (Claude, requer chave de API)

```bash
cp .env.example .env
# edita o .env e cola a tua ANTHROPIC_API_KEY
```

## Correr

**CLI:**
```bash
python cli.py "Lê todos os ficheiros .txt desta pasta e cria um resumo em summary.md" --backend anthropic --sandbox ./workdir
```

**Interface web (Streamlit):**
```bash
streamlit run app.py
```

**Docker:**
```bash
docker build -t local-ai-agent .
docker run -p 8501:8501 --env-file .env local-ai-agent
```

## Testes

```bash
pip install -r requirements-dev.txt
pytest -v --cov=agent --cov-report=term-missing
```

30 testes, incluindo:
- Bloqueio de fuga da sandbox (path traversal, caminhos absolutos)
- Allowlist de comandos de shell
- Timeouts em execução de Python e shell
- Loop do agente completo, usando um backend LLM simulado (`FakeBackend`) para testar determinísticamente sem depender de um modelo real
- Limite máximo de passos (proteção contra loops infinitos)
- Parsing de respostas malformadas do modelo

Correm automaticamente em cada push via GitHub Actions.

## Estrutura do projeto

```
local-ai-agent/
├── agent/
│   ├── agent.py            # Loop ReAct principal
│   ├── sandbox.py          # Validação de caminhos — núcleo de segurança
│   ├── audit.py            # Log JSONL de todas as ações
│   ├── llm_backends.py     # Abstração Ollama / Anthropic
│   ├── tool_registry.py    # Registo central de ferramentas
│   └── tools/
│       ├── filesystem.py
│       ├── shell.py
│       ├── python_exec.py
│       └── web.py
├── cli.py                  # Interface de linha de comandos
├── app.py                  # Interface Streamlit
├── tests/                  # 30 testes automatizados
├── Dockerfile
└── .github/workflows/tests.yml
```

## Exemplo real

```
$ python cli.py "Lê os ficheiros da pasta docs/ e cria um resumo em summary.md" --backend anthropic

🧠 Tarefa: Lê os ficheiros da pasta docs/ e cria um resumo em summary.md
📁 Sandbox: /home/user/local-ai-agent/workdir

--- Passo 1 ---
💭 Vou primeiro ver que ficheiros existem na pasta docs
🔧 list_files({'path': 'docs'})
👁️  a.txt
b.txt

--- Passo 2 ---
💭 Vou ler o conteúdo de cada ficheiro
🔧 read_file({'path': 'docs/a.txt'})
👁️  ...

--- Passo 4 ---
💭 Já tenho o conteúdo, vou escrever o resumo
🔧 write_file({'path': 'summary.md', 'content': '...'})
👁️  Ficheiro 'summary.md' escrito com sucesso.

✅ Resposta final:
Li 2 ficheiros em docs/ e criei summary.md com o resumo.

📋 Audit log completo em: /home/user/local-ai-agent/workdir/.agent_audit.jsonl
```

## Limitações conhecidas

- `run_python` isola o processo do agente do código executado, mas não é um sandbox perfeito ao nível do SO (o subprocesso continua a poder aceder à rede, por exemplo). Para produção real, seria necessário um sandbox mais forte (container efémero, gVisor, ou similar) — está documentado aqui de propósito, em vez de fingir uma garantia que o código não oferece.
- O parsing de JSON do LLM assume que o modelo consegue seguir o formato pedido; modelos muito pequenos via Ollama podem falhar mais vezes.
- Sem memória persistente entre execuções — cada `run()` começa do zero (é uma escolha deliberada de simplicidade, não uma limitação técnica).
