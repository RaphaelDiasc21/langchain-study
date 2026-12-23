
from dotenv import load_dotenv
import os
import requests

from langchain.agents import create_agent

def get_orders() -> str:
    """Get all orders from orders API. The response from the API is a JSON array of orders"""
    print("TESTEEE SUM")
    return requests.get("http://localhost:5000/pp/orders").json()
    

def update_order_status(order_id: int, status: str) -> str:
    """Update the order status by passing the id of the order and the status value"""
    print("TESTEEE SUM UPDATE")
    return requests.patch(f"http://localhost:5000/pp/orders/{order_id}", json={"status": status}).json()
    


# def get_multiply(num1: int,num2: int) -> str:
#     """Realizar a multiplicao dos dois numeros passados pelo usuario"""
#     print("TESTEEE MULTIPLY")
#     return num1 * num2
    

agent = create_agent(
    model="claude-sonnet-4-6",
    tools=[get_orders,update_order_status],
    system_prompt="You are a specialist on the orders api",
)




def main() -> None:
    load_dotenv()
    print(requests.get("http://localhost:5000/pp/orders").json())
    print(os.environ.get("ANTHROPIC_API_KEY"))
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
