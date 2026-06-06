"""Shared utilities for asset scanner."""

import re
from pathlib import Path
from collections import defaultdict

META_PATTERN = re.compile(r"\.meta$")


def is_meta(fname: str) -> bool:
    return META_PATTERN.search(fname) is not None


def real_file(path: Path) -> bool:
    return path.is_file() and not is_meta(path.name)


def file_ext(path: Path) -> str:
    return path.suffix.lower()


def file_size_mb(path: Path) -> float:
    return path.stat().st_size / (1024 * 1024)


def human_size(bytes_val: int) -> str:
    if bytes_val < 1024:
        return f"{bytes_val} B"
    elif bytes_val < 1024 * 1024:
        return f"{bytes_val / 1024:.1f} KB"
    else:
        return f"{bytes_val / (1024 * 1024):.2f} MB"


def scan_directory(root: Path) -> dict:
    """扫描指定目录的基本文件统计"""
    total = 0
    by_ext = defaultdict(int)
    for fpath in root.rglob("*"):
        if not real_file(fpath):
            continue
        total += 1
        by_ext[file_ext(fpath)] += 1
    return {"total": total, "by_extension": dict(by_ext)}


def _collect_issues(data) -> list:
    """递归收集所有 issues"""
    issues = []
    if isinstance(data, dict):
        if "issues" in data and isinstance(data["issues"], list):
            for iss in data["issues"]:
                if isinstance(iss, dict):
                    issues.append(iss)
        for v in data.values():
            issues.extend(_collect_issues(v))
    elif isinstance(data, list):
        for item in data:
            issues.extend(_collect_issues(item))
    return issues
