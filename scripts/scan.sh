#!/bin/bash
# ZH Art Asset Manager — 一键扫描
cd "$(dirname "$0")/.."
python3 -m scanner.main
cp data/assets_snapshot.json web/data/assets_snapshot.json 2>/dev/null
echo ""
echo "📊 打开看板: open web/index.html  或部署到 CloudStudio"
