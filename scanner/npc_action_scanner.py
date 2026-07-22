"""扫描 CitySimulation 建筑 prefab，提取 NPC 动作序列.

来源: Assets/CitySimulation/build/{中文}_{数字ID}.prefab
提取: CityNpcBehaviourSeq → behaviourList[{moveAniName, aniName, extraModelDatas}]
"""
import re
from pathlib import Path

# CitySim build ID → 注册表 key
BUILD_ID_MAP = {
    "101100001": "dining_hall",     # 厨房
    "101100004": "clinic",          # 诊疗室
    "101100005": "plaza",            # 休闲广场
    "101110001": "living_quarters", # 宿舍1
    "101110011": "living_quarters", # 宿舍2
    "101200001": "coal_factory",    # 木材厂1
    "101200002": "fishery",         # 鱼肉厂1
    "101200003": "iron_ore_plant",  # 石油1
    "101200019": "coal_factory",    # 木材厂2
    "101200020": "fishery",         # 鱼肉厂2
    "101200021": "iron_ore_plant",  # 石油2
}

# extraModelId → 工具名
EXTRA_MODEL_NAMES = {
    "3200001": "挂架",
    "3200002": "木头原木",
    "3200003": "木料",
    "3200004": "木板",
}


def scan_npc_actions(citysim_root: Path, building_registry: dict) -> dict[str, list[dict]]:
    """扫描 CitySimulation/build/ 下所有 prefab，返回 {registry_key: [action_entry]}"""
    build_dir = citysim_root / "build"
    if not build_dir.exists():
        return {}

    actions: dict[str, list[dict]] = {}

    for pf_path in sorted(build_dir.iterdir()):
        if pf_path.suffix != ".prefab":
            continue

        # 解析文件名: 中文_数字ID.prefab
        stem = pf_path.stem  # e.g. 木材厂1_101200001
        m = re.search(r"_(\d{8,})$", stem)
        if not m:
            continue
        build_id = m.group(1)  # e.g. 101200001
        registry_key = BUILD_ID_MAP.get(build_id)
        if not registry_key or registry_key not in building_registry:
            continue

        # 解析 YAML 提取行为序列
        with open(pf_path, "r", encoding="utf-8", errors="replace") as f:
            content = f.read()

        seqs = _extract_behaviour_seqs(content)
        if seqs:
            for seq in seqs:
                seq["source_prefab"] = pf_path.name
                seq["build_id"] = build_id
            actions.setdefault(registry_key, []).extend(seqs)

    return actions


def _extract_behaviour_seqs(yaml_content: str) -> list[dict]:
    """从 Unity prefab YAML 中提取 CityNpcBehaviourSeq 的行为列表."""
    results = []
    documents = re.split(r"(?m)^---\s+!u!", yaml_content)
    script_guid = "152e90e6280b4b22a4bb9972c7ea94b8"

    for document in documents:
        if script_guid not in document:
            continue

        lines = document.splitlines()
        list_index = next(
            (
                index
                for index, line in enumerate(lines)
                if re.match(r"^\s*behaviourList:\s*$", line)
            ),
            None,
        )
        if list_index is None:
            continue

        list_indent = len(lines[list_index]) - len(lines[list_index].lstrip())
        list_end = len(lines)
        for index in range(list_index + 1, len(lines)):
            line = lines[index]
            if not line.strip():
                continue
            indent = len(line) - len(line.lstrip())
            if indent <= list_indent and not line.lstrip().startswith("- "):
                list_end = index
                break

        entry_pattern = re.compile(
            rf"^[ ]{{{list_indent}}}-\s+moveAniName:[ \t]*(.*)$"
        )
        entry_starts = [
            index
            for index in range(list_index + 1, list_end)
            if entry_pattern.match(lines[index])
        ]
        direct_field_indent = " " * (list_indent + 2)
        entries = []

        for position, start in enumerate(entry_starts):
            end = (
                entry_starts[position + 1]
                if position + 1 < len(entry_starts)
                else list_end
            )
            entry_lines = lines[start:end]
            move_match = entry_pattern.match(entry_lines[0])
            move = (
                move_match.group(1).strip().strip("'").strip('"')
                if move_match
                else ""
            )
            ani = ""
            is_loop_ani = False
            for line in entry_lines[1:]:
                if line.startswith(f"{direct_field_indent}aniName:"):
                    ani = line.split(":", 1)[1].strip().strip("'").strip('"')
                elif line.startswith(f"{direct_field_indent}isLoopAni:"):
                    is_loop_ani = line.split(":", 1)[1].strip() == "1"

            if not move and not ani:
                continue

            item_ids = [
                match.group(1)
                for line in entry_lines
                if (match := re.search(r"extraModelId:\s*(\d+)", line))
            ]
            entries.append({
                "moveAniName": move,
                "aniName": ani,
                "isLoopAni": is_loop_ani,
                "extraModels": [
                    EXTRA_MODEL_NAMES.get(item_id, f"ID:{item_id}")
                    for item_id in item_ids
                ],
            })

        if entries:
            results.append({
                "isWork": bool(
                    re.search(r"(?m)^\s*isWork:\s*1\s*$", document)
                ),
                "isLoop": bool(
                    re.search(r"(?m)^\s*isLoop:\s*1\s*$", document)
                ),
                "steps": entries,
            })

    return results


# NPC 动作中英文映射
ANIM_CN_MAP = {
    "idle": "待机", "move": "移动", "moving": "行走", "moving02": "变速行走",
    "run": "奔跑", "bathing": "洗澡", "chop": "砍剁", "commonac": "通用动作",
    "complain": "抱怨", "eat": "进食", "excretion": "排泄", "happy": "开心",
    "ill": "生病", "pickup": "拾取", "retrieve": "拿取", "saw": "锯",
    "sleep": "睡觉", "stir": "搅拌", "treat": "治疗", "washing": "洗涤",
    "attack": "攻击",
    "dead": "死亡",
    "victory": "胜利",
    "idle2": "待机2",
    "skill": "技能",
}

# NPC 类型 → 中文标签
NPC_TYPE_LABELS = {
    "male_resident": "男 NPC",
    "female_resident": "女 NPC",
    "male_expert": "男专家",
    "female_expert": "女专家",
}


def scan_npc_animations(npc_root: Path) -> dict:
    """扫描 Character/Npc/ 下各 NPC 类型的动画资源.
    返回: {npc_type_key: {label, anims: [{name, cn_name, file}]}}"""
    if not npc_root.exists():
        return {}

    results = {}
    for npc_dir in sorted(npc_root.iterdir()):
        if not npc_dir.is_dir():
            continue
        name = npc_dir.name  # e.g. npc_common_maleresident

        # 判断 NPC 类型
        if "femaleresident" in name:
            npc_type = "female_resident"
        elif "maleresident" in name:
            npc_type = "male_resident"
        elif "female_expert" in name:
            npc_type = "female_expert"
        elif "male_expert" in name:
            npc_type = "male_expert"
        else:
            continue

        anims_dir = npc_dir / "animations"
        if not anims_dir.exists():
            results[npc_type] = {"label": NPC_TYPE_LABELS.get(npc_type, name), "anims": []}
            continue

        anims = []
        for af in sorted(anims_dir.iterdir()):
            if af.suffix != ".anim":
                continue
            stem = af.stem  # e.g. npc_common_femaleresident@moving
            m = re.match(r".+@(.+)$", stem)
            if not m:
                continue
            action = m.group(1)
            cn = ANIM_CN_MAP.get(action, action)
            anims.append({
                "file": af.name,
                "action": action,
                "cn_name": cn,
                "size_mb": round(af.stat().st_size / 1048576, 2) if af.stat().st_size > 0 else 0,
            })

        results[npc_type] = {
            "label": NPC_TYPE_LABELS.get(npc_type, name),
            "anims": anims,
        }

    return results


def scan_creature_animations(creature_root: Path, creature_type: str) -> dict:
    """扫描 Creature/Monster 或 Creature/Boss 动画目录.
    返回: {instance_name: {label, type, anims: [{name, cn_name, file}]}}
    """
    results = {}
    if not creature_root.exists():
        return results

    for sub_dir in sorted(creature_root.iterdir()):
        if not sub_dir.is_dir():
            continue
        inst_name = sub_dir.name
        anims_dir = sub_dir / "animations"
        if not anims_dir.exists():
            continue

        anims = []
        for af in sorted(anims_dir.iterdir()):
            if af.suffix != ".anim":
                continue
            stem = af.stem
            m = re.match(r".+@(.+)$", stem)
            if not m:
                continue
            # 过滤 weapon 类动画（非角色动画）
            if "weapon" in stem.lower():
                continue
            action = m.group(1)
            cn = ANIM_CN_MAP.get(action, action)
            anims.append({
                "file": af.name,
                "action": action,
                "cn_name": cn,
                "size_mb": round(af.stat().st_size / 1048576, 2),
            })

        if anims:
            results[inst_name] = {
                "label": inst_name,
                "type": creature_type,
                "anims": anims,
            }

    return results


def _yaml_val(text: str, key: str) -> str | None:
    """提取 YAML key: value（仅简单值、不跨行）"""
    m = re.search(rf"(?m)^\s*{re.escape(key)}:[ \t]*(.*)$", text)
    if m:
        v = m.group(1).strip().strip("'").strip('"')
        return v if v else None
    return None
