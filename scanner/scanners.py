"""各资产类型的独立扫描器."""

import re
from pathlib import Path
from collections import defaultdict
from .utils import real_file, file_ext, file_size_mb, human_size
from .index_builder import match_cn_name, get_prefab_paths, TYPO_FIXES
from .building_keys import (
    BUILD_KEY_ALIASES,
    canonical_build_key,
    split_build_action,
)

# 角色目录结构部件
CHARACTER_PARTS = ["models", "animations", "materials", "material", "textures", "texture", "data", "prefab"]

# 完整度评分
COMPLETENESS_RULES = {"has_model": 30, "has_animation": 30, "has_texture": 20, "has_material": 10, "has_prefab": 5, "has_data": 5}

# Spine 预览图查找: 相对于 RES 根目录
_RES_ROOT = None

def _get_res_root() -> Path:
    """延迟获取 Res 根目录"""
    global _RES_ROOT
    if _RES_ROOT is None:
        from pathlib import Path
        _RES_ROOT = Path(__file__).parent.parent.parent
    return _RES_ROOT

def _find_preview_image(inst_name: str, res_root: Path | None = None) -> str | None:
    """查找角色的预览图: Spine/hero/name/name.png"""
    candidates = [
        f"Spine/hero/{inst_name}/{inst_name}.png",
    ]
    res_root = res_root or _get_res_root()
    for c in candidates:
        if (res_root / c).exists():
            return c
    return None

def _find_build_preview_image(build_key: str, res_root: Path | None = None) -> str | None:
    """查找建筑的预览图"""
    candidates = [
        f"Scenes/Model/build/previews/build_city_{build_key}.png",
    ]
    res_root = res_root or _get_res_root()
    for c in candidates:
        if (res_root / c).exists():
            return c
    return None


def scan_character(root: Path, cn_index: dict, prefab_map: dict, skip_dirs: set) -> dict:
    """扫描 Character/ 下所有角色实例"""
    categories = {}
    for cat_dir in sorted(root.iterdir()):
        if not cat_dir.is_dir(): continue
        cat_name = cat_dir.name
        if cat_name in skip_dirs or cat_name == "NpcComponent": continue
        instances = []

        for inst_dir in sorted(cat_dir.iterdir()):
            if not inst_dir.is_dir(): continue
            inst_name = inst_dir.name

            files = defaultdict(list)
            parts_found = set()
            all_issues = []

            for fpath in inst_dir.rglob("*"):
                if not real_file(fpath): continue
                ext = file_ext(fpath)
                rel = str(fpath.relative_to(inst_dir))
                files[ext].append(rel)

                parent_name = fpath.parent.name if fpath.parent != inst_dir else None
                if parent_name in CHARACTER_PARTS:
                    parts_found.add(parent_name)

                if ext in (".tga", ".psd"):
                    all_issues.append({"type": "texture_format", "msg": f"纹理为 {ext} 格式 ({rel.split('/')[0] if '/' in rel else 'root'})", "file": rel})

                for pattern, fix_msg in TYPO_FIXES:
                    if pattern.search(fpath.name):
                        all_issues.append({"type": "typo", "msg": fix_msg, "file": rel})

            # 计算完整度
            completeness = 0
            has_model = bool(files.get(".fbx") or files.get(".FBX"))
            has_anim = bool(files.get(".anim") or files.get(".controller"))
            has_tex = bool(files.get(".tga") or files.get(".png") or files.get(".psd") or files.get(".jpg"))
            has_mat = bool(files.get(".mat"))
            has_prefab = bool(files.get(".prefab"))
            has_data = bool(files.get(".asset") or files.get(".bytes"))

            if has_model: completeness += COMPLETENESS_RULES["has_model"]
            else: all_issues.append({"type": "missing", "msg": "缺少模型", "file": inst_name})
            if has_anim: completeness += COMPLETENESS_RULES["has_animation"]
            else: all_issues.append({"type": "missing", "msg": "缺少动画", "file": inst_name})
            if has_tex: completeness += COMPLETENESS_RULES["has_texture"]
            else: all_issues.append({"type": "missing", "msg": "缺少纹理", "file": inst_name})
            if has_mat: completeness += COMPLETENESS_RULES["has_material"]
            if has_prefab: completeness += COMPLETENESS_RULES["has_prefab"]
            if has_data: completeness += COMPLETENESS_RULES["has_data"]

            instances.append({
                "name": inst_name,
                "cn_name": match_cn_name(inst_name, cn_index),
                "prefab_paths": get_prefab_paths(inst_name, prefab_map),
                "category": cat_name,
                "completeness": completeness,
                "status": "✅" if completeness >= 80 else ("⚠️" if completeness >= 50 else "❌"),
                "file_counts": {
                    "fbx": len(files.get(".fbx", [])) + len(files.get(".FBX", [])),
                    "anim": len(files.get(".anim", [])),
                    "tga": len(files.get(".tga", [])),
                    "png": len(files.get(".png", [])),
                },
                "issues": all_issues,
                "preview_image": _find_preview_image(inst_name, root.parent),
            })

        categories[cat_name] = {"count": len(instances), "instances": instances}
    return categories


def scan_experts(npc_root: Path, expert_registry: dict) -> dict:
    """按 expert_<职业>_<序号>_low.prefab 扫描专家资源完成度。"""
    pattern = re.compile(
        r"^expert_([a-z0-9]+)_(\d{2})_low\.prefab$",
        re.IGNORECASE,
    )
    found_by_profession = defaultdict(dict)
    unregistered_files = []
    unexpected_files = []

    if npc_root.exists():
        for prefab in sorted(npc_root.glob("expert_*.prefab")):
            match = pattern.fullmatch(prefab.name)
            if not match:
                unexpected_files.append(prefab.name)
                continue

            profession = match.group(1).lower()
            index = int(match.group(2))
            if profession not in expert_registry:
                unregistered_files.append(prefab.name)
                continue
            if index in found_by_profession[profession]:
                unexpected_files.append(prefab.name)
                continue
            found_by_profession[profession][index] = prefab.name

    expert_types = []
    found_total = 0
    complete_type_count = 0
    for profession, config in expert_registry.items():
        expected_count = int(config.get("expected_count", 0))
        found_indices = found_by_profession.get(profession, {})
        slots = []
        for index in range(1, expected_count + 1):
            file_name = f"expert_{profession}_{index:02d}_low.prefab"
            actual_name = found_indices.get(index)
            slots.append({
                "index": index,
                "file_name": file_name,
                "file": (
                    f"Character/Prefab/npc/{actual_name}"
                    if actual_name else None
                ),
                "found": actual_name is not None,
            })

        found_count = sum(1 for slot in slots if slot["found"])
        extra_files = [
            f"Character/Prefab/npc/{file_name}"
            for index, file_name in sorted(found_indices.items())
            if index < 1 or index > expected_count
        ]
        complete = expected_count > 0 and found_count == expected_count
        found_total += found_count
        complete_type_count += int(complete)
        expert_types.append({
            "profession": profession,
            "cn_name": config.get("cn_name", profession),
            "expected_count": expected_count,
            "found_count": found_count,
            "complete": complete,
            "completion_percent": (
                round(found_count * 100 / expected_count)
                if expected_count else 0
            ),
            "building_name": config.get("building_name", ""),
            "building_prefab": config.get("building_prefab", ""),
            "slots": slots,
            "extra_files": extra_files,
        })

    return {
        "type_count": len(expert_types),
        "complete_type_count": complete_type_count,
        "expected_total": sum(
            item["expected_count"] for item in expert_types
        ),
        "found_total": found_total,
        "types": expert_types,
        "unregistered_files": sorted(unregistered_files),
        "unexpected_files": sorted(unexpected_files),
    }


def scan_effect(root: Path) -> dict:
    """扫描 Effect/ 下所有特效，按功能模块分组"""
    modules = defaultdict(lambda: {"prefab": 0, "material": 0, "png": 0, "fbx": 0, "anim": 0, "other": 0, "prefabs": [], "issues": []})
    for fpath in root.rglob("*"):
        if not real_file(fpath): continue
        rel = str(fpath.relative_to(root))
        parts = rel.split("/")
        module = parts[1] if len(parts) >= 2 else "_root"
        ext = file_ext(fpath)
        if ext == ".prefab":
            modules[module]["prefab"] += 1
            modules[module]["prefabs"].append(fpath.stem)
        elif ext == ".mat": modules[module]["material"] += 1
        elif ext == ".png": modules[module]["png"] += 1
        elif ext in (".fbx", ".FBX"): modules[module]["fbx"] += 1
        elif ext == ".anim": modules[module]["anim"] += 1
        else: modules[module]["other"] += 1

        if ext == ".png":
            size_mb = file_size_mb(fpath)
            if size_mb > 0.5:
                modules[module]["issues"].append({"type": "texture_size", "msg": f"特效纹理 > 0.5 MB ({size_mb:.1f} MB)", "file": rel})

    result = {}
    for mod_name, data in sorted(modules.items()):
        data["name"] = mod_name
        data["total"] = sum([data["prefab"], data["material"], data["png"], data["fbx"], data["anim"], data["other"]])
        result[mod_name] = data
    return result


def scan_atlas(root: Path, warn_mb: float = 2.0, critical_mb: float = 3.0) -> dict:
    """扫描 AtlasNew/ 下的图集"""
    atlases = []
    for fpath in sorted(root.glob("*.png")):
        name = fpath.stem
        size_bytes = fpath.stat().st_size
        size_mb = size_bytes / (1024 * 1024)
        has_bytes = (root / f"{name}.bytes").exists()

        severity = "critical" if size_bytes >= critical_mb * 1024 * 1024 else ("warn" if size_bytes >= warn_mb * 1024 * 1024 else "normal")
        issues = []
        for pattern, fix_msg in TYPO_FIXES:
            if pattern.search(name):
                issues.append({"type": "typo", "msg": fix_msg, "file": name})

        atlases.append({"name": name, "size_mb": round(size_mb, 2), "size_human": human_size(size_bytes), "has_bytes": has_bytes, "severity": severity, "issues": issues})

    atlases.sort(key=lambda x: x["size_mb"], reverse=True)
    total_size = sum(a["size_mb"] for a in atlases)
    return {"count": len(atlases), "total_size_mb": round(total_size, 2), "atlases": atlases}


def scan_fgui(root: Path) -> dict:
    """扫描 FGUI/ 下的 UI 模块"""
    modules = []
    for fpath in sorted(root.glob("*_fui.bytes")):
        name = fpath.stem.replace("_fui", "")
        issues = []
        for pattern, fix_msg in TYPO_FIXES:
            if pattern.search(name):
                issues.append({"type": "typo", "msg": fix_msg, "file": fpath.name})
        modules.append({"name": name, "file": fpath.name, "size_human": human_size(fpath.stat().st_size), "issues": issues})
    return {"count": len(modules), "modules": modules}


def _match_registry_key(key_lower: str, registry: dict) -> str | None:
    """大小写不敏感匹配注册表中的 key.
    coal_factory → Coal_factory (exact match)
    """
    if key_lower in registry:
        return key_lower
    key_lower_norm = key_lower.lower()
    for rk in registry:
        if rk.lower() == key_lower_norm:
            return rk
    return None


def scan_buildings(scene_root: Path, cn_index: dict, prefab_map: dict, building_registry: dict = None, building_categories: dict = None, building_prefab_keys: set = None, key_aliases: dict = None) -> dict:
    """扫描 Scenes/Model/build/ 下建筑，以 building_registry 为全集.
    资源判定: building_prefab_keys 中存在的建筑才算有资源 (来自 Scenes/Prefab/build/ 扫描).
    返回: {count, builds: [{key_name, cn_name, category, has_prefab_resource, ...}]}
    """
    build_root = scene_root / "Model" / "build"
    registry = building_registry or {}
    categories = building_categories or {}
    prefab_keys = building_prefab_keys or set()

    # 构建 category 查找表: key → category
    cat_map: dict[str, str] = {}
    for cat, keys in categories.items():
        for k in keys:
            cat_map[k] = cat

    # 1. 从注册表构建所有建筑的基础卡片
    all_builds: dict[str, dict] = {}
    for rk, cn in registry.items():
        has_res = rk.lower() in {k.lower() for k in prefab_keys}
        all_builds[rk] = {
            "key_name": rk,
            "cn_name": cn,
            "category": cat_map.get(rk, "unknown"),
            "has_prefab_resource": has_res,
            "preview_image": _find_build_preview_image(rk, scene_root.parent),
            "levels": [],
            "level_count": 0,
            "fbx": 0, "mat": 0, "texture": 0, "prefab": 0, "anim": 0,
            "completeness": 0,
            "issues": [] if has_res else [{"type": "missing_pf", "msg": "暂无建筑预制体 — Scenes/Prefab/build/ 下无匹配"}],
        }

    # 3. 扫描实际 FBX/纹理等资源，合并到对应建筑（仅对有预制体的建筑）
    if build_root.exists():
        for bdir in sorted(build_root.iterdir()):
            if not bdir.is_dir():
                continue
            dir_name = bdir.name  # e.g. build_city_Coal_factory_lv01

            if not dir_name.startswith("build_city_"):
                continue

            stripped = dir_name[len("build_city_"):]
            m = re.match(r"(.+?)_lv\d+$", stripped, re.IGNORECASE)
            if m:
                stripped = m.group(1)

            matched_rk = _match_registry_key(stripped.lower(), registry)
            if matched_rk is None and key_aliases:
                matched_rk = key_aliases.get(stripped.lower())
            if matched_rk is None:
                continue

            # 只有有预制体的建筑才计数资源
            if not all_builds[matched_rk]["has_prefab_resource"]:
                continue

            fbx_cnt = mat_cnt = tex_cnt = prefab_cnt = anim_cnt = 0
            for fpath in bdir.rglob("*"):
                if not real_file(fpath):
                    continue
                ext = file_ext(fpath)
                if ext in (".fbx", ".FBX"): fbx_cnt += 1
                elif ext == ".mat": mat_cnt += 1
                elif ext in (".png", ".tga", ".psd", ".jpg"): tex_cnt += 1
                elif ext == ".prefab": prefab_cnt += 1
                elif ext == ".anim": anim_cnt += 1

            lv_dirs = [d for d in bdir.iterdir() if d.is_dir() and "lv" in d.name.lower()]
            levels = sorted([d.name for d in lv_dirs])  # 无等级目录则为空列表

            completeness, issues = 100, []
            if fbx_cnt == 0: completeness -= 40; issues.append({"type": "missing", "msg": "缺少模型"})
            if tex_cnt == 0: completeness -= 30; issues.append({"type": "missing", "msg": "缺少纹理"})
            if mat_cnt == 0: completeness -= 20; issues.append({"type": "missing", "msg": "缺少材质"})

            all_builds[matched_rk].update({
                "name": bdir.name,
                "cn_name": registry.get(matched_rk, match_cn_name(bdir.name, cn_index) or ""),
                "prefab_paths": get_prefab_paths(bdir.name, prefab_map),
                "levels": levels,
                "level_count": len(levels),
                "fbx": fbx_cnt, "mat": mat_cnt, "texture": tex_cnt,
                "prefab": prefab_cnt, "anim": anim_cnt,
                "completeness": completeness,
                "issues": issues,
            })

    # 4. 排序: 分类型，每个类型内有资源的在前
    sim_builds = [b for b in all_builds.values() if cat_map.get(b["key_name"]) == "simulation"]
    slg_builds = [b for b in all_builds.values() if cat_map.get(b["key_name"]) == "slg"]
    other_builds = [b for b in all_builds.values() if cat_map.get(b["key_name"], "") not in ("simulation", "slg")]

    for group in [sim_builds, slg_builds, other_builds]:
        group.sort(key=lambda b: (0 if b["has_prefab_resource"] else 1, b["key_name"]))

    builds = sim_builds + slg_builds + other_builds

    return {"count": len(builds), "builds": builds,
            "sim_count": sum(1 for b in builds if b.get("category") == "simulation"),
            "slg_count": sum(1 for b in builds if b.get("category") == "slg"),
            "sim_has_res": sum(1 for b in sim_builds if b["has_prefab_resource"]),
            "slg_has_res": sum(1 for b in slg_builds if b["has_prefab_resource"])}


def scan_scenes(root: Path) -> dict:
    """扫描 Scenes/ 整体结构（关卡 + 环境模型）"""
    result = {"levels": [], "environments": {}}
    levels_root = root / "Levels"
    if levels_root.exists():
        for ldir in sorted(levels_root.iterdir()):
            if not ldir.is_dir(): continue
            prefab_cnt = sum(1 for f in ldir.rglob("*") if real_file(f) and file_ext(f) == ".prefab")
            mat_cnt = sum(1 for f in ldir.rglob("*") if real_file(f) and file_ext(f) == ".mat")
            result["levels"].append({"name": ldir.name, "prefab": prefab_cnt, "mat": mat_cnt})

    model_root = root / "Model"
    if model_root.exists():
        for mdir in sorted(model_root.iterdir()):
            if mdir.name == "build" or not mdir.is_dir(): continue
            result["environments"][mdir.name] = {
                "fbx": sum(1 for f in mdir.rglob("*") if real_file(f) and file_ext(f) in (".fbx", ".FBX")),
                "mat": sum(1 for f in mdir.rglob("*") if real_file(f) and file_ext(f) == ".mat"),
                "prefab": sum(1 for f in mdir.rglob("*") if real_file(f) and file_ext(f) == ".prefab"),
            }
    return result


def scan_spine(root: Path) -> list:
    """扫描 Spine/ 下的骨骼动画"""
    spines = []
    for fpath in root.rglob("*"):
        if not real_file(fpath): continue
        ext = file_ext(fpath)
        if ext in (".txt", ".skel", ".json"):
            parent = fpath.parent
            has_atlas = any(s.name.endswith((".atlas.txt", ".atlas")) for s in parent.iterdir())
            has_texture = any(s.suffix.lower() == ".png" for s in parent.iterdir())
            spines.append({"name": parent.name, "path": str(parent.relative_to(root)), "has_atlas": has_atlas, "has_texture": has_texture})
    seen = set()
    return [s for s in spines if not (s["name"] in seen or seen.add(s["name"]))]


def scan_fonts(root: Path) -> dict:
    ttf = [f.name for f in root.iterdir() if real_file(f) and file_ext(f) == ".ttf"]
    sdf = [f.name for f in root.iterdir() if real_file(f) and file_ext(f) == ".asset" and "sdf" in f.name.lower()]
    return {"ttf": ttf, "sdf_assets": sdf}


def scan_localization(root: Path) -> dict:
    langs = [f.stem for f in sorted(root.glob("*.json"))]
    return {"count": len(langs), "languages": langs}


# Prefab 模块定义: (相对 Res 路径, 模块名, 匹配前缀)
PREFAB_MODULES = [
    ("Character/Prefab/hero", "英雄", "hero_"),
    ("Character/Prefab/monster", "怪物", None),
    ("Character/Prefab/boss", "怪物", None),
    ("Character/Prefab/npc", "NPC", "npc_"),
    ("Character/Prefab/npcComponent", "NPC交互", None),
    ("Scenes/Prefab/furniture", "家具", None),
    ("Scenes/Prefab/build", "内城建筑", "build_"),
    ("Scenes/Prefab/com", "通用组件", None),
]


def _extract_build_key(prefab_name: str) -> str | None:
    """从建筑 prefab 名提取 key_name (不含等级).
    build_city_Coal_factory_lv001 → coal_factory
    build_city_Dormitory_1_lv001 → dormitory_1
    build_city_buju001_01 → buju001 (无等级后缀)
    """
    stem = prefab_name.rsplit(".", 1)[0] if "." in prefab_name else prefab_name
    if not stem.startswith("build_city_"):
        return stem  # 非标准命名，直接返回
    core = stem[len("build_city_"):]  # Coal_factory_lv001 / Dormitory_1_lv001 / buju001_01
    # 移除 _lv\d+ 后缀
    m = re.match(r"(.+?)_lv\d+$", core, re.IGNORECASE)
    if m:
        return m.group(1).lower()
    # 无等级后缀 (如 buju001_01)
    return core.lower()


def _extract_furniture_key(dir_name: str) -> str | None:
    """从家具目录名提取 key_name 用于关联建筑.
    coal_factory_lv03 → coal_factory
    kitchen_room_lv03 → kitchen_room
    """
    m = re.match(r"(.+?)_lv\d+$", dir_name, re.IGNORECASE)
    if m:
        return m.group(1).lower()
    return dir_name.lower()


def _resolve_build_key(raw_key: str) -> str:
    """将磁盘目录提取的 key 归一化为注册表 key."""
    return canonical_build_key(raw_key)


def scan_npc_interactions(npc_prefab_dir: Path, cn_index: dict, building_registry: dict = None) -> dict:
    """扫描 Character/Prefab/npcComponent/ 下的家具交互预制体.
    目录结构: npcComponent/{build_key}_{action_type}[_variant].prefab
    从文件名提取 build_key 和 action_type，按 build_key 分组.
    返回: {count, interactions: [{build_key, cn_name, prefabs: [{name, action_type, has_animator, path}]}]}
    """
    groups: dict[str, list[dict]] = defaultdict(list)

    for fpath in sorted(npc_prefab_dir.glob("*.prefab")):
        stem = fpath.stem  # e.g. coal_factory_hanger, coal_factory_wood_01
        rel_path = str(fpath.relative_to(npc_prefab_dir.parent.parent.parent))  # relative to Res root

        # Parse prefab YAML to check for Animator Controller
        has_animator = False
        controller_guid = ""
        try:
            content = fpath.read_text(encoding="utf-8", errors="ignore")
            if "m_Controller:" in content:
                has_animator = True
                # Extract controller guid
                import re as _re
                m = _re.search(r"m_Controller:\s*\{fileID:\s*\d+,\s*guid:\s*([a-f0-9]+)", content)
                if m:
                    controller_guid = m.group(1)
        except Exception:
            pass

        build_key, action_type = split_build_action(stem, (building_registry or {}).keys())

        entry = {
            "name": stem,
            "action_type": action_type,
            "has_animator": has_animator,
            "controller_guid": controller_guid,
            "path": rel_path,
        }
        groups[build_key].append(entry)

    interactions = []
    build_reg = building_registry or {}
    for build_key, prefabs in sorted(groups.items()):
        # 优先从 building_registry 查找中文名
        matched_rk = _match_registry_key(build_key, build_reg)
        cn = build_reg.get(matched_rk, "") if matched_rk else ""
        if not cn:
            cn = match_cn_name(build_key, cn_index)
        interactions.append({
            "build_key": build_key,
            "cn_name": cn or "",
            "prefabs": prefabs,
        })

    return {"count": len(interactions), "interactions": interactions}


def scan_prefabs(res_root: Path, cn_index: dict, furniture_name_registry: dict = None, building_registry: dict = None) -> dict:
    """扫描指定 Prefab 目录，匹配中文名或标记待配置.
    建筑: 按 key_name 分组合并等级，可关联家具.
    家具: 按 key_name 关联到建筑.
    """
    from .index_builder import extract_code_from_prefab
    groups = {}

    for rel_path, module_name, prefix in PREFAB_MODULES:
        target = res_root / rel_path
        if not target.exists():
            continue
        if module_name not in groups:
            groups[module_name] = {"name": module_name, "configured": [], "unconfigured": [], "total": 0}

        if module_name == "内城建筑":
            # ── 建筑模块: 按 key_name 分组合并等级 ──
            build_reg = building_registry or {}
            build_groups = {}  # key_name → {cn_name, levels: [{file, name, level}]}
            for fpath in sorted(target.rglob("*.prefab")):
                fname = fpath.name
                full_rel = str(fpath.relative_to(res_root))
                stem = fname.rsplit(".", 1)[0]
                key_name = _resolve_build_key(_extract_build_key(stem))
                code = extract_code_from_prefab(stem, full_rel)

                # 优先从 building_registry 查找中文名
                matched_rk = _match_registry_key(key_name, build_reg)
                cn = build_reg.get(matched_rk, "") if matched_rk else ""
                if not cn:
                    cn = match_cn_name(code or stem, cn_index)

                if key_name not in build_groups:
                    build_groups[key_name] = {
                        "key_name": key_name,
                        "cn_name": cn or "",
                        "levels": [],
                    }
                if cn and not build_groups[key_name]["cn_name"]:
                    build_groups[key_name]["cn_name"] = cn

                # 提取等级信息
                lv_m = re.search(r"_lv(\d+)", stem, re.IGNORECASE)
                level = lv_m.group(1) if lv_m else "?"
                build_groups[key_name]["levels"].append({
                    "file": full_rel,
                    "name": stem,
                    "level": level,
                })

            for key_name, bg in sorted(build_groups.items()):
                entry = {
                    "key_name": key_name,
                    "cn_name": bg["cn_name"],
                    "levels": bg["levels"],
                    "level_count": len(bg["levels"]),
                }
                if bg["cn_name"]:
                    groups[module_name]["configured"].append(entry)
                else:
                    groups[module_name]["unconfigured"].append(entry)
                groups[module_name]["total"] += 1

        elif module_name == "家具":
            # ── 家具模块: 按目录分组，提取家具编号和中文名 ──
            furn_reg = furniture_name_registry or {}
            groups[module_name]["unexpected_prefabs"] = []
            for fpath in sorted(target.rglob("*.prefab")):
                fname = fpath.name
                full_rel = str(fpath.relative_to(res_root))
                stem = fname.rsplit(".", 1)[0]
                if not stem.startswith("furniture_"):
                    groups[module_name]["unexpected_prefabs"].append(full_rel)
                    continue
                # 家具所在子目录名即为关联 key
                parent_dir = fpath.parent.name
                build_key = _resolve_build_key(_extract_furniture_key(parent_dir))

                # 提取家具编号 (文件名最后 _\d+ 后缀，可选 _lv\d+ 变体)
                furn_num = ""
                num_m = re.search(r"_(\d{2,3})(?:_lv\d+)?$", stem)
                if num_m:
                    furn_num = num_m.group(1)

                # 从注册表查找中文名和数量 (格式: [name, qty])
                entry_data = furn_reg.get(build_key, {}).get(furn_num) if furn_num else None
                cn = entry_data[0] if entry_data else ""
                furn_qty = entry_data[1] if entry_data and len(entry_data) > 1 else 1

                # 如果注册表没有，尝试 cn_index
                if not cn:
                    code = extract_code_from_prefab(stem, full_rel)
                    cn = match_cn_name(code or stem, cn_index)

                entry = {
                    "file": full_rel,
                    "name": stem,
                    "furn_num": furn_num,
                    "furn_qty": furn_qty,
                    "build_key": build_key,
                    "parent_dir": parent_dir,
                }
                if cn:
                    entry["cn_name"] = cn
                    groups[module_name]["configured"].append(entry)
                else:
                    # 有编号但无映射 → 标记未完成
                    if furn_num:
                        entry["cn_name"] = f"⚠️ 未完成(#{furn_num})"
                    groups[module_name]["unconfigured"].append(entry)
                groups[module_name]["total"] += 1

        else:
            # ── 其他模块: 保持原逻辑 ──
            for fpath in sorted(target.rglob("*.prefab")):
                fname = fpath.name
                full_rel = str(fpath.relative_to(res_root))
                code = extract_code_from_prefab(fname.rsplit(".", 1)[0], full_rel)
                cn = match_cn_name(code or fname.rsplit(".", 1)[0], cn_index)

                entry = {"file": full_rel, "name": fname.rsplit(".", 1)[0]}
                if cn:
                    entry["cn_name"] = cn
                    groups[module_name]["configured"].append(entry)
                else:
                    groups[module_name]["unconfigured"].append(entry)
                groups[module_name]["total"] += 1

    return groups


def scan_timeline(res_root: Path, cn_index: dict) -> dict:
    """扫描 Timeline/ 下的 playable 时间线资源.
    目录结构: Timeline/{category}/*.playable
    迁移自 Hero/xxx/temptimeline/*.playable → Timeline/hero/*.playable
    返回: {count, timelines: [{name, category, file}]}
    """
    timeline_root = res_root / "Timeline"
    if not timeline_root.exists():
        return {"count": 0, "timelines": []}

    timelines = []
    for fpath in sorted(timeline_root.rglob("*.playable")):
        if not real_file(fpath):
            continue
        rel = str(fpath.relative_to(res_root))
        category = rel.split("/")[1] if len(rel.split("/")) >= 2 else "_root"
        name = fpath.stem
        cn = match_cn_name(name, cn_index)

        timelines.append({
            "name": name,
            "category": category,
            "file": rel,
            "cn_name": cn or "",
        })

    return {"count": len(timelines), "timelines": timelines}
