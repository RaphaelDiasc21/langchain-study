
from dotenv import load_dotenv
from anthropic import Anthropic
import os


from langchain.agents import create_agent

def get_sum(num1: int,num2: int) -> str:
    """Realizar a soma dos dois numeros passados pelo usuario"""
    print("TESTEEE SUM")
    return num1 + num2
    


def get_multiply(num1: int,num2: int) -> str:
    """Realizar a multiplicao dos dois numeros passados pelo usuario"""
    print("TESTEEE MULTIPLY")
    return num1 * num2
    

agent = create_agent(
    model="claude-sonnet-4-6",
    tools=[get_sum,get_multiply],
    system_prompt="You are a helpful mathematician",
)




def main() -> None:
    load_dotenv()

    print("Agente pronto. Digite 'sair' para encerrar.\n")

    while True:
        try:
            user_input = input("Você: ").strip()
        except (EOFError, KeyboardInterrupt):
            break
        if user_input.lower() in {"sair", "exit", "quit"}:
            break
        if not user_input:
            continue

        result = agent.invoke(
             {"messages": [{"role": "user", "content": user_input}]}
        )
        print(result["messages"][-1].content_blocks)



if __name__ == "__main__":
    main()
