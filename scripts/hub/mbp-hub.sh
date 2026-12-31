#!/usr/bin/env bash
# Stark Pilot · Phase 3A macOS (MBP) 本地 Team Hub launchd 管理脚本
# 安全约束：仅绑定 127.0.0.1，严禁默认开启 --open，强制成员口令模式。
set -euo pipefail

PROJECT_DIR="$(cd -- "$(dirname -- "$0")/../.." && pwd -P)"
ENV_FILE="${STARK_HUB_ENV:-$HOME/.stark-pilot-hub.env}"
if [ -f "$ENV_FILE" ]; then
  # shellcheck disable=SC1090
  source "$ENV_FILE"
fi

LABEL="${STARK_HUB_LABEL:-local.stark-pilot.hub}"
PLIST_PATH="$HOME/Library/LaunchAgents/${LABEL}.plist"
HUB_DATA_DIR="${HUB_DATA_DIR:-$HOME/StarkPilotHubData}"
HUB_HOST="${HUB_HOST:-127.0.0.1}"
HUB_PORT="${HUB_PORT:-8765}"
LOG_DIR="${HUB_LOG_DIR:-$HOME/Library/Logs/stark-pilot-hub}"
PYTHON_BIN="${STARK_HUB_PYTHON:-}"

find_python() {
  if [ -n "$PYTHON_BIN" ] && "$PYTHON_BIN" -c 'import sys; assert sys.version_info >= (3, 11, 4)' >/dev/null 2>&1; then
    printf '%s\n' "$PYTHON_BIN"
    return 0
  fi
  for cand in /opt/homebrew/bin/python3 /opt/homebrew/opt/python@3.14/bin/python3.14 \
              /opt/homebrew/opt/python@3.13/bin/python3.13 /opt/homebrew/opt/python@3.12/bin/python3.12 \
              /usr/local/bin/python3 python3; do
    if command -v "$cand" >/dev/null 2>&1; then
      resolved="$(command -v "$cand")"
      if "$resolved" -c 'import sys; assert sys.version_info >= (3, 11, 4)' >/dev/null 2>&1; then
        printf '%s\n' "$resolved"
        return 0
      fi
    fi
  done
  echo "找不到 Python 3.11.4+，可通过 STARK_HUB_PYTHON=/path/to/python3 指定。" >&2
  return 1
}

write_plist() {
  local py="$1"
  mkdir -p "$(dirname "$PLIST_PATH")" "$HUB_DATA_DIR" "$LOG_DIR"
  cat > "$PLIST_PATH" <<EOF
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
  <key>Label</key>
  <string>${LABEL}</string>
  <key>WorkingDirectory</key>
  <string>${PROJECT_DIR}</string>
  <key>ProgramArguments</key>
  <array>
    <string>${py}</string>
    <string>-B</string>
    <string>-m</string>
    <string>skill_pilot</string>
    <string>hub</string>
    <string>serve</string>
    <string>--data</string>
    <string>${HUB_DATA_DIR}</string>
    <string>--host</string>
    <string>${HUB_HOST}</string>
    <string>--port</string>
    <string>${HUB_PORT}</string>
  </array>
  <key>EnvironmentVariables</key>
  <dict>
    <key>PYTHONDONTWRITEBYTECODE</key>
    <string>1</string>
  </dict>
  <key>RunAtLoad</key>
  <true/>
  <key>KeepAlive</key>
  <true/>
  <key>ThrottleInterval</key>
  <integer>5</integer>
  <key>StandardOutPath</key>
  <string>${LOG_DIR}/stdout.log</string>
  <key>StandardErrorPath</key>
  <string>${LOG_DIR}/stderr.log</string>
</dict>
</plist>
EOF
}

cmd="${1:-help}"
shift || true

case "$cmd" in
  install)
    py="$(find_python)"
    write_plist "$py"
    launchctl bootout "gui/$(id -u)" "$PLIST_PATH" >/dev/null 2>&1 || true
    launchctl bootstrap "gui/$(id -u)" "$PLIST_PATH"
    echo "已安装并启动 Stark Pilot Team Hub（${LABEL}）"
    echo "监听地址：http://${HUB_HOST}:${HUB_PORT}（仅成员口令模式）"
    echo "数据目录：${HUB_DATA_DIR}"
    echo "日志目录：${LOG_DIR}"
    ;;
  start)
    launchctl bootstrap "gui/$(id -u)" "$PLIST_PATH" 2>/dev/null || launchctl kickstart -k "gui/$(id -u)/${LABEL}"
    echo "已启动 ${LABEL}"
    ;;
  stop)
    launchctl bootout "gui/$(id -u)" "$PLIST_PATH" >/dev/null 2>&1 || true
    echo "已停止 ${LABEL}"
    ;;
  status)
    launchctl print "gui/$(id -u)/${LABEL}" 2>/dev/null | head -n 30 || echo "服务未运行（${LABEL}）"
    ;;
  logs)
    echo "=== ${LOG_DIR}/stdout.log ==="
    tail -n 30 "${LOG_DIR}/stdout.log" 2>/dev/null || true
    echo "=== ${LOG_DIR}/stderr.log ==="
    tail -n 30 "${LOG_DIR}/stderr.log" 2>/dev/null || true
    ;;
  add-member)
    name="${1:-}"
    if [ -z "$name" ]; then
      echo "用法：$0 add-member \"成员显示名\"" >&2
      exit 2
    fi
    py="$(find_python)"
    mkdir -p "$HUB_DATA_DIR"
    cd "$PROJECT_DIR"
    "$py" -B -m skill_pilot hub add-member "$name" --data "$HUB_DATA_DIR"
    ;;
  members)
    py="$(find_python)"
    cd "$PROJECT_DIR"
    "$py" -B -m skill_pilot hub members --data "$HUB_DATA_DIR"
    ;;
  uninstall)
    launchctl bootout "gui/$(id -u)" "$PLIST_PATH" >/dev/null 2>&1 || true
    rm -f "$PLIST_PATH"
    echo "已卸载 ${LABEL}（数据目录 ${HUB_DATA_DIR} 已保留）"
    ;;
  *)
    cat <<USAGE
Stark Pilot Team Hub · MBP 本地管理脚本

用法：
  $0 install                  安装并启动 launchd 常驻服务（127.0.0.1:${HUB_PORT}）
  $0 start | stop | status    启停或查看服务状态
  $0 logs                     查看最近日志
  $0 add-member "成员名"       添加成员并生成一次性口令
  $0 members                  查看当前成员列表
  $0 uninstall                移除 launchd 服务（保留数据目录）

可选本机配置文件（不要提交到 Git）：${ENV_FILE}
USAGE
    ;;
esac
