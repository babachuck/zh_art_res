"""健康度评分 — 综合多个维度给资产库整体打分。"""

from pathlib import Path
from typing import Any


def compute_health(snapshot: dict, naming_violations: list[str] = None) -> dict:
    """
    计算资产库整体健康度评分 (0-100)。
    维度：
    - 覆盖率 (30%): asset_types_present / 期望类型数
    - 完整度 (30%): 平均完整度
    - 合规性 (25%): 问题数相对资产量的比例
    - 命名规范 (15%): 命名规则违规比例
    """
    assets = snapshot.get("assets", {})
    naming_violations = naming_violations or []

    # ── 覆盖率 ──
    expected_categories = {"character", "atlas", "effect", "fgui", "scenes", "builds", "spine", "fonts", "localization"}
    present = [k for k in expected_categories if k in assets]
    coverage_score = 100.0 * len(present) / len(expected_categories)

    # ── 完整度 ──
    completeness_list = snapshot.get("completeness_summary", [])
    if completeness_list:
        avg = sum(s.get("completeness", 0) for s in completeness_list) / len(completeness_list)
    else:
        avg = 0

    # ── 合规性 ──
    issues = snapshot.get("naming_issues", [])
    total_assets = sum(
        len(instances.get("instances", []))
        for cat_data in assets.get("character", {}).values()
        if isinstance(cat_data, dict)
        for instances in [cat_data]
    )
    total_assets += assets.get("builds", {}).get("count", 0)
    total_assets += assets.get("atlas", {}).get("count", 0)

    if total_assets > 0:
        issue_ratio = len(issues) / total_assets
        compliance_score = max(0, 100 - issue_ratio * 200)  # 每1%问题率扣2分
    else:
        compliance_score = 100

    # ── 命名规范 ──
    char_count = sum(
        len(cat_data.get("instances", []))
        for cat_data in assets.get("character", {}).values()
        if isinstance(cat_data, dict)
    )
    naming_target_count = max(char_count + assets.get("builds", {}).get("count", 0), 1)
    naming_violation_pct = len(naming_violations) / naming_target_count * 100
    naming_score = max(0, 100 - naming_violation_pct * 5)

    # 加权总分
    total = (
        coverage_score * 0.30
        + avg * 0.30
        + compliance_score * 0.25
        + naming_score * 0.15
    )

    health = round(total, 1)

    # 评级
    if health >= 90:
        grade = "A"
    elif health >= 80:
        grade = "B"
    elif health >= 60:
        grade = "C"
    elif health >= 40:
        grade = "D"
    else:
        grade = "F"

    return {
        "overall": health,
        "grade": grade,
        "dimensions": {
            "coverage": {"score": round(coverage_score, 1), "weight": 0.30, "label": "资产覆盖率"},
            "completeness": {"score": round(avg, 1), "weight": 0.30, "label": "平均完整度"},
            "compliance": {"score": round(compliance_score, 1), "weight": 0.25, "label": "合规评分"},
            "naming": {"score": round(naming_score, 1), "weight": 0.15, "label": "命名规范"},
        },
        "breakdown": {
            "categories": sorted(present),
            "missing_categories": sorted(expected_categories - set(present)),
            "total_assets": total_assets,
            "total_issues": len(issues),
            "naming_violations": len(naming_violations),
        },
    }
