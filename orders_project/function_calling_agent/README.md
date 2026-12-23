# Function Calling Agent

Agente em Python usando a SDK oficial da Anthropic (`anthropic`) com function calling (tool use).

## Setup

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
cp .env.example .env   # coloque sua ANTHROPIC_API_KEY
.venv/bin/python main.py
```

## Estrutura

- `agent/tools.py` — registro de ferramentas (`@tool`) + ferramentas de exemplo
- `agent/agent.py` — loop agêntico (chama o Claude → executa tools → devolve resultados)
- `main.py` — CLI interativa

## Adicionando uma ferramenta

```python
@tool(
    description="Busca um pedido pelo ID.",
    properties={"order_id": {"type": "integer"}},
)
def get_order(order_id: int) -> str:
    ...
```
