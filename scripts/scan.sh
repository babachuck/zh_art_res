#!/bin/bash
# ZH Art Asset Manager — 一键扫描（全量）
cd "$(dirname "$0")/.."
PYTHON="/Users/pwrd/.workbuddy/binaries/python/envs/default/bin/python3"
$PYTHON -m scanner.main
cp data/assets_snapshot.json web/data/assets_snapshot.json 2>/dev/null
cp data/trend_history.json web/data/trend_history.json 2>/dev/null || true
# 生成内联 JS 数据文件（兼容 file:// 协议）
$PYTHON -c "
import json
with open('web/data/assets_snapshot.json') as f:
    data = json.load(f)
js = 'window.__ASSET_DATA__ = ' + json.dumps(data, ensure_ascii=False) + ';'
with open('web/js/data.js', 'w') as f:
    f.write(js)
print('  📦 data.js 已生成')
"
echo ""
echo "📊 打开看板: open web/index.html  或部署到 CloudStudio"
echo ""
echo "💡 增量扫描: ./scripts/schedule_scan.sh run"
echo "💡 安装定时: ./scripts/schedule_scan.sh install"
