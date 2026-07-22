"""从 hero.xlsx 加载英雄 ID 和名称信息。"""

from pathlib import Path


def load_hero_ids(hero_xlsx_path: str) -> dict:
    """
    从 hero.xlsx 读取英雄配置表。
    返回: {hero_id: {name, code, desc, ...}}
    """
    heroes = {}
    try:
        import openpyxl
        wb = openpyxl.load_workbook(hero_xlsx_path, data_only=True)
        ws = wb.active

        begin_row = None
        for row in range(1, 20):
            val = ws.cell(row, 1).value
            if val and "BEGIN" in str(val):
                begin_row = row + 1
                break
        if not begin_row:
            return heroes

        # 通常 hero.xlsx 列: A=模板, B=英雄ID, C=名字, ...
        for row in range(begin_row, ws.max_row + 1):
            hero_id = ws.cell(row, 2).value
            if hero_id is None:
                break
            name = ws.cell(row, 4).value  # 中文名
            desc = ws.cell(row, 5).value  # 描述

            hero_str = str(hero_id).strip()
            heroes[hero_str] = {
                "hero_id": hero_str,
                "cn_name": str(name).strip() if name else "",
                "description": str(desc).strip() if desc else "",
            }

        wb.close()
    except ImportError:
        print("  ⚠️ openpyxl 未安装，无法加载 hero.xlsx")
    except Exception as e:
        print(f"  ⚠️ 读取 hero.xlsx 失败: {e}")

    return heroes


def scan_config_gaps(hero_ids: dict, character_assets: dict, cn_index: dict) -> dict:
    """
    对比英雄配置表与实际资产目录，找出差异。
    返回: {"config_only": [...], "asset_only": [...], "cn_name_gaps": [...]}
    """
    config_only = []
    asset_only = []
    cn_name_gaps = []

    # 实际资产中存在的 hero_xxx 代码
    asset_codes = set()
    for cat_data in character_assets.values():
        for inst in cat_data.get("instances", []):
            code = inst.get("name", "")
            if code.startswith("hero_"):
                asset_codes.add(code)

    # 配置表中的 hero_id → 期望的 code
    expected_codes = set()
    for hid, info in hero_ids.items():
        code = f"hero_{hid}" if not hid.startswith("hero_") else hid
        expected_codes.add(code)

    # 有配置表但没资产的
    for code in sorted(expected_codes):
        # 尝试模糊匹配 (hero_aoleiliya_01 vs hero_aoleiliya_01 or hero_aoleiliya)
        found = False
        for ac in asset_codes:
            if code == ac or ac.startswith(code) or code.startswith(ac):
                found = True
                break
        if not found:
            config_only.append(code)

    # 有资产但配置表缺失的
    for code in sorted(asset_codes):
        found = False
        for ec in expected_codes:
            if code == ec or code.startswith(ec) or ec.startswith(code):
                found = True
                break
        if not found:
            asset_only.append(code)

    # 中文名缺口 — 资产缺少中文名
    for code in sorted(asset_codes):
        if code not in cn_index:
            cn_name_gaps.append(code)

    return {
        "config_only": config_only,
        "asset_only": asset_only,
        "cn_name_gaps": cn_name_gaps,
    }


def scan_resx_gaps(resource_path_xlsx: str, asset_codes: set) -> dict:
    """
    双向校验: 配置表(resourcePath.xlsx)中定义的资产 vs 实际文件系统中存在的资产。
    返回: {"defined_but_not_found": [...], "asset_but_not_defined": [...]}
    """
    defined_but_not_found = []
    asset_but_not_defined = []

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
            return {"defined_but_not_found": [], "asset_but_not_defined": []}

        defined_codes = set()
        for row in range(begin_row, ws.max_row + 1):
            rid = ws.cell(row, 2).value
            path = ws.cell(row, 3).value
            if rid is None or not path:
                break
            path_str = str(path).strip().replace("\\", "/")
            filename = path_str.split("/")[-1]
            # 从配置表路径提取 code
            from .index_builder import extract_code_from_prefab
            code = extract_code_from_prefab(filename.rsplit(".", 1)[0], path_str)
            if code:
                defined_codes.add(code)

        wb.close()

        # 有定义但资产中找不到
        for code in sorted(defined_codes - asset_codes):
            defined_but_not_found.append(code)

        # 资产中存在但配置表没定义
        for code in sorted(asset_codes - defined_codes):
            asset_but_not_defined.append(code)

    except Exception as e:
        print(f"  ⚠️ 配置表闭环扫描失败: {e}")

    return {
        "defined_but_not_found": defined_but_not_found,
        "asset_but_not_defined": asset_but_not_defined,
    }
