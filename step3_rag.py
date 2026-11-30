import os
import sys

from dotenv import load_dotenv
from langchain_chroma import Chroma
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_openai import ChatOpenAI

sys.stdout.reconfigure(encoding="utf-8")
load_dotenv()

# 8
embeddings = HuggingFaceEmbeddings(
    model_name="BAAI/bge-base-zh-v1.5",
    encode_kwargs={"normalize_embeddings": True},
)
db = Chroma(persist_directory="./chroma_db", embedding_function=embeddings)

# 11
llm = ChatOpenAI(
    model="qwen-plus",
    api_key=os.getenv("QIANWEN_API_KEY"),
    base_url=os.getenv("QIANWEN_BASE_URL"),
    temperature=0.1,
)

# 10
PROMPT = """只能依据下面给出的上下文回答问题，不得使用上下文之外的任何知识。
如果上下文内容不足以回答问题，请只输出这句话：回答文档中未提及。

上下文：{context}
问题：{question}
"""


def rag_answer(question: str) -> tuple[str, list[str]]:
    docs = db.similarity_search(question, k=3)
    if not docs:
        return "回答文档中未提及。", []

    context = "\n\n".join(f"[{i + 1}] {d.page_content}" for i, d in enumerate(docs))
    answer = llm.invoke(PROMPT.format(context=context, question=question)).content
    return answer, [d.page_content for d in docs]


if __name__ == "__main__":
    ans, srcs = rag_answer("大模型可以用于哪些毕业设计方向？")
    print("回答:", ans)
    print("来源条数:", len(srcs))