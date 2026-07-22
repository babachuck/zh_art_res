"""从配置表 Excel 加载中文名索引和 prefab 路径映射."""

import re
from collections import defaultdict


# 拼写检查模式
TYPO_FIXES = [
    (re.compile(r"Solider", re.IGNORECASE), "Solider → Soldier"),
    (re.compile(r"phonenix", re.IGNORECASE), "phonenix → phoenix"),
]


def extract_code_from_prefab(prefab_name: str, full_path: str = "") -> str | None:
    """从 prefab 文件名中提取匹配目录的代码名"""
    # hero_aoleiliya_01_show → hero_aoleiliya_01
    m = re.match(r"(hero_[a-z]+_\d+)(?:_show|_low_battle|_scene|_fight)", prefab_name)
    if m: return m.group(1)
    m = re.match(r"(hero_\w+_\d+)_", prefab_name)
    if m: return m.group(1)
    # hero_ayla_01 (裸名，无后缀)
    m = re.match(r"^(hero_[a-z]+_\d+)$", prefab_name)
    if m: return m.group(1)

    # NPC
    m = re.match(r"(npc_[a-z]+_\d+)_", prefab_name)
    if m: return m.group(1)
    m = re.match(r"(npc_[a-z]+)_", prefab_name)
    if m: return m.group(1)

    # 士兵
    m = re.match(r"(soldier_[a-z]+_lv\d+)", prefab_name)
    if m: return m.group(1)

    # 建筑: build_city_Energy_center_lv01 → Energy_center
    m = re.match(r"build_city_(.+)_lv\d+", prefab_name)
    if m: return m.group(1)

    # 怪物/Boss
    m = re.match(r"(monster_\w+)_low_battle", prefab_name)
    if m: return m.group(1)
    m = re.match(r"(boss_\w+)_low_battle", prefab_name)
    if m: return m.group(1)

    return None


def load_cn_name_index(resource_path_xlsx: str, manual_override: dict = None) -> tuple[dict, dict]:
    """
    从 resourcePath.xlsx 读取 artResourcePath 配置。
    返回: (cn_index: {code: cn_name}, prefab_map: {code: [prefab_paths]})
    """
    idx = {}
    prefab_map = defaultdict(list)

    try:
        import openpyxl
        wb = openpyxl.load_workbook(resource_path_xlsx, data_only=True)
        ws = wb.active

        begin_row = None
        for row in range(1, 20):
            if ws.cell(row, 1).value and "BEGIN" in str(ws.cell(row, 1).value):
                begin_row = row + 1
                break
        if not begin_row:
            return {}, {}

        for row in range(begin_row, ws.max_row + 1):
            rid = ws.cell(row, 2).value
            if rid is None:
                continue
            path = ws.cell(row, 3).value
            desc = ws.cell(row, 4).value
            if not path or not desc:
                continue

            path_str = str(path).strip().replace("\\", "/")
            cn_name = str(desc).strip()

            skip_name = (
                re.match(r"^(英雄|小怪)\d+$", cn_name)
                or "战斗场景模型" in cn_name
                or "场景模型" in cn_name
                or "漫画" in cn_name
            )

            filename = path_str.split("/")[-1]
            code = extract_code_from_prefab(filename.rsplit(".", 1)[0], path_str)
            if code:
                if not skip_name:
                    idx[code] = cn_name  # last wins
                if path_str not in prefab_map[code]:
                    prefab_map[code].append(path_str)

        wb.close()
    except ImportError:
        print("  ⚠️ openpyxl 未安装")
    except Exception as e:
        print(f"  ⚠️ 读取 resourcePath.xlsx 失败: {e}")

    # 手动修正
    if manual_override:
        for code, name in manual_override.items():
            idx[code] = name  # 覆盖已有 + 新增未在 xlsx 中的条目

    return idx, dict(prefab_map)


def match_cn_name(code: str, cn_index: dict) -> str:
    """查找中文名，支持大小写不敏感 + 多级模糊匹配"""
    if code in cn_index:
        return cn_index[code]

    code_lower = code.lower()
    for k, v in cn_index.items():
        if k.lower() == code_lower:
            return v

    # 建筑: build_city_XXX_lv01 → XXX
    m = re.match(r"build_city_(.+?)(?:_lv\d+)?$", code)
    if m:
        core = m.group(1)
        if core in cn_index: return cn_index[core]
        core_lower = core.lower()
        for k, v in cn_index.items():
            if k.lower() == core_lower: return v

    # NPC: npc_common_xxx → npc_xxx
    npc_m = re.match(r"npc_common_(.+)$", code)
    if npc_m:
        base = npc_m.group(1)
        base_lower = base.lower()
        for k, v in cn_index.items():
            if base_lower in k.lower(): return v

    # 去前缀模糊匹配
    parts = code.split("_")
    for i in range(1, len(parts)):
        candidate = "_".join(parts[i:])
        if candidate in cn_index: return cn_index[candidate]
        cand_lower = candidate.lower()
        for k, v in cn_index.items():
            if k.lower() == cand_lower: return v

    return ""


def get_prefab_paths(code: str, prefab_map: dict) -> list:
    """获取资产对应的 prefab 路径列表"""
    paths = []
    if code in prefab_map:
        paths = prefab_map[code]
    if not paths:
        code_lower = code.lower()
        for k, v in prefab_map.items():
            if k.lower() == code_lower: paths = v; break
    if not paths:
        m = re.match(r"build_city_(.+?)(?:_lv\d+)?$", code)
        if m:
            core_lower = m.group(1).lower()
            for k, v in prefab_map.items():
                if k.lower() == core_lower or core_lower in k.lower():
                    paths = v; break
    seen = set()
    return [p for p in paths if not (p in seen or seen.add(p))]


def scan_hero_prefabs_from_fs(res_root: str) -> dict:
    """直接扫描 Character/Prefab/hero/ 下的 .prefab 文件，建立 hero_code → [paths] 映射。
    用于补充 resourcePath.xlsx 中未包含的英雄预制体路径。
    返回: {hero_code: [relative_paths]}
    """
    import os
    hero_pf_dir = os.path.join(res_root, "Character", "Prefab", "hero")
    pf_map: dict[str, list] = defaultdict(list)

    if not os.path.isdir(hero_pf_dir):
        return dict(pf_map)

    for fname in sorted(os.listdir(hero_pf_dir)):
        if not fname.endswith(".prefab"):
            continue
        stem = fname.rsplit(".", 1)[0]
        code = extract_code_from_prefab(stem, f"Character/Prefab/hero/{fname}")
        if code:
            rel_path = f"Character/Prefab/hero/{fname}"
            if rel_path not in pf_map[code]:
                pf_map[code].append(rel_path)

    return dict(pf_map)
