"""Loop agêntico: chama o Claude, executa as ferramentas pedidas e repete
até o modelo terminar (stop_reason == "end_turn")."""

import anthropic

from .tools import execute_tool, tool_definitions

MODEL = "claude-opus-5-5"
SYSTEM_PROMPT = (
    "Você é um assistente prestativo que responde em português. "
    "Use as ferramentas disponíveis sempre que elas ajudarem a responder com precisão."
)


class Agent:
    def __init__(self, max_iterations: int = 10, verbose: bool = True):
        self.client = anthropic.Anthropic()  # lê ANTHROPIC_API_KEY do ambiente
        self.messages: list[dict] = []  # histórico da conversa (a API é stateless)
        self.max_iterations = max_iterations
        self.verbose = verbose

    def run(self, user_input: str) -> str:
        self.messages.append({"role": "user", "content": user_input})

        for _ in range(self.max_iterations):
            response = self.client.beta.messages.create(
                model=MODEL,
                max_tokens=16000,
                system=SYSTEM_PROMPT,
                tools=tool_definitions(),
                messages=self.messages,
                output_config={"effort": "medium"},
                # Se o modelo recusar por política, a API tenta outro modelo automaticamente
                betas=["server-side-fallback-2026-07-01"],
                fallbacks="default",
            )

            # Sempre devolva o content completo (inclui blocos thinking/tool_use)
            self.messages.append({"role": "assistant", "content": response.content})

            if response.stop_reason == "refusal":
                return "[O modelo recusou a solicitação.]"
            if response.stop_reason == "max_tokens":
                return _text(response) + "\n[Resposta truncada: max_tokens atingido.]"
            if response.stop_reason != "tool_use":
                return _text(response)

            # Executa TODAS as chamadas e devolve os resultados numa única mensagem
            tool_results = []
            for block in response.content:
                if block.type != "tool_use":
                    continue
                result, is_error = execute_tool(block.name, block.input)
                if self.verbose:
                    print(f"  🔧 {block.name}({block.input}) -> {result}")
                tool_results.append(
                    {
                        "type": "tool_result",
                        "tool_use_id": block.id,
                        "content": result,
                        "is_error": is_error,
                    }
                )
            self.messages.append({"role": "user", "content": tool_results})

        return "[Limite de iterações atingido.]"


def _text(response) -> str:
    return "".join(b.text for b in response.content if b.type == "text")
