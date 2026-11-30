param(
    [string]$Server = "192.168.232.128",
    [string]$User = "root",
    [int]$Port = 22,
    [string]$RemoteDir = "/opt/hjd",
    [string]$Service = "hjd"
)

$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $PSScriptRoot
$Target = "$User@$Server"

Write-Host "==> 构建前端" -ForegroundColor Cyan
Push-Location (Join-Path $Root "frontend")
try {
    if (-not (Test-Path "node_modules")) {
        npm install --no-audit --no-fund
    }
    npm run build
} finally {
    Pop-Location
}

Write-Host "==> 同步前端到 static" -ForegroundColor Cyan
$Static = Join-Path $Root "static"
New-Item -ItemType Directory -Force -Path $Static | Out-Null
Get-ChildItem $Static -Force | Remove-Item -Recurse -Force
Copy-Item (Join-Path $Root "frontend\dist\*") $Static -Recurse -Force

Write-Host "==> 打包" -ForegroundColor Cyan
$Stamp = Get-Date -Format "yyyyMMddHHmmss"
$Tar = Join-Path $env:TEMP "hjd-release-$Stamp.tar.gz"
if (Test-Path $Tar) { Remove-Item $Tar -Force }
Push-Location $Root
try {
    tar -czf $Tar app frontend/dist static deploy requirements.txt .env.example
} finally {
    Pop-Location
}

Write-Host "==> 上传到 $Target`:$RemoteDir" -ForegroundColor Cyan
ssh -p $Port -o StrictHostKeyChecking=no $Target "mkdir -p $RemoteDir/incoming $RemoteDir/releases"
scp -P $Port -o StrictHostKeyChecking=no $Tar "${Target}:$RemoteDir/incoming/release.tar.gz"

$RemoteScript = @'
set -e
PREV="$(readlink -f __REMOTE__/current || true)"
RELEASE="__REMOTE__/releases/__STAMP__"
mkdir -p "$RELEASE"
tar -xzf __REMOTE__/incoming/release.tar.gz -C "$RELEASE"
rm -f __REMOTE__/incoming/release.tar.gz

if [ ! -x __REMOTE__/venv/bin/python ]; then
  echo "==> 创建 venv"
  if [ -x /opt/miniconda3/envs/bailing/bin/python3.10 ]; then
    /opt/miniconda3/envs/bailing/bin/python3.10 -m venv __REMOTE__/venv
  else
    python3 -m venv __REMOTE__/venv
  fi
fi

echo "==> 安装依赖（首次较慢）"
__REMOTE__/venv/bin/pip install -q -r "$RELEASE/requirements.txt"

ln -sfn "$RELEASE" __REMOTE__/current
if [ "$(id -u)" = "0" ]; then
  systemctl restart __SERVICE__
else
  sudo -n systemctl restart __SERVICE__
fi

echo "==> 健康检查"
ok=0
for i in $(seq 1 30); do
  sleep 2
  if curl -fsS http://127.0.0.1:8000/api/health >/dev/null; then
    ok=1
    break
  fi
done

if [ "$ok" != "1" ]; then
  if [ -n "$PREV" ]; then
    ln -sfn "$PREV" __REMOTE__/current
    if [ "$(id -u)" = "0" ]; then
      systemctl restart __SERVICE__
    else
      sudo -n systemctl restart __SERVICE__
    fi
  fi
  echo "health check failed, rolled back"
  exit 1
fi

ls -1dt __REMOTE__/releases/* | tail -n +6 | xargs -r rm -rf
echo "deployed $RELEASE"
'@

$RemoteScript = $RemoteScript.Replace("__REMOTE__", $RemoteDir)
$RemoteScript = $RemoteScript.Replace("__STAMP__", $Stamp)
$RemoteScript = $RemoteScript.Replace("__SERVICE__", $Service)

Write-Host "==> 切换 release 并重启" -ForegroundColor Cyan
ssh -p $Port -o StrictHostKeyChecking=no $Target $RemoteScript

Write-Host "==> 完成：http://$Server" -ForegroundColor Green
