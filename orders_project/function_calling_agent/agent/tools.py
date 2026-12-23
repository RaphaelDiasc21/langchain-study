"""Registro de ferramentas (functions) que o agente pode chamar.

Para adicionar uma nova ferramenta:
  1. Escreva a função Python.
  2. Decore com @tool(...) informando descrição e JSON Schema dos parâmetros.
"""

import ast
import operator
from datetime import datetime
from typing import Any, Callable
from zoneinfo import ZoneInfo

# nome -> {"definition": dict enviado à API, "fn": função Python}
REGISTRY: dict[str, dict[str, Any]] = {}


def tool(description: str, properties: dict, required: list[str] | None = None):
    """Registra uma função como ferramenta disponível para o Claude."""

    def decorator(fn: Callable[..., Any]):
        REGISTRY[fn.__name__] = {
            "definition": {
                "name": fn.__name__,
                "description": description,
                "strict": True,  # garante que o input respeite o schema
                "input_schema": {
                    "type": "object",
                    "properties": properties,
                    "required": required or list(properties),
                    "additionalProperties": False,
                },
            },
            "fn": fn,
        }
        return fn

    return decorator


def tool_definitions() -> list[dict]:
    return [entry["definition"] for entry in REGISTRY.values()]


def execute_tool(name: str, tool_input: dict) -> tuple[str, bool]:
    """Executa a ferramenta. Retorna (resultado, is_error)."""
    entry = REGISTRY.get(name)
    if entry is None:
        return f"Ferramenta desconhecida: {name}", True
    try:
        return str(entry["fn"](**tool_input)), False
    except Exception as e:  # erro vira tool_result com is_error=True
        return f"Erro ao executar {name}: {e}", True


# --------------------------------------------------------------------------
# Ferramentas de exemplo
# --------------------------------------------------------------------------


@tool(
    description="Retorna a data e hora atual em um fuso horário IANA (ex: America/Sao_Paulo).",
    properties={
        "timezone": {"type": "string", "description": "Fuso horário IANA."},
    },
)
def get_current_time(timezone: str) -> str:
    return datetime.now(ZoneInfo(timezone)).strftime("%Y-%m-%d %H:%M:%S %Z")


_OPS = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.Pow: operator.pow,
    ast.Mod: operator.mod,
    ast.USub: operator.neg,
}


def _eval(node: ast.AST) -> float:
    if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)):
        return node.value
    if isinstance(node, ast.BinOp) and type(node.op) in _OPS:
        return _OPS[type(node.op)](_eval(node.left), _eval(node.right))
    if isinstance(node, ast.UnaryOp) and type(node.op) in _OPS:
        return _OPS[type(node.op)](_eval(node.operand))
    raise ValueError("expressão não suportada")


@tool(
    description="Avalia uma expressão aritmética (+, -, *, /, **, %). Use para qualquer conta.",
    properties={
        "expression": {"type": "string", "description": "Ex: (12.5 * 3) / 2"},
    },
)
def calculator(expression: str) -> str:
    return str(_eval(ast.parse(expression, mode="eval").body))


@tool(
    description="Consulta o clima atual de uma cidade (dados simulados para demonstração).",
    properties={
        "city": {"type": "string", "description": "Nome da cidade."},
        "unit": {"type": "string", "enum": ["celsius", "fahrenheit"]},
    },
)
def get_weather(city: str, unit: str) -> str:
    fake = {"são paulo": 24, "rio de janeiro": 31, "curitiba": 16}
    temp_c = fake.get(city.lower())
    if temp_c is None:
        raise ValueError(f"cidade '{city}' não encontrada")
    temp = temp_c if unit == "celsius" else temp_c * 9 / 5 + 32
    return f"{city}: {temp:.0f}°{'C' if unit == 'celsius' else 'F'}, céu parcialmente nublado"
