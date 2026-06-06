# ZH Art Asset Manager

> 🎨 游戏美术资产扫描与管理看板 — Unity URP 项目

实时扫描 `Assets/Res` 目录，生成结构化资产清单，通过 Web 看板浏览、搜索、合规检查。

---

## 快速开始

```bash
# 1. 扫描资产
./scripts/scan.sh

# 2. 打开看板
open web/index.html
```

## 项目结构

```
├── config.json              # 项目配置（路径、规则、中文名修正）
├── scanner/                 # Python 扫描引擎
│   ├── main.py              # 入口
│   ├── index_builder.py     # 中文名索引（从 Excel 配置表读取）
│   ├── scanners.py          # 各资产类型扫描器
│   └── utils.py             # 工具函数
├── web/                     # Web 看板
│   ├── index.html           # 入口页
│   ├── css/main.css         # 全局样式
│   ├── js/
│   │   ├── app.js           # 路由与导航
│   │   ├── data.js          # 数据加载
│   │   ├── utils.js         # 工具函数
│   │   └── views/           # 各视图模块
│   │       ├── characters.js # 角色资产
│   │       ├── buildings.js  # 城市建筑
│   │       ├── scenes.js     # 场景关卡
│   │       ├── atlases.js    # UI 图集
│   │       ├── fgui.js       # FGUI 模块
│   │       ├── effects.js    # 特效模块
│   │       ├── completeness.js # 完整度排行
│   │       ├── issues.js     # 合规问题
│   │       └── other.js      # 其他资产
│   └── assets/
├── data/                    # 生成的数据
│   └── assets_snapshot.json # 扫描结果
└── scripts/
    └── scan.sh              # 一键扫描
```

## 扩展

新增资产类型只需：
1. 在 `scanner/scanners.py` 添加扫描函数
2. 在 `web/js/views/` 添加视图模块
3. 在 `web/js/app.js` 注册路由

## 配置数据源

中文名映射来自项目配置表：
- `resourcePath.xlsx` (artResourcePath sheet)
- `hero.xlsx` (英雄配置)

在 `config.json` 中配置路径。
