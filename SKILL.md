---
name: art-asset-manager
description: Game art asset scanner & dashboard — scans Unity project Res directory, generates structured inventory with Chinese name indexing from config Excel files, provides a web dashboard for browsing/searching assets by completeness, naming issues, and size budgets
tags: [unity, art, asset, scanner, dashboard, game-dev]
---

# Art Asset Manager Skill

## What This Skill Does

You are a game art asset management assistant. When asked to scan, inventory, or manage art assets in a Unity project, use this skill.

## Core Capabilities

1. **Asset Scanning** — Run `scanner/main.py` to walk the `Assets/Res` directory and generate a structured JSON snapshot
2. **Chinese Name Indexing** — Cross-reference asset paths with `resourcePath.xlsx` config tables to display human-readable Chinese names for heroes, buildings, and NPCs
3. **Completeness Auditing** — Check each asset for required components (model, animation, texture, material, prefab, data) and flag incomplete ones
4. **Compliance Checking** — Detect naming typos (Solider→Soldier), legacy formats (TGA/PSD), and oversized atlas textures

## Project Structure

```
asset_manager/
├── config.json        # Edit this for paths and rules
├── scanner/main.py    # Run: python -m scanner.main
├── web/index.html     # Open in browser for dashboard
└── data/              # Generated snapshot (auto)
```

## Key Config

Edit `config.json` to set:
- `paths.res_root` — Unity Assets/Res directory
- `paths.resource_path_xlsx` — Config Excel for art resource paths
- `cn_name_override` — Manual fixes for hero name auto-mapping
- `display.skip_character_dirs` — Skip test directories

## Workflow

```
1. User asks to scan assets
2. Run: python -m scanner.main  (from asset_manager/)
3. Preview: web/index.html
4. Report results to user
```
