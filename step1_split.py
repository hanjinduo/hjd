import json
import shutil
import sys

from langchain_chroma import Chroma
from langchain_core.documents import Document
from langchain_huggingface import HuggingFaceEmbeddings

sys.stdout.reconfigure(encoding="utf-8")

QUERY = "大模型可以用于哪些毕业设计方向？"

records = json.load(open("data/chunks.json", encoding="utf-8"))
docs = [Document(page_content=r["page_content"], metadata=r["metadata"]) for r in records]
print("Document 数量:", len(docs))

embeddings = HuggingFaceEmbeddings(
    model_name="BAAI/bge-base-zh-v1.5",
    encode_kwargs={"normalize_embeddings": True},
)
print("向量维度:", len(embeddings.embed_query("测试")))

# 6
shutil.rmtree("./chroma_db", ignore_errors=True)
db = Chroma.from_documents(
    docs,
    embeddings,
    persist_directory="./chroma_db",
    collection_metadata={"hnsw:space": "cosine"},
)
print("入库条数:", db._collection.count())

# 7
for doc, dist in db.similarity_search_with_score(QUERY, k=2):
    print(f"\n距离={dist:.4f}  相似度={1 - dist:.4f}\n{doc.page_content}")