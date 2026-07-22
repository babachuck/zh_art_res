#!/usr/bin/env python3
"""美术资产扫描器 — 进入 scanner/ 目录运行: python main.py"""

import json
from datetime import datetime
from pathlib import Path

from .index_builder import load_cn_name_index, scan_hero_prefabs_from_fs
from .scanners import (scan_character, scan_effect, scan_atlas, scan_fgui,
                        scan_buildings, scan_scenes, scan_spine, scan_fonts,
                        scan_localization, scan_prefabs, scan_npc_interactions,
                        scan_timeline, scan_experts)
from .utils import scan_directory, _collect_issues
from .npc_action_scanner import scan_npc_actions, scan_npc_animations, scan_creature_animations
from .building_keys import BUILD_KEY_ALIASES
from .snapshot_meta import (
    build_snapshot_header,
    build_snapshot_metadata,
    validate_snapshot,
)

# 加载配置
CONFIG_PATH = Path(__file__).parent.parent / "config.json"
with open(CONFIG_PATH) as f:
    CONFIG = json.load(f)

RES_ROOT = Path(CONFIG["paths"]["res_root"])
CITYSIM_ROOT = Path(CONFIG["paths"]["citysim_root"])
OUTPUT_JSON = Path(__file__).parent.parent / CONFIG["paths"]["data_output"]
RESOURCE_PATH_XLSX = CONFIG["paths"]["resource_path_xlsx"]
SKIP_CHARS = set(CONFIG["display"]["skip_character_dirs"])
ATLAS_WARN = CONFIG["display"]["atlas_size_warn_mb"]
ATLAS_CRIT = CONFIG["display"]["atlas_size_critical_mb"]
CN_OVERRIDE = CONFIG["cn_name_override"]
BUILDING_REGISTRY = CONFIG.get("building_registry", {})
FURNITURE_NAME_REGISTRY = CONFIG.get("furniture_name_registry", {})
BUILDING_CATEGORIES = CONFIG.get("building_categories", {})
EXPERT_REGISTRY = CONFIG.get("expert_registry", {})


def main():
    print("🔍 扫描美术资产...")
    start = datetime.now().astimezone()

    cn_index, prefab_map = load_cn_name_index(RESOURCE_PATH_XLSX, CN_OVERRIDE)
    print(f"  📋 中文名索引: {len(cn_index)} 条")

    # 补充: 直接从 Character/Prefab/hero/ 扫描英雄预制体
    hero_pf_map = scan_hero_prefabs_from_fs(str(RES_ROOT))
    for code, paths in hero_pf_map.items():
        existing = prefab_map.get(code, [])
        for p in paths:
            if p not in existing:
                existing.append(p)
        prefab_map[code] = existing
    if hero_pf_map:
        print(f"  🎯 英雄预制体: {sum(len(v) for v in hero_pf_map.values())} 个文件 → {len(hero_pf_map)} 个英雄")

    snapshot = build_snapshot_header(
        CONFIG,
        RES_ROOT,
        start,
        BUILD_KEY_ALIASES,
    )

    # ── Character ──
    char_root = RES_ROOT / "Character"
    if char_root.exists():
        print("  ├─ Character/")
        snapshot["assets"]["character"] = scan_character(char_root, cn_index, prefab_map, SKIP_CHARS)

    # ── 专家 Prefab ──
    expert_root = char_root / "Prefab" / "npc"
    print("  ├─ Character/Prefab/npc/ 专家")
    snapshot["assets"]["experts"] = scan_experts(
        expert_root,
        EXPERT_REGISTRY,
    )

    # ── NpcComponent (家具交互预制体) ──
    npc_prefab_dir = char_root / "Prefab" / "npcComponent"
    if npc_prefab_dir.exists():
        print("  ├─ Character/Prefab/npcComponent/")
        snapshot["assets"]["npc_interactions"] = scan_npc_interactions(npc_prefab_dir, cn_index, BUILDING_REGISTRY)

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

    # ── Spine ──
    spine_root = RES_ROOT / "Spine"
    if spine_root.exists():
        print("  ├─ Spine/")
        snapshot["assets"]["spine"] = {"instances": scan_spine(spine_root)}

    # ── Scenes ──
    scene_root = RES_ROOT / "Scenes"
    # 先扫描场景结构，建筑资源状态需等 prefabs 扫描后才能确定
    if scene_root.exists():
        print("  ├─ Scenes/")
        snapshot["assets"]["scenes"] = scan_scenes(scene_root)
        # 先用空 prefab_keys 占位
        snapshot["assets"]["builds"] = scan_buildings(scene_root, cn_index, prefab_map, BUILDING_REGISTRY, BUILDING_CATEGORIES, set())

    # ... (其他模块扫描) ...

    # ── Prefab 模块（英雄/怪物/NPC/家具/建筑） ──
    print("  ├─ Prefab 模块/")
    snapshot["assets"]["prefabs"] = scan_prefabs(RES_ROOT, cn_index, FURNITURE_NAME_REGISTRY, BUILDING_REGISTRY)

    # ── 回填建筑资源状态: 从 scan_prefabs 内城建筑提取有预制体的建筑 key ──
    inner_city = snapshot["assets"]["prefabs"].get("内城建筑", {})
    building_pf_keys = set()
    for item in inner_city.get("configured", []):
        building_pf_keys.add(item.get("key_name", ""))
    for item in inner_city.get("unconfigured", []):
        building_pf_keys.add(item.get("key_name", ""))
    building_pf_keys.discard("")
    # 别名映射: scan_prefabs 提取的旧 key → 注册表新 key
    PF_KEY_ALIASES = BUILD_KEY_ALIASES
    for src, dst in PF_KEY_ALIASES.items():
        if src in building_pf_keys:
            building_pf_keys.add(dst)

    # ── 家具 build_key 别名修正: 磁盘旧 key → 注册表新 key ──
    for section in ("configured", "unconfigured"):
        for item in snapshot["assets"]["prefabs"].get("家具", {}).get(section, []):
            new_key = PF_KEY_ALIASES.get(item.get("build_key", ""))
            if new_key:
                item["build_key"] = new_key

    # 只有 Scenes/Prefab/build/ 下有匹配的建筑才算有资源
    snapshot["assets"]["builds"] = scan_buildings(scene_root, cn_index, prefab_map, BUILDING_REGISTRY, BUILDING_CATEGORIES, building_pf_keys, PF_KEY_ALIASES)

    # ── Timeline ──
    timeline_root = RES_ROOT / "Timeline"
    if timeline_root.exists():
        print("  ├─ Timeline/")
        snapshot["assets"]["timeline"] = scan_timeline(RES_ROOT, cn_index)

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
            completeness.append({"name": b.get("name", b.get("key_name", "")), "cn_name": b.get("cn_name", ""),
                                 "category": "建筑", "completeness": b["completeness"],
                                 "status": "⚠️" if b["completeness"] < 70 else "✅"})
    snapshot["completeness_summary"] = sorted(completeness, key=lambda x: x["completeness"])
    snapshot["cn_name_index"] = cn_index
    snapshot["prefab_paths"] = prefab_map
    snapshot["building_registry"] = BUILDING_REGISTRY
    snapshot["furniture_name_registry"] = FURNITURE_NAME_REGISTRY
    snapshot["hero_registry"] = CONFIG.get("hero_registry", {})
    snapshot["expert_registry"] = EXPERT_REGISTRY
    snapshot["building_categories"] = BUILDING_CATEGORIES

    # ── NPC 动作关联链 ──
    snapshot["npc_actions"] = scan_npc_actions(CITYSIM_ROOT, BUILDING_REGISTRY)

    # ── NPC 动画资源 ──
    snapshot["npc_animations"] = scan_npc_animations(RES_ROOT / "Character" / "Npc")
    # ── Monster / Boss 动画资源 ──
    snapshot["monster_animations"] = scan_creature_animations(RES_ROOT / "Character" / "Monster", "monster")
    snapshot["boss_animations"] = scan_creature_animations(RES_ROOT / "Character" / "Boss", "boss")

    # ── 输出 ──
    duration = (datetime.now().astimezone() - start).total_seconds()
    snapshot["scan_duration_seconds"] = round(duration, 2)
    snapshot["metadata"] = build_snapshot_metadata(
        CONFIG,
        {
            "res_root": RES_ROOT,
            "citysim_root": CITYSIM_ROOT,
            "resource_path_xlsx": Path(RESOURCE_PATH_XLSX),
        },
        start,
    )
    validate_snapshot(snapshot)

    OUTPUT_JSON.parent.mkdir(parents=True, exist_ok=True)
    with open(OUTPUT_JSON, "w", encoding="utf-8") as f:
        json.dump(snapshot, f, ensure_ascii=False, indent=2)

    from .trend_recorder import record_snapshot
    trend_path = Path(__file__).parent.parent / CONFIG["paths"]["trend_history"]
    record_snapshot(snapshot, str(trend_path))
    print(f"  📈 趋势记录已更新 → {trend_path}")

    # 摘要
    char_count = sum(c["count"] for c in snapshot["assets"].get("character", {}).values())
    atlas = snapshot["assets"].get("atlas", {})
    build_count = snapshot["assets"].get("builds", {}).get("count", 0)
    effect_total = sum(m["total"] for m in snapshot["assets"].get("effect", {}).values())

    print(f"  └─ ✅ 完成! 耗时 {duration:.1f}s")

    tl_count = snapshot["assets"].get("timeline", {}).get("count", 0)
    pf_com = snapshot["assets"].get("prefabs", {}).get("通用组件", {}).get("total", 0)
    pf_parts = []
    if tl_count: pf_parts.append(f"Timeline: {tl_count}")
    if pf_com: pf_parts.append(f"通用组件: {pf_com}")
    if pf_parts: print(f"  📦 {' | '.join(pf_parts)}")
    print(f"\n📊 角色: {char_count} | 建筑: {build_count} | 图集: {atlas.get('count',0)} ({atlas.get('total_size_mb',0)} MB) | 问题: {len(all_issues)}")


if __name__ == "__main__":
    main()
