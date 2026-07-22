"""版本化快照头与输入新鲜度元数据。"""

import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path


SNAPSHOT_SCHEMA_VERSION = 1


def build_snapshot_header(
    config: dict,
    res_root: Path,
    started_at: datetime,
    building_key_aliases: dict[str, str],
) -> dict:
    """创建扫描开始时即可确定的稳定快照字段。"""
    return {
        "schema_version": SNAPSHOT_SCHEMA_VERSION,
        "scanner_version": str(config.get("version", "")),
        "scan_time": started_at.isoformat(),
        "scan_time_human": started_at.strftime("%Y-%m-%d %H:%M:%S"),
        "version": str(config.get("version", "")),
        "root": str(res_root),
        "building_key_aliases": dict(building_key_aliases),
        "assets": {},
    }


def _latest_mtime(path: Path) -> float | None:
    if not path.exists():
        return None
    if path.is_file():
        return path.stat().st_mtime

    latest = None
    for candidate in path.rglob("*"):
        try:
            if not candidate.is_file():
                continue
            mtime = candidate.stat().st_mtime
        except OSError:
            continue
        latest = mtime if latest is None else max(latest, mtime)
    return latest if latest is not None else path.stat().st_mtime


def _iso_from_timestamp(timestamp: float | None, tz) -> str | None:
    if timestamp is None:
        return None
    return datetime.fromtimestamp(timestamp, tz=tz).isoformat()


def build_snapshot_metadata(
    config: dict,
    input_paths: dict[str, Path],
    started_at: datetime,
    generated_at: datetime | None = None,
) -> dict:
    """记录输入存在性、最新修改时间和配置摘要。"""
    generated_at = generated_at or datetime.now().astimezone()
    tz = started_at.tzinfo or generated_at.tzinfo or timezone.utc
    input_details = {}
    latest_timestamp = None

    for name, raw_path in input_paths.items():
        path = Path(raw_path)
        latest = _latest_mtime(path)
        input_details[name] = {
            "path": str(path),
            "exists": path.exists(),
            "latest_mtime": _iso_from_timestamp(latest, tz),
        }
        if latest is not None:
            latest_timestamp = (
                latest
                if latest_timestamp is None
                else max(latest_timestamp, latest)
            )

    config_json = json.dumps(
        config,
        ensure_ascii=False,
        sort_keys=True,
        separators=(",", ":"),
    )
    digest = hashlib.sha256(config_json.encode("utf-8")).hexdigest()[:16]

    return {
        "generated_at": generated_at.isoformat(),
        "config_digest": f"sha256:{digest}",
        "max_age_hours": config.get("display", {}).get(
            "snapshot_max_age_hours",
            24,
        ),
        "latest_input_mtime": _iso_from_timestamp(latest_timestamp, tz),
        "stale_at_creation": bool(
            latest_timestamp is not None
            and latest_timestamp > started_at.timestamp()
        ),
        "inputs": input_details,
    }


def validate_snapshot(snapshot: dict) -> dict:
    """在发布前验证前后端依赖的最小快照契约。"""
    required_types = {
        "schema_version": int,
        "scanner_version": str,
        "scan_time": str,
        "assets": dict,
        "building_key_aliases": dict,
        "metadata": dict,
    }
    problems = []
    for field, expected_type in required_types.items():
        if field not in snapshot:
            problems.append(f"缺少字段 {field}")
        elif not isinstance(snapshot[field], expected_type):
            problems.append(
                f"字段 {field} 应为 {expected_type.__name__}"
            )

    if snapshot.get("schema_version") != SNAPSHOT_SCHEMA_VERSION:
        problems.append(
            f"不支持的 schema_version: {snapshot.get('schema_version')}"
        )
    metadata = snapshot.get("metadata")
    if isinstance(metadata, dict) and not isinstance(metadata.get("inputs"), dict):
        problems.append("metadata.inputs 应为 dict")

    if problems:
        raise ValueError("快照结构校验失败: " + "; ".join(problems))
    return snapshot
