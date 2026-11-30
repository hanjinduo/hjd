import json
import shutil
import sys
from pathlib import Path

from langchain_chroma import Chroma
from langchain_community.document_loaders import PyPDFLoader, TextLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter

from . import config
from .rag import get_embeddings

TEXT_SUFFIXES = {".md", ".txt"}


def load_documents() -> list:
    if not config.SOURCE_DIR.exists():
        raise SystemExit(f"知识库目录不存在：{config.SOURCE_DIR}")

    docs = []
    files = sorted(
        path
        for path in config.SOURCE_DIR.rglob("*")
        if path.is_file() and not path.name.startswith(".")
    )
    for path in files:
        suffix = path.suffix.lower()
        try:
            if suffix == ".pdf":
                docs.extend(PyPDFLoader(str(path)).load())
                print(f"读取 PDF：{path.name}")
            elif suffix in TEXT_SUFFIXES:
                docs.extend(TextLoader(str(path), encoding="utf-8").load())
                print(f"读取文本：{path.name}")
            else:
                print(f"跳过不支持的文件：{path.name}")
        except Exception as exc:
            print(f"跳过读取失败的文件：{path.name}（{exc}）")

    if not docs:
        raise SystemExit(
            f"{config.SOURCE_DIR} 里没有可读取的 PDF/Markdown/TXT，请先放入知识库文件"
        )
    return docs


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    docs = load_documents()
    print(f"Document 数量：{len(docs)}")

    splitter = RecursiveCharacterTextSplitter(
        chunk_size=400,
        chunk_overlap=50,
        length_function=len,
        add_start_index=True,
        separators=["\n\n", "\n", "。", "！", "？", "；", "，", " ", ""],
    )
    chunks = splitter.split_documents(docs)
    print(f"chunk 总数：{len(chunks)}")

    data_dir = config.BASE_DIR / "data"
    data_dir.mkdir(parents=True, exist_ok=True)
    chunks_path = data_dir / "chunks.json"
    chunks_path.write_text(
        json.dumps(
            [
                {"page_content": c.page_content, "metadata": c.metadata}
                for c in chunks
            ],
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )
    print(f"已写入：{chunks_path}")

    shutil.rmtree(config.CHROMA_DIR, ignore_errors=True)
    config.CHROMA_DIR.mkdir(parents=True, exist_ok=True)
    db = Chroma.from_documents(
        chunks,
        get_embeddings(),
        persist_directory=str(config.CHROMA_DIR),
        collection_metadata={"hnsw:space": "cosine"},
    )
    print(f"入库条数：{db._collection.count()}")
    print(f"向量库目录：{config.CHROMA_DIR}")


if __name__ == "__main__":
    main()
