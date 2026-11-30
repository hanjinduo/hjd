# hjd · AI 知识库问答模板

基于 `hjd` 原来的 RAG 流程改成的 Vue3 + FastAPI 模板：保留 PDF 切分、向量入库、检索增强的 4 个分步脚本，同时提供可直接部署的 `app` 后端和 Vue3 聊天页。

## 目录

```text
app/
  config.py      # 环境变量与路径
  schemas.py     # 请求/响应模型
  rag.py         # 检索 + 通义千问回答
  ingest.py      # 知识库入库
  main.py        # FastAPI 入口
data/            # 放 PDF / Markdown / TXT
chroma_db/       # 向量库（本地生成，不提交）
frontend/        # Vue3 + Vite 聊天页
deploy/          # systemd、Nginx、服务器初始化、本地部署脚本
.github/workflows/deploy.yml
step1_split.py   # 原始流程：切分
step2_vecyor.py  # 原始流程：PDF 切块
step3_rag.py     # 原始流程：检索 + 回答
step4_api.py     # 兼容旧入口，实际指向 app.main
```

## 本地启动

### 后端

```powershell
cd "C:\Users\lenovo\Desktop\韩金铎\hjd"
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt

copy .env.example .env
# 编辑 .env，把 QIANWEN_API_KEY 换成自己的 Key

python -m app.ingest
uvicorn app.main:app --reload --port 8000
```

接口文档：`http://127.0.0.1:8000/docs`

### 前端

```powershell
cd frontend
npm install
npm run dev
```

打开 `http://127.0.0.1:5173`，Vite 会把 `/api` 代理到 `8000`。

## 换知识库

把 PDF、Markdown 或 TXT 放进 `data/`，然后：

```powershell
python -m app.ingest
```

会重建 `chroma_db/`，并把 chunk 写到 `data/chunks.json`。改完重启后端。

## 接口

- `GET /api/health`
- `POST /api/chat`：普通问答，返回 `answer` + `sources`
- `POST /api/chat/stream`：SSE 流式问答，前端默认使用

```json
{ "question": "大模型可以用于哪些毕业设计方向？" }
```

## 自动化部署

### 方式一：GitHub Actions + 公网服务器

在仓库 `Settings -> Secrets and variables -> Actions` 添加：

- `SERVER_HOST`：服务器公网 IP 或域名
- `SERVER_USER`：`deploy`
- `SERVER_SSH_KEY`：服务器登录私钥全文
- `SERVER_PORT`：可选，默认 22

服务器初始化、systemd、Nginx 见 `deploy/server-setup.md`。推送到 `main` 后会自动构建前端、打包、上传、切换软链、重启并做健康检查，失败回滚。

### 方式二：局域网服务器（192.168.232.128）

GitHub 云端 runner 无法访问内网，直接在本地执行：

```powershell
cd "C:\Users\lenovo\Desktop\韩金铎\hjd"
.\deploy\deploy-local.ps1
```

脚本会构建前端、打包、通过 SSH 上传到 `/opt/hjd`、切换 release 并重启 `hjd` 服务。

首次使用前，服务器需要按 `deploy/server-setup.md` 建好 `/opt/hjd`、venv、`.env`、systemd 和 Nginx。

## 注意

- `.env` 不进仓库，只提交 `.env.example`。
- `chroma_db/`、`data/chunks.json`、`data/*.pdf` 不进仓库。
- 嵌入模型默认在线加载；国内服务器可保留 `HF_ENDPOINT=https://hf-mirror.com`，或预下载后用 `EMBEDDING_MODEL` 指向本地目录。
