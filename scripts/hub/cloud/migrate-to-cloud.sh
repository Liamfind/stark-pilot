#!/usr/bin/env bash
# Stark Pilot · Phase 3A (MBP) -> Phase 3B (云端 Linux) 无损迁移脚本
# 迁移前会先停止本地 MBP launchd 服务以保证文件一致性，远端请同步先停止 systemd 服务。
set -euo pipefail

REMOTE_HOST="${1:-}"
REMOTE_DATA="${2:-/srv/stark-pilot-hub-data}"
LOCAL_DATA="${HUB_DATA_DIR:-$HOME/StarkPilotHubData}"
SCRIPT_DIR="$(cd -- "$(dirname -- "$0")" && pwd -P)"

if [ -z "$REMOTE_HOST" ]; then
  cat <<USAGE
用法：
  $0 <ssh目标，例如 ubuntu@hub.example.com> [远端数据目录，默认 /srv/stark-pilot-hub-data]

步骤说明：
  1. 请先在云端停止服务：ssh <ssh目标> 'sudo systemctl stop stark-pilot-hub'
  2. 运行本脚本：自动备份本地数据并 rsync 同步到云端（保留权限与完整成员口令摘要）
  3. 云端重新启动服务：ssh <ssh目标> 'sudo systemctl start stark-pilot-hub'
USAGE
  exit 2
fi

if [ ! -d "$LOCAL_DATA" ]; then
  echo "本地数据目录不存在：$LOCAL_DATA" >&2
  exit 1
fi

echo "1/3 停止本机 MBP Hub 服务以保证数据一致…"
"${SCRIPT_DIR}/../mbp-hub.sh" stop || true

echo "2/3 执行迁云前本地快照备份…"
"${SCRIPT_DIR}/../backup-hub.sh" --data "$LOCAL_DATA"

echo "3/3 同步数据到 ${REMOTE_HOST}:${REMOTE_DATA} …"
rsync -avz --delete --exclude '.lock' "${LOCAL_DATA}/" "${REMOTE_HOST}:${REMOTE_DATA}/"

echo "迁云同步完成。请在云端启动 stark-pilot-hub 并用成员口令验证 GET /api/me。"
