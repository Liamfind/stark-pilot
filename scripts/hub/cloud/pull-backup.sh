#!/usr/bin/env bash
# Stark Pilot · 云端 Team Hub 数据增量拉回本机冷备脚本
set -euo pipefail

REMOTE_HOST="${1:-}"
REMOTE_DATA="${2:-/srv/stark-pilot-hub-data}"
MIRROR_DIR="${HUB_MIRROR_DIR:-$HOME/StarkPilotHubMirror}"
SCRIPT_DIR="$(cd -- "$(dirname -- "$0")" && pwd -P)"

if [ -z "$REMOTE_HOST" ]; then
  echo "用法：$0 <ssh目标，例如 ubuntu@hub.example.com> [远端数据目录，默认 /srv/stark-pilot-hub-data]" >&2
  exit 2
fi

mkdir -p "$MIRROR_DIR"
rsync -avz --delete --exclude '.lock' "${REMOTE_HOST}:${REMOTE_DATA}/" "${MIRROR_DIR}/"
"${SCRIPT_DIR}/../backup-hub.sh" --data "$MIRROR_DIR"
echo "云端冷备同步与归档完成：${MIRROR_DIR}"
