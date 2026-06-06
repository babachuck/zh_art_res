#!/usr/bin/env python3
"""美术资产扫描器 — 进入 scanner/ 目录运行: python main.py"""

import json
from datetime import datetime
from pathlib import Path

from .index_builder import load_cn_name_index
from .scanners import (scan_character, scan_effect, scan_atlas, scan_fgui,
                        scan_buildings, scan_scenes, scan_spine, scan_fonts,
                        scan_localization)
from .utils import scan_directory, _collect_issues

# 加载配置
CONFIG_PATH = Path(__file__).parent.parent / "config.json"
with open(CONFIG_PATH) as f:
    CONFIG = json.load(f)

RES_ROOT = Path(CONFIG["paths"]["res_root"])
OUTPUT_JSON = Path(__file__).parent.parent / CONFIG["paths"]["data_output"]
RESOURCE_PATH_XLSX = CONFIG["paths"]["resource_path_xlsx"]
SKIP_CHARS = set(CONFIG["display"]["skip_character_dirs"])
ATLAS_WARN = CONFIG["display"]["atlas_size_warn_mb"]
ATLAS_CRIT = CONFIG["display"]["atlas_size_critical_mb"]
CN_OVERRIDE = CONFIG["cn_name_override"]


def main():
    print("🔍 扫描美术资产...")
    start = datetime.now()

    cn_index, prefab_map = load_cn_name_index(RESOURCE_PATH_XLSX, CN_OVERRIDE)
    print(f"  📋 中文名索引: {len(cn_index)} 条")

    snapshot = {
        "scan_time": datetime.now().isoformat(),
        "scan_time_human": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "version": CONFIG["version"],
        "root": str(RES_ROOT),
        "assets": {},
    }

    # ── Character ──
    char_root = RES_ROOT / "Character"
    if char_root.exists():
        print("  ├─ Character/")
        snapshot["assets"]["character"] = scan_character(char_root, cn_index, prefab_map, SKIP_CHARS)

    # ── Effect ──
    effect_root = RES_ROOT / "Effect"
    if effect_root.exists():
        print("  ├─ Effect/")
        snapshot["assets"]["effect"] = scan_effect(effect_root)

    # ── AtlasNew ──
    atlas_root = RES_ROOT / "AtlasNew"
    if atlas_root.exists():
        print("  ├─ AtlasNew/")
        snapshot["assets"]["atlas"] = scan_atlas(atlas_root, ATLAS_WARN, ATLAS_CRIT)

    # ── FGUI ──
    fgui_root = RES_ROOT / "FGUI"
    if fgui_root.exists():
        print("  ├─ FGUI/")
        snapshot["assets"]["fgui"] = scan_fgui(fgui_root)

    # ── Scenes ──
    scene_root = RES_ROOT / "Scenes"
    if scene_root.exists():
        print("  ├─ Scenes/")
        snapshot["assets"]["scenes"] = scan_scenes(scene_root)
        snapshot["assets"]["builds"] = scan_buildings(scene_root, cn_index, prefab_map)

    # ── Spine ──
    spine_root = RES_ROOT / "Spine"
    if spine_root.exists():
        print("  ├─ Spine/")
        snapshot["assets"]["spine"] = {"instances": scan_spine(spine_root)}

    # ── Fonts ──
    fonts_root = RES_ROOT / "Fonts"
    if fonts_root.exists():
        print("  ├─ Fonts/")
        snapshot["assets"]["fonts"] = scan_fonts(fonts_root)

    # ── Localization ──
    loc_root = RES_ROOT / "Localization"
    if loc_root.exists():
        print("  ├─ Localization/")
        snapshot["assets"]["localization"] = scan_localization(loc_root)

    # ── 其他 ──
    for name in ["Config", "Guide", "DeviceSetting", "PipelineAssets", "Debug"]:
        d = RES_ROOT / name
        if d.exists():
            snapshot["assets"][name.lower()] = scan_directory(d)

    # ── 全局问题汇总 ──
    all_issues = []
    for section_name, section_data in snapshot["assets"].items():
        for iss in _collect_issues(section_data):
            iss["section"] = section_name
        all_issues.extend(_collect_issues(section_data))
    snapshot["naming_issues"] = all_issues

    # ── 完整度汇总 ──
    completeness = []
    for cat_data in snapshot["assets"].get("character", {}).values():
        for inst in cat_data.get("instances", []):
            completeness.append({"name": inst["name"], "cn_name": inst.get("cn_name", ""),
                                 "category": inst["category"], "completeness": inst["completeness"],
                                 "status": inst["status"]})
    for b in snapshot["assets"].get("builds", {}).get("builds", []):
        if b["completeness"] < 100:
            completeness.append({"name": b["name"], "cn_name": b.get("cn_name", ""),
                                 "category": "建筑", "completeness": b["completeness"],
                                 "status": "⚠️" if b["completeness"] < 70 else "✅"})
    snapshot["completeness_summary"] = sorted(completeness, key=lambda x: x["completeness"])
    snapshot["cn_name_index"] = cn_index
    snapshot["prefab_paths"] = prefab_map

    # ── 输出 ──
    duration = (datetime.now() - start).total_seconds()
    snapshot["scan_duration_seconds"] = round(duration, 2)

    OUTPUT_JSON.parent.mkdir(parents=True, exist_ok=True)
    with open(OUTPUT_JSON, "w", encoding="utf-8") as f:
        json.dump(snapshot, f, ensure_ascii=False, indent=2)

    # 摘要
    char_count = sum(c["count"] for c in snapshot["assets"].get("character", {}).values())
    atlas = snapshot["assets"].get("atlas", {})
    build_count = snapshot["assets"].get("builds", {}).get("count", 0)
    effect_total = sum(m["total"] for m in snapshot["assets"].get("effect", {}).values())

    print(f"  └─ ✅ 完成! 耗时 {duration:.1f}s")
    print(f"\n📊 角色: {char_count} | 建筑: {build_count} | 图集: {atlas.get('count',0)} ({atlas.get('total_size_mb',0)} MB) | 问题: {len(all_issues)}")


if __name__ == "__main__":
    main()
