"""引用分析 — 追踪资产间的依赖和引用关系。"""

import re
from pathlib import Path
from collections import defaultdict


def _parse_prefab_references(prefab_path: Path) -> list:
    """解析单个 .prefab 文件的引用关系（YAML 格式中的引用 GUID 或文件路径）。"""
    refs = []
    try:
        text = prefab_path.read_text(encoding="utf-8", errors="ignore")
        # Unity YAML prefab: 查找 m_GameObject, m_Mesh, m_Material, m_Controller 等引用
        for m in re.finditer(r"(?:m_GameObject|m_Mesh|m_Material|m_Controller|m_Sprite|m_AnimationClip)\s*:\s*\{fileID:\s*(\d+)", text):
            refs.append({"type": "unity_ref", "file_id": m.group(1)})

        # 引用外部 .prefab 或 .asset 的文件路径
        for m in re.finditer(r'reference:\s*"?([^"\n]+\.(?:prefab|asset|controller|mat|anim))"?', text):
            refs.append({"type": "external_file", "path": m.group(1)})

        # 引用 Sprite/Texture
        for m in re.finditer(r'm_Sprite:\s*\{fileID:\s*(\d+),\s*guid:\s*([a-f0-9]+)', text):
            refs.append({"type": "sprite_ref", "guid": m.group(2)})

    except Exception:
        pass
    return refs


def _parse_scene_references(scene_path: Path) -> list:
    """解析 .unity 场景文件的引用关系。"""
    refs = []
    try:
        text = scene_path.read_text(encoding="utf-8", errors="ignore")
        for m in re.finditer(r'(?:m_Scene|m_GameObject|m_Mesh|m_Material)\s*:\s*\{fileID:\s*(\d+)', text):
            refs.append({"type": "scene_ref", "file_id": m.group(1)})
        for m in re.finditer(r'reference:\s*"?([^"\n]+\.(?:prefab|asset))"?', text):
            refs.append({"type": "scene_external", "path": m.group(1)})
        # Corrupt/damaged scene indicator
        if re.search(r"Error:\s*(Couldn't|Failed|Missing)", text, re.I):
            refs.append({"type": "scene_error", "detail": m.group(0) if (m := re.search(r"Error.*", text)) else "未知"})
    except Exception:
        pass
    return refs


def scan_references(res_root: Path) -> dict:
    """
    扫描 Res 根目录下的引用关系。
    返回: {
        "prefab_refs": {prefab_name: [refs]},
        "scene_refs": {scene_name: [refs]},
        "orphan_assets": [asset_names],     # 未被任何prefab/scene引用的资产
        "cross_asset_refs": {from_asset: [to_assets]},
    }
    """
    prefab_refs = {}
    scene_refs = {}
    referenced_assets = set()
    all_assets = set()

    # 扫描所有 .prefab
    for pf in sorted(res_root.rglob("*.prefab")):
        rel = str(pf.relative_to(res_root))
        refs = _parse_prefab_references(pf)
        if refs:
            prefab_refs[rel] = refs

    # 扫描所有 .unity 场景
    for sf in sorted(res_root.rglob("*.unity")):
        rel = str(sf.relative_to(res_root))
        refs = _parse_scene_references(sf)
        if refs:
            scene_refs[rel] = refs

    # 收集引用到的资产名
    for prefab_name, refs in prefab_refs.items():
        referenced_assets.add(prefab_name)
        for r in refs:
            if r["type"] == "external_file":
                ref_path = r["path"].replace("\\", "/").strip()
                referenced_assets.add(ref_path)

    for scene_name, refs in scene_refs.items():
        referenced_assets.add(scene_name)

    # 收集所有资产根目录
    for fpath in res_root.rglob("*"):
        if fpath.is_file() and fpath.suffix.lower() in (
            ".prefab", ".unity", ".fbx", ".anim", ".controller", ".mat", ".asset",
            ".tga", ".png", ".psd", ".jpg",
        ):
            rel = str(fpath.relative_to(res_root))
            all_assets.add(rel)

    # 孤立资产
    orphan_assets = sorted(all_assets - referenced_assets)

    # 交叉引用图: from → [to]
    cross_asset_refs = defaultdict(list)
    for prefab_name, refs in prefab_refs.items():
        for r in refs:
            if r["type"] == "external_file":
                cross_asset_refs[prefab_name].append(r["path"])

    return {
        "prefab_refs": dict(sorted(prefab_refs.items())),
        "scene_refs": dict(sorted(scene_refs.items())),
        "orphan_assets": orphan_assets[:200],  # 限制输出量
        "orphan_count": len(orphan_assets),
        "cross_asset_refs": dict(cross_asset_refs),
    }
