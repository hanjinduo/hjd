import json
import sys

from langchain_community.document_loaders import PyPDFLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter

sys.stdout.reconfigure(encoding="utf-8")

PDF = "data/大模型在计算机毕业设计中的应用研究.pdf"

#1
docs = PyPDFLoader(PDF).load()
print("Document 数量:", len(docs))

#2
splitter = RecursiveCharacterTextSplitter(
    chunk_size=400,
    chunk_overlap=50,
    length_function=len,
    add_start_index=True,
    separators=["\n\n", "\n", "。", "！", "？", "；", "，", " ", ""],
)
chunks = splitter.split_documents(docs)
print("chunk 总数:", len(chunks))
print("第 3 个 chunk:\n", chunks[2].page_content)

#3
data = [{"page_content": c.page_content, "metadata": c.metadata} for c in chunks]
json.dump(data, open("data/chunks.json", "w", encoding="utf-8"), ensure_ascii=False, indent=2)
print("已写入 data/chunks.json")
