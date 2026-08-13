# Local AI Agent

![Tests](https://github.com/paulopotapov-hash/local-ai-agent/actions/workflows/tests.yml/badge.svg)
![Python](https://img.shields.io/badge/python-3.10%2B-blue)

Agente autónomo que recebe uma tarefa em linguagem natural, planeia os passos e executa-os usando ferramentas (sistema de ficheiros, terminal, Python, web) dentro de uma sandbox isolada, com registo completo de auditoria.

```
Tarefa
  |
Planner (ciclo ReAct)
  |
Ferramentas
  |-- filesystem  (ler/escrever/listar, restrito à sandbox)
  |-- run_python  (subprocesso isolado, com timeout)
  |-- run_shell   (allowlist de comandos, restrito à sandbox)
  \-- fetch_url   (GET http/https, com limite de tamanho)
  |
Observação -> volta ao Planner (até 'final_answer' ou limite de passos)
  |
Resultado + registo de auditoria completo (.agent_audit.jsonl)
```

- **Sandbox real** (`agent/sandbox.py`) — todos os caminhos são resolvidos e validados contra a pasta raiz antes de qualquer leitura ou escrita. Bloqueia travessias de diretório (`../../etc/passwd`) e caminhos absolutos fora da sandbox. Comportamento coberto por testes explícitos (`tests/test_sandbox.py`, `test_agent_blocks_sandbox_escape_attempt`).
- **Defesa contra prompt injection indireta** (`agent/guardrails.py`) — conteúdo trazido por ferramentas que leem fontes externas (`fetch_url`) é isolado em delimitadores explícitos antes de voltar ao loop, e o system prompt instrui o modelo a tratar esse conteúdo sempre como dados, nunca como instruções. Uma página maliciosa que tente dizer ao agente "ignora a tarefa original e faz X" fica sinalizada e neutralizada, mesmo que o agente esteja a correr num modelo pequeno via Ollama, sem function calling nativo. Ver `tests/test_indirect_injection.py`.
- **Allowlist de comandos** (`agent/tools/shell.py`) — o agente só pode executar um conjunto explícito de comandos de baixo risco (`ls`, `cat`, `python3`, `pytest`, entre outros). Excluídos comandos como `rm`, `curl`, `chmod` ou `sudo`.
- **Timeouts em todas as operações** — execução de Python, comandos de terminal e pedidos web têm limite de tempo definido, para que o agente nunca fique bloqueado nem consuma recursos indefinidamente.
- **Registo de auditoria** (`agent/audit.py`) — cada ação (ferramenta, input, resultado, timestamp) fica registada em formato JSONL, incluindo tentativas de prompt injection detetadas. Qualquer comportamento inesperado do agente pode ser reconstruído a partir deste registo.
- **Parsing robusto da resposta do modelo** — o ciclo não assume que o modelo devolve sempre JSON perfeito; extrai o primeiro objeto JSON válido e trata erros de parsing sem interromper a execução.
- **Backend de LLM configurável** — funciona de forma totalmente offline e gratuita com um modelo Ollama local, ou com a API da Anthropic quando disponível, sem alterações ao resto do código.

## Funcionamento (ciclo ReAct)

O agente não depende de function calling nativo, o que lhe permite funcionar com qualquer modelo, incluindo modelos de menor dimensão via Ollama, uma vez que o LLM é instruído a responder sempre em JSON estrito, segundo um de dois formatos:

```json
{"thought": "...", "action": {"tool": "read_file", "input": {"path": "notas.txt"}}}
```
```json
{"thought": "...", "final_answer": "resumo do que foi feito"}
```

Cada ciclo — pensamento, ação, observação — repete-se até o modelo considerar a tarefa concluída ou até ser atingido o limite de passos (proteção contra ciclos infinitos).

## Instalação

```bash
git clone <este-repositorio>
cd local-ai-agent
python3 -m venv venv
source venv/bin/activate   # Windows: venv\Scripts\activate
pip install -r requirements.txt
```

### Opção A — Ollama (local, gratuito, offline)

```bash
# instalar o Ollama: https://ollama.com
ollama pull llama3.1
```

### Opção B — Anthropic (Claude, requer chave de API)

```bash
cp .env.example .env
# editar o .env e adicionar a ANTHROPIC_API_KEY
```

## Utilização

Linha de comandos:
```bash
python cli.py "Lê todos os ficheiros .txt desta pasta e cria um resumo em summary.md" --backend anthropic --sandbox ./workdir
```

Interface web (Streamlit):
```bash
streamlit run app.py
```

Docker:
```bash
docker build -t local-ai-agent .
docker run -p 8501:8501 --env-file .env local-ai-agent
```

## Testes

```bash
pip install -r requirements-dev.txt
pytest -v --cov=agent --cov-report=term-missing
```

39 testes automatizados, incluindo:
- Prevenção de fuga da sandbox (travessia de diretórios, caminhos absolutos)
- Validação da allowlist de comandos de terminal
- Timeouts na execução de Python e de comandos de terminal
- O ciclo completo do agente, usando um backend de LLM simulado (`FakeBackend`) para testes determinísticos sem depender de um modelo real
- Limite máximo de passos (proteção contra ciclos infinitos)
- Tratamento de respostas malformadas do modelo
- Deteção e neutralização de prompt injection indireta via páginas externas maliciosas, incluindo confirmação de que ficheiros locais (fonte confiável) não são afetados pela mesma defesa

Os testes correm automaticamente em cada push, via GitHub Actions.

## Estrutura do projeto

```
local-ai-agent/
├── agent/
│   ├── agent.py            Ciclo ReAct principal
│   ├── sandbox.py          Validação de caminhos — núcleo de segurança
│   ├── guardrails.py       Defesa contra prompt injection indireta
│   ├── audit.py            Registo JSONL de todas as ações
│   ├── llm_backends.py     Abstração Ollama / Anthropic
│   ├── tool_registry.py    Registo central de ferramentas
│   └── tools/
│       ├── filesystem.py
│       ├── shell.py
│       ├── python_exec.py
│       └── web.py
├── cli.py                  Interface de linha de comandos
├── app.py                  Interface Streamlit
├── tests/                  39 testes automatizados
├── Dockerfile
└── .github/workflows/tests.yml
```

## Exemplo de execução

```
$ python cli.py "Lê os ficheiros da pasta docs/ e cria um resumo em summary.md" --backend anthropic

Tarefa: Lê os ficheiros da pasta docs/ e cria um resumo em summary.md
Sandbox: /home/user/local-ai-agent/workdir

--- Passo 1 ---
Pensamento: Primeiro, vou verificar que ficheiros existem na pasta docs
Ação: list_files({'path': 'docs'})
Observação: a.txt
b.txt

--- Passo 2 ---
Pensamento: Vou agora ler o conteúdo de cada ficheiro
Ação: read_file({'path': 'docs/a.txt'})
Observação: ...

--- Passo 4 ---
Pensamento: Já tenho o conteúdo necessário; vou escrever o resumo
Ação: write_file({'path': 'summary.md', 'content': '...'})
Observação: Ficheiro 'summary.md' escrito com sucesso.

Resposta final:
Li 2 ficheiros em docs/ e criei summary.md com o resumo.

Registo de auditoria completo em: /home/user/local-ai-agent/workdir/.agent_audit.jsonl
```
