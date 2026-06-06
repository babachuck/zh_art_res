"""各资产类型的独立扫描器."""

import re
from pathlib import Path
from collections import defaultdict
from .utils import real_file, file_ext, file_size_mb, human_size
from .index_builder import match_cn_name, get_prefab_paths, TYPO_FIXES

# 角色目录结构部件
CHARACTER_PARTS = ["models", "animations", "materials", "material", "textures", "texture", "data", "prefab"]

# 完整度评分
COMPLETENESS_RULES = {"has_model": 30, "has_animation": 30, "has_texture": 20, "has_material": 10, "has_prefab": 5, "has_data": 5}


def scan_character(root: Path, cn_index: dict, prefab_map: dict, skip_dirs: set) -> dict:
    """扫描 Character/ 下所有角色实例"""
    categories = {}
    for cat_dir in sorted(root.iterdir()):
        if not cat_dir.is_dir(): continue
        cat_name = cat_dir.name
        if cat_name in skip_dirs: continue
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
                    all_issues.append({"type": "texture_format", "msg": f"纹理为 {ext} 格式", "file": rel})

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
            })

        categories[cat_name] = {"count": len(instances), "instances": instances}
    return categories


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


def scan_buildings(scene_root: Path, cn_index: dict, prefab_map: dict) -> dict:
    """扫描 Scenes/Model/build/ 下建筑"""
    builds = []
    build_root = scene_root / "Model" / "build"
    if not build_root.exists():
        return {"count": 0, "builds": []}

    for bdir in sorted(build_root.iterdir()):
        if not bdir.is_dir(): continue
        fbx_cnt = mat_cnt = tex_cnt = prefab_cnt = anim_cnt = 0
        for fpath in bdir.rglob("*"):
            if not real_file(fpath): continue
            ext = file_ext(fpath)
            if ext in (".fbx", ".FBX"): fbx_cnt += 1
            elif ext == ".mat": mat_cnt += 1
            elif ext in (".png", ".tga", ".psd", ".jpg"): tex_cnt += 1
            elif ext == ".prefab": prefab_cnt += 1
            elif ext == ".anim": anim_cnt += 1

        lv_dirs = [d for d in bdir.iterdir() if d.is_dir() and "lv" in d.name.lower()]
        levels = sorted([d.name for d in lv_dirs]) or ["Lv1"]

        completeness, issues = 100, []
        if fbx_cnt == 0: completeness -= 40; issues.append({"type": "missing", "msg": "缺少模型"})
        if tex_cnt == 0: completeness -= 30; issues.append({"type": "missing", "msg": "缺少纹理"})
        if mat_cnt == 0: completeness -= 20; issues.append({"type": "missing", "msg": "缺少材质"})

        builds.append({
            "name": bdir.name, "cn_name": match_cn_name(bdir.name, cn_index),
            "prefab_paths": get_prefab_paths(bdir.name, prefab_map),
            "levels": levels, "fbx": fbx_cnt, "mat": mat_cnt, "texture": tex_cnt,
            "prefab": prefab_cnt, "anim": anim_cnt, "completeness": completeness, "issues": issues,
        })
    return {"count": len(builds), "builds": builds}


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
