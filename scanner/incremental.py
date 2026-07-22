#!/usr/bin/env python3
"""增量扫描 — 对比新旧 snapshot，输出变更摘要"""

import json
import sys
from pathlib import Path
from datetime import datetime

# 项目根目录
PROJECT_ROOT = Path(__file__).parent.parent
CONFIG_PATH = PROJECT_ROOT / "config.json"
SNAPSHOT_PATH = PROJECT_ROOT / "data" / "assets_snapshot.json"


def load_json(path: Path) -> dict | None:
    if not path.exists():
        return None
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def count_assets(snapshot: dict) -> dict:
    """统计各模块资产数量"""
    if not snapshot:
        return {}
    assets = snapshot.get("assets", {})
    counts = {}
    # 角色
    chars = assets.get("character", {})
    char_total = sum(c.get("count", len(c.get("instances", []))) for c in chars.values())
    counts["角色"] = char_total
    # 建筑
    builds = assets.get("builds", {})
    counts["建筑"] = builds.get("count", 0)
    # 专家（只统计已找到的期望槽位）
    experts = assets.get("experts", {})
    counts["专家"] = experts.get("found_total", 0)
    # 图集
    atlas = assets.get("atlas", {})
    counts["图集"] = atlas.get("count", 0)
    # Spine
    spine = assets.get("spine", {})
    counts["Spine"] = len(spine.get("instances", []))
    # Prefab 模块
    prefabs = assets.get("prefabs", {})
    prefab_total = sum(m.get("total", 0) for m in prefabs.values())
    counts["Prefab"] = prefab_total
    # FGUI
    fgui = assets.get("fgui", {})
    counts["FGUI"] = fgui.get("count", len(fgui.get("modules", [])))
    # 特效
    effect = assets.get("effect", {})
    counts["特效"] = len(effect)
    # 问题
    counts["问题"] = len(snapshot.get("naming_issues", []))
    return counts


def diff_counts(old_counts: dict, new_counts: dict) -> list[str]:
    """对比新旧数量，生成变更摘要"""
    changes = []
    all_keys = sorted(set(list(old_counts.keys()) + list(new_counts.keys())))
    for k in all_keys:
        old_v = old_counts.get(k, 0)
        new_v = new_counts.get(k, 0)
        diff = new_v - old_v
        if diff > 0:
            changes.append(f"🆕 {k}: {old_v} → {new_v} (+{diff})")
        elif diff < 0:
            changes.append(f"➖ {k}: {old_v} → {new_v} ({diff})")
    return changes


def diff_prefabs(old_pf: dict, new_pf: dict) -> list[str]:
    """对比 Prefab 模块变更"""
    changes = []
    all_modules = set(list(old_pf.keys()) + list(new_pf.keys()))
    for mod in sorted(all_modules):
        old_mod = old_pf.get(mod, {})
        new_mod = new_pf.get(mod, {})
        old_total = old_mod.get("total", 0)
        new_total = new_mod.get("total", 0)
        old_configured = len(old_mod.get("configured", []))
        new_configured = len(new_mod.get("configured", []))
        old_unconfigured = len(old_mod.get("unconfigured", []))
        new_unconfigured = len(new_mod.get("unconfigured", []))

        if old_total != new_total:
            changes.append(f"  {mod}: {old_total} → {new_total} (✅{old_configured}→{new_configured} ⚠️{old_unconfigured}→{new_unconfigured})")

        # 检查新增/移除的具体条目
        old_names = set(e.get("name") or e.get("key_name", "") for e in old_mod.get("configured", []) + old_mod.get("unconfigured", []))
        new_names = set(e.get("name") or e.get("key_name", "") for e in new_mod.get("configured", []) + new_mod.get("unconfigured", []))
        added = new_names - old_names
        removed = old_names - new_names
        for n in sorted(added):
            changes.append(f"  🆕 {mod}/{n}")
        for n in sorted(removed):
            changes.append(f"  ➖ {mod}/{n}")

    return changes


def diff_characters(old_chars: dict, new_chars: dict) -> list[str]:
    """对比角色资产变更"""
    changes = []
    all_cats = set(list(old_chars.keys()) + list(new_chars.keys()))
    for cat in sorted(all_cats):
        old_insts = {i["name"] for i in old_chars.get(cat, {}).get("instances", [])}
        new_insts = {i["name"] for i in new_chars.get(cat, {}).get("instances", [])}
        added = new_insts - old_insts
        removed = old_insts - new_insts
        for n in sorted(added):
            changes.append(f"  🆕 {cat}/{n}")
        for n in sorted(removed):
            changes.append(f"  ➖ {cat}/{n}")
    return changes


def run_incremental_scan() -> dict:
    """执行增量扫描，返回变更摘要"""
    # 读取旧快照
    old_snapshot = load_json(SNAPSHOT_PATH)
    old_counts = count_assets(old_snapshot)
    old_time = old_snapshot.get("scan_time_human", "无") if old_snapshot else "无"

    # 执行新扫描
    print(f"📋 旧快照: {old_time}")
    print("🔍 执行新扫描...")

    # 复用 main.py 的扫描逻辑
    sys.path.insert(0, str(PROJECT_ROOT))
    from scanner.main import main as run_scan
    run_scan()

    # 读取新快照
    new_snapshot = load_json(SNAPSHOT_PATH)
    new_counts = count_assets(new_snapshot)
    new_time = new_snapshot.get("scan_time_human", "--")

    # 同步到 web
    import shutil
    web_data_dir = PROJECT_ROOT / "web" / "data"
    web_data_dir.mkdir(parents=True, exist_ok=True)
    shutil.copy2(SNAPSHOT_PATH, web_data_dir / "assets_snapshot.json")

    # 生成 data.js
    js = "window.__ASSET_DATA__ = " + json.dumps(new_snapshot, ensure_ascii=False) + ";"
    data_js_path = PROJECT_ROOT / "web" / "js" / "data.js"
    with open(data_js_path, "w", encoding="utf-8") as f:
        f.write(js)

    # 对比
    result = {
        "old_time": old_time,
        "new_time": new_time,
        "count_changes": diff_counts(old_counts, new_counts),
        "prefab_changes": diff_prefabs(
            (old_snapshot or {}).get("assets", {}).get("prefabs", {}),
            new_snapshot.get("assets", {}).get("prefabs", {})
        ),
        "character_changes": diff_characters(
            (old_snapshot or {}).get("assets", {}).get("character", {}),
            new_snapshot.get("assets", {}).get("character", {})
        ),
    }

    # 输出摘要
    print(f"\n{'='*50}")
    print(f"📊 增量扫描报告")
    print(f"  旧: {old_time}  →  新: {new_time}")
    print(f"{'='*50}")

    if result["count_changes"]:
        print("\n📈 数量变更:")
        for c in result["count_changes"]:
            print(f"  {c}")
    else:
        print("\n✅ 无数量变更")

    if result["character_changes"]:
        print("\n👤 角色变更:")
        for c in result["character_changes"]:
            print(c)

    if result["prefab_changes"]:
        print("\n📦 Prefab 变更:")
        for c in result["prefab_changes"]:
            print(c)

    has_changes = bool(result["count_changes"] or result["prefab_changes"] or result["character_changes"])
    if has_changes:
        print(f"\n⚠️ 检测到变更! 数据已更新。")
    else:
        print(f"\n✅ 无资产变更，数据已是最新。")

    # 写入变更日志
    log_dir = PROJECT_ROOT / "logs"
    log_dir.mkdir(parents=True, exist_ok=True)
    log_path = log_dir / f"scan_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
    with open(log_path, "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=2)

    result["has_changes"] = has_changes
    result["log_path"] = str(log_path)
    return result


if __name__ == "__main__":
    result = run_incremental_scan()
    sys.exit(0 if not result["has_changes"] else 1)
