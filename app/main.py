from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles

from . import config, rag
from .schemas import ChatRequest, ChatResponse

app = FastAPI(
    title="AI 知识库问答模板",
    description="Vue3 + FastAPI + LangChain + Chroma 的 RAG 问答模板",
    version="0.1.0",
)

if config.CORS_ORIGINS:
    app.add_middleware(
        CORSMiddleware,
        allow_origins=config.CORS_ORIGINS,
        allow_credentials=False,
        allow_methods=["*"],
        allow_headers=["*"],
    )


@app.get("/api/health")
def health():
    return {"status": "ok", "service": "ai-qa-template"}


@app.post("/api/chat", response_model=ChatResponse)
def chat(request: ChatRequest):
    try:
        answer, sources = rag.answer_question(request.question.strip())
        return ChatResponse(answer=answer, sources=sources)
    except RuntimeError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=500, detail="问答服务异常，请查看后端日志") from exc


@app.post("/api/chat/stream")
def chat_stream(request: ChatRequest):
    return StreamingResponse(
        rag.stream_answer(request.question.strip()),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no",
        },
    )


@app.get("/")
def index():
    if (config.STATIC_DIR / "index.html").exists():
        return FileResponse(config.STATIC_DIR / "index.html")
    return {
        "service": "ai-qa-template",
        "message": "前端未构建。开发时请访问 Vite 的 5173 端口，或先执行 npm run build。",
        "docs": "/docs",
    }


if (config.STATIC_DIR / "assets").exists():
    app.mount(
        "/assets",
        StaticFiles(directory=config.STATIC_DIR / "assets"),
        name="assets",
    )


@app.get("/{path:path}")
def spa(path: str):
    static_file = config.STATIC_DIR / path
    if static_file.is_file():
        return FileResponse(static_file)
    index_file = config.STATIC_DIR / "index.html"
    if index_file.exists():
        return FileResponse(index_file)
    raise HTTPException(status_code=404, detail="Not Found")
