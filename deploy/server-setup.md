# 服务器初始化（Ubuntu 22.04 示例）

以下命令假设用 `deploy` 用户部署，服务目录是 `/opt/hjd`，FastAPI 监听 `127.0.0.1:8000`，Nginx 对外提供 80 端口。

## 1. 建用户和目录

```bash
sudo adduser --disabled-password --gecos "" deploy
sudo mkdir -p /opt/hjd/{releases,incoming,data,models}
sudo chown -R deploy:deploy /opt/hjd
```

给 `deploy` 免密重启服务的权限：

```bash
sudo visudo -f /etc/sudoers.d/hjd
```

写入（`systemctl` 路径用 `command -v systemctl` 确认）：

```text
deploy ALL=(ALL) NOPASSWD: /bin/systemctl restart hjd, /bin/systemctl status hjd
```

## 2. Python 环境

```bash
sudo apt update
sudo apt install -y python3.11 python3.11-venv nginx curl
sudo -u deploy python3.11 -m venv /opt/hjd/venv
sudo -u deploy /opt/hjd/venv/bin/pip install -U pip
```

Node 不需要装在服务器上，前端在 GitHub Actions 或本地构建。

## 3. 环境变量

```bash
sudo -u deploy nano /opt/hjd/.env
```

```dotenv
QIANWEN_API_KEY=sk-你的Key
QIANWEN_BASE_URL=https://dashscope.aliyuncs.com/compatible-mode/v1
QIANWEN_MODEL=qwen-plus

EMBEDDING_MODEL=/opt/hjd/models/bge-base-zh-v1.5
CHROMA_DIR=/opt/hjd/chroma_db
SOURCE_DIR=/opt/hjd/data
CORS_ORIGINS=https://你的域名

HF_HOME=/opt/hjd/models
```

```bash
sudo chmod 600 /opt/hjd/.env
sudo chown deploy:deploy /opt/hjd/.env
```

## 4. 预下载嵌入模型

```bash
sudo -u deploy env HF_HOME=/opt/hjd/models \
  /opt/hjd/venv/bin/python -c \
  "from sentence_transformers import SentenceTransformer; SentenceTransformer('BAAI/bge-base-zh-v1.5').save_pretrained('/opt/hjd/models/bge-base-zh-v1.5')"
```

国内网络可以先设置 `HF_ENDPOINT=https://hf-mirror.com`。

## 5. 知识库入库（首次部署后执行）

第一次部署前 `/opt/hjd/current` 还不存在，所以先完成下面的 systemd / Nginx / Secrets，让第一次部署跑完，再回来入库。

把 PDF / Markdown / TXT 传到 `/opt/hjd/data`，然后：

```bash
sudo -u deploy bash -c 'set -a; . /opt/hjd/.env; set +a; cd /opt/hjd/current && /opt/hjd/venv/bin/python -m app.ingest'
```

## 6. systemd

在本地仓库把 unit 文件传到服务器：

```bash
scp deploy/hjd.service deploy@你的服务器:/tmp/hjd.service
```

服务器上：

```bash
sudo cp /tmp/hjd.service /etc/systemd/system/hjd.service
sudo systemctl daemon-reload
sudo systemctl enable hjd
```

只 `enable`，不要 `--now`：首次部署会创建 `/opt/hjd/current`，Actions 里再重启服务。

## 7. Nginx

```bash
scp deploy/nginx.conf deploy@你的服务器:/tmp/hjd.conf
```

服务器上：

```bash
sudo cp /tmp/hjd.conf /etc/nginx/conf.d/hjd.conf
sudo nginx -t
sudo systemctl reload nginx
```

## 8. GitHub Secrets

在仓库 `Settings -> Secrets and variables -> Actions` 添加：

- `SERVER_HOST`：服务器 IP 或域名
- `SERVER_USER`：`deploy`
- `SERVER_SSH_KEY`：`deploy` 用户的私钥全文
- `SERVER_PORT`：可选，默认 22

服务器上把公钥放进 `/home/deploy/.ssh/authorized_keys`，权限 `600`。

## 9. 首次部署

推送到 `main` 后，Actions 会：

1. 构建前端
2. 打包 `app`、`frontend/dist`、`deploy`、`requirements.txt`
3. 上传到 `/opt/hjd/incoming`
4. 解压到 `/opt/hjd/releases/<sha>`
5. 安装依赖、切换 `current` 软链
6. 重启 `hjd`，连续健康检查
7. 失败自动回滚到上一个 release

健康检查地址：`http://127.0.0.1:8000/api/health`。

## 10. 内网服务器（192.168.232.128）

GitHub 云端 runner 无法访问内网，改用本地脚本：

```powershell
cd "C:\Users\lenovo\Desktop\韩金铎\hjd"
.\deploy\deploy-local.ps1
```

脚本会构建、打包、scp 到 `/opt/hjd/incoming`、解压、切软链、重启并检查健康状态。

## 11. HTTPS（可选）

```bash
sudo apt install -y certbot python3-certbot-nginx
sudo certbot --nginx -d 你的域名
```

SSE 已经关闭代理缓冲，证书配好后直接可用。
