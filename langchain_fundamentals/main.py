from dotenv import load_dotenv
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser
from langchain_core.runnables import Runnable, RunnableParallel, RunnablePassthrough, chain, RunnableLambda
from langchain_anthropic import ChatAnthropic


class Print_test(Runnable):
    def invoke(self, input, config,**kwargs):
        return input.upper()

load_dotenv()
model = ChatAnthropic(model="claude-sonnet-4-6",temperature=0.0)
output = StrOutputParser()

prompt = ChatPromptTemplate.from_template("Answer the question: {question}")

# printablle = Print_test()

# chain = prompt | model | output | printablle

# questions = [
#     {"question": "What is the capital of Nigeria ?"},
#     {"question": "What the begging of everything we  know ?"}
# ]
# responde = chain.batch(questions)

# print(responde)


# RUNNABLE IN PARALLEL


# setup = RunnableParallel(
#     seriouslly=(ChatPromptTemplate.from_template("Answer the question seriouslly: {question}") | model  | output),
#     funny=(ChatPromptTemplate.from_template("Answer the question funny: {question}") | model | output)
# )



# out = setup.invoke({"What is a skateboarder?"})
# print(out)



@chain
def appy_upper(pedido:dict) -> dict:
    return {
        **pedido,
        "upper": pedido["valor"] * 10
    }


chain = appy_upper | RunnableLambda(lambda p: p["upper"])


result = chain.invoke({"valor": 10}) 

print(result)


