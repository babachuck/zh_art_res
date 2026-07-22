#!/bin/bash
# ZH Art Asset Manager — 定时增量扫描
# 用法:
#   ./scripts/schedule_scan.sh install   # 安装 crontab 定时任务
#   ./scripts/schedule_scan.sh remove    # 移除定时任务
#   ./scripts/schedule_scan.sh status    # 查看当前定时任务
#   ./scripts/schedule_scan.sh run       # 手动执行一次增量扫描

set -euo pipefail

PROJECT_DIR="$(cd "$(dirname "$0")/.." && pwd)"
PYTHON="/Users/pwrd/.workbuddy/binaries/python/envs/default/bin/python3"
CRON_MARKER="# ZH_ART_RES_SCAN"
CRON_SCHEDULE="*/30 * * * *"   # 每30分钟执行一次
LOG_DIR="${PROJECT_DIR}/logs"

mkdir -p "${LOG_DIR}"

case "${1:-status}" in

  install)
    # 检查是否已安装
    if crontab -l 2>/dev/null | grep -q "${CRON_MARKER}"; then
      echo "⚠️  定时任务已存在，先移除旧任务..."
      "$0" remove
    fi

    # 构建新 crontab 条目
    CRON_CMD="cd ${PROJECT_DIR} && ${PYTHON} -m scanner.incremental >> ${LOG_DIR}/cron.log 2>&1 ${CRON_MARKER}"

    # 追加到 crontab
    (crontab -l 2>/dev/null || true; echo "${CRON_SCHEDULE} ${CRON_CMD}") | crontab -

    echo "✅ 定时扫描已安装!"
    echo "   频率: 每30分钟"
    echo "   日志: ${LOG_DIR}/cron.log"
    echo "   管理: $0 status | remove"
    echo ""
    echo "💡 修改频率: 编辑此脚本中的 CRON_SCHEDULE 变量"
    echo "   常用 cron 表达式:"
    echo "   */10 * * * *   每10分钟"
    echo "   */30 * * * *   每30分钟 (当前)"
    echo "   0 * * * *      每小时"
    echo "   0 9,18 * * *   每天9点和18点"
    ;;

  remove)
    # 移除包含标记的 crontab 行
    (crontab -l 2>/dev/null || true | grep -v "${CRON_MARKER}") | crontab -
    echo "✅ 定时扫描已移除"
    ;;

  status)
    if crontab -l 2>/dev/null | grep -q "${CRON_MARKER}"; then
      echo "✅ 定时扫描已启用:"
      crontab -l | grep "${CRON_MARKER}" | sed 's/^/   /'
    else
      echo "❌ 定时扫描未启用"
      echo "   运行 $0 install 来安装"
    fi
    # 显示最近扫描日志
    if [ -f "${LOG_DIR}/cron.log" ]; then
      LINES=$(wc -l < "${LOG_DIR}/cron.log" | tr -d ' ')
      echo ""
      echo "📄 最近日志 (${LOG_DIR}/cron.log, ${LINES}行):"
      tail -10 "${LOG_DIR}/cron.log" | sed 's/^/   /'
    fi
    ;;

  run)
    echo "🔍 执行增量扫描..."
    cd "${PROJECT_DIR}"
    "${PYTHON}" -m scanner.incremental
    ;;

  *)
    echo "用法: $0 {install|remove|status|run}"
    echo ""
    echo "  install  安装 crontab 定时任务 (每30分钟)"
    echo "  remove   移除定时任务"
    echo "  status   查看任务状态和最近日志"
    echo "  run      手动执行一次增量扫描"
    exit 1
    ;;

esac
