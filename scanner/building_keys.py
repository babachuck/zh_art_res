"""建筑资源 key 的统一归一化与文件名拆分。"""

from collections.abc import Iterable


BUILD_KEY_ALIASES = {
    "city_clinic": "clinic",
    "iron_factory": "coal_factory",
    "kitchen_room": "dining_hall",
    "hunter_house": "fishery",
    "oil_factory": "iron_ore_plant",
    "recreation_square": "plaza",
    "dormitory_1": "living_quarters",
    "dormitory_2": "living_quarters",
    "research_institute": "tech_lab",
    "military_hospital": "field_hospital",
    "warehouse": "supply_depot",
    "hero_tavern": "tavern",
    "barracks_1": "barracks",
    "barracks_2": "barracks",
}


def canonical_build_key(raw_key: str) -> str:
    """将磁盘或旧配置中的建筑 key 转为统一小写 key。"""
    key = (raw_key or "").strip().lower()
    return BUILD_KEY_ALIASES.get(key, key)


def split_build_action(stem: str, known_build_keys: Iterable[str]) -> tuple[str, str]:
    """按已知建筑 key 的最长前缀拆分 npcComponent 文件名。"""
    stem_lower = stem.lower()
    candidates = {key.lower() for key in known_build_keys}
    candidates.update(BUILD_KEY_ALIASES)

    matches = [
        key
        for key in candidates
        if stem_lower == key or stem_lower.startswith(f"{key}_")
    ]
    if matches:
        matched = max(matches, key=len)
        action_type = stem_lower[len(matched):].lstrip("_")
        return canonical_build_key(matched), action_type

    parts = stem_lower.rsplit("_", 1)
    if len(parts) == 2:
        return canonical_build_key(parts[0]), parts[1]
    return canonical_build_key(stem_lower), ""
