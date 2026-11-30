import json
from functools import lru_cache
from pathlib import Path
from typing import Iterator

from langchain_chroma import Chroma
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_openai import ChatOpenAI

from . import config

NO_ANSWER = "回答文档中未提及。"

PROMPT = """只能依据下面给出的上下文回答问题，不得使用上下文之外的任何知识。
如果上下文内容不足以回答问题，请只输出这句话：回答文档中未提及。

上下文：{context}
问题：{question}
"""


def _embedding_model_name() -> str:
    raw = config.EMBEDDING_MODEL
    candidate = Path(raw)
    if candidate.is_dir():
        return str(candidate.resolve())
    candidate = config.BASE_DIR / raw
    if candidate.is_dir():
        return str(candidate.resolve())
    return raw


@lru_cache(maxsize=1)
def get_embeddings() -> HuggingFaceEmbeddings:
    return HuggingFaceEmbeddings(
        model_name=_embedding_model_name(),
        encode_kwargs={"normalize_embeddings": True},
    )


@lru_cache(maxsize=1)
def get_db() -> Chroma:
    if not config.CHROMA_DIR.exists():
        raise RuntimeError(
            "向量库不存在，请先运行：cd backend && python -m app.ingest"
        )
    return Chroma(
        persist_directory=str(config.CHROMA_DIR),
        embedding_function=get_embeddings(),
    )


@lru_cache(maxsize=1)
def get_llm() -> ChatOpenAI:
    if not config.QIANWEN_API_KEY:
        raise RuntimeError("缺少 QIANWEN_API_KEY，请复制 backend/.env.example 为 .env 并填写")
    return ChatOpenAI(
        model=config.QIANWEN_MODEL,
        api_key=config.QIANWEN_API_KEY,
        base_url=config.QIANWEN_BASE_URL,
        temperature=0.1,
    )


def _source_items(docs) -> list[dict]:
    items = []
    for doc in docs:
        source = Path(str(doc.metadata.get("source", ""))).name
        page = doc.metadata.get("page")
        items.append(
            {
                "content": doc.page_content,
                "source": source,
                "page": page if isinstance(page, int) else None,
            }
        )
    return items


def _context(docs) -> str:
    return "\n\n".join(
        f"[{i + 1}] {doc.page_content}" for i, doc in enumerate(docs)
    )


def answer_question(question: str) -> tuple[str, list[dict]]:
    docs = get_db().similarity_search(question, k=3)
    if not docs:
        return NO_ANSWER, []
    answer = get_llm().invoke(PROMPT.format(context=_context(docs), question=question)).content
    return answer, _source_items(docs)


def _sse(payload: dict) -> str:
    return f"data: {json.dumps(payload, ensure_ascii=False)}\n\n"


def stream_answer(question: str) -> Iterator[str]:
    try:
        docs = get_db().similarity_search(question, k=3)
        yield _sse({"type": "sources", "sources": _source_items(docs)})

        if not docs:
            yield _sse({"type": "token", "content": NO_ANSWER})
            yield _sse({"type": "done"})
            return

        full_prompt = PROMPT.format(context=_context(docs), question=question)
        for chunk in get_llm().stream(full_prompt):
            text = chunk.content
            if text:
                yield _sse({"type": "token", "content": text})

        yield _sse({"type": "done"})
    except Exception as exc:
        yield _sse({"type": "error", "message": str(exc)})
