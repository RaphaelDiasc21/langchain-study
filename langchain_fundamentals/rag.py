from operator import itemgetter
from dotenv import load_dotenv
from langchain_anthropic import ChatAnthropic
from langchain_core.documents import Document
from langchain_core.output_parsers import StrOutputParser
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.runnables import RunnableParallel, RunnablePassthrough
from langchain_core.vectorstores import InMemoryVectorStore
from langchain_huggingface import HuggingFaceEmbeddings

load_dotenv()
embeddings = HuggingFaceEmbeddings(
    model_name="sentence-transformers/all-MiniLM-L6-v2",
    encode_kwargs={"normalize_embeddings": True}
)

docs = [
    Document(
        page_content="Os horarios de atendimento da loja 1: segunda a sexta em horario comercial, fim de semana a loja nao abre. Os horarios de atendimento da loja 2, todos os dias 24 horas por dia",
        metadata={"fonte": "Horarios_de_funcionamento.md"}
    )
]

vectorstore = InMemoryVectorStore.from_documents(docs, embeddings)
retriever = vectorstore.as_retriever()

model = ChatAnthropic(model="claude-sonnet-4-6", temperature=0.0)

prompt = ChatPromptTemplate.from_template(
    "Responda com base no contexto: {context}\n\nPergunta: {question}"
)

def format_docs(docs):
    return "\n\n".join(doc.page_content for doc in docs)

# itemgetter("pergunta") extrai o valor da chave passada no .invoke()
setup = RunnableParallel(
    context=itemgetter("pergunta") | retriever | format_docs,
    question=itemgetter("pergunta")
)

chain = setup | RunnablePassthrough.assign(
    resposta=prompt | model | StrOutputParser()
)

resultado = chain.invoke({"pergunta": "A loja 1 vai estar aberta aos sabados ?"})
print(resultado["resposta"])