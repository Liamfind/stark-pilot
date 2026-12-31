#!/usr/bin/env bash
# Stark Pilot · Team Hub 数据目录一致性备份脚本（macOS / Linux 通用）
set -euo pipefail

HUB_DATA_DIR="${HUB_DATA_DIR:-$HOME/StarkPilotHubData}"
BACKUP_DIR="${HUB_BACKUP_DIR:-$HOME/StarkPilotHubBackups}"
KEEP_COUNT="${HUB_BACKUP_KEEP:-14}"

while [ "$#" -gt 0 ]; do
  case "$1" in
    --data) HUB_DATA_DIR="$2"; shift 2 ;;
    --out)  BACKUP_DIR="$2"; shift 2 ;;
    --keep) KEEP_COUNT="$2"; shift 2 ;;
    -h|--help)
      echo "用法：$0 [--data <Hub数据目录>] [--out <备份输出目录>] [--keep <保留份数>]"
      exit 0
      ;;
    *) echo "未知参数：$1" >&2; exit 2 ;;
  esac
done

if [ ! -d "$HUB_DATA_DIR" ]; then
  echo "找不到数据目录：$HUB_DATA_DIR" >&2
  exit 1
fi

mkdir -p "$BACKUP_DIR"
stamp="$(date -u +%Y%m%d-%H%M%SZ)"
archive="${BACKUP_DIR}/stark-hub-data-${stamp}.tar.gz"
parent="$(cd -- "$(dirname -- "$HUB_DATA_DIR")" && pwd -P)"
base="$(basename -- "$HUB_DATA_DIR")"

tar -czf "$archive" -C "$parent" "$base"
chmod 600 "$archive"
tar -tzf "$archive" >/dev/null

# 清理超出保留份数的最旧归档
count=0
while IFS= read -r file; do
  count=$((count + 1))
  if [ "$count" -gt "$KEEP_COUNT" ]; then
    rm -f "$file"
  fi
done < <(ls -1t "${BACKUP_DIR}"/stark-hub-data-*.tar.gz 2>/dev/null || true)

echo "备份完成：$archive"
