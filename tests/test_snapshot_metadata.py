import os
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path

import scanner.main as scanner_main


class SnapshotMetadataTests(unittest.TestCase):
    def test_snapshot_validation_rejects_missing_required_sections(self):
        validate = getattr(scanner_main, "validate_snapshot", None)
        self.assertTrue(callable(validate))

        with self.assertRaisesRegex(ValueError, "metadata"):
            validate({
                "schema_version": 1,
                "scanner_version": "2.0.0",
                "scan_time": "2026-07-15T08:00:00+00:00",
                "assets": {},
                "building_key_aliases": {},
            })

    def test_snapshot_header_publishes_schema_and_building_aliases(self):
        build_header = getattr(scanner_main, "build_snapshot_header", None)
        self.assertTrue(callable(build_header))

        started_at = datetime(2026, 7, 15, 8, 0, tzinfo=timezone.utc)
        aliases = {"oil_factory": "iron_ore_plant"}
        header = build_header(
            {"version": "2.0.0"},
            Path("/project/Assets/Res"),
            started_at,
            aliases,
        )

        self.assertEqual(header["schema_version"], 1)
        self.assertEqual(header["scanner_version"], "2.0.0")
        self.assertEqual(header["building_key_aliases"], aliases)
        self.assertEqual(header["scan_time"], started_at.isoformat())
        self.assertEqual(header["assets"], {})

    def test_metadata_marks_snapshot_stale_when_input_changes_during_scan(self):
        build_metadata = getattr(scanner_main, "build_snapshot_metadata", None)
        self.assertTrue(callable(build_metadata))

        started_at = datetime(2026, 7, 15, 8, 0, tzinfo=timezone.utc)
        generated_at = datetime(2026, 7, 15, 8, 10, tzinfo=timezone.utc)
        changed_at = datetime(2026, 7, 15, 8, 5, tzinfo=timezone.utc)

        with tempfile.TemporaryDirectory() as tmp:
            source = Path(tmp) / "asset.prefab"
            source.touch()
            os.utime(source, (changed_at.timestamp(), changed_at.timestamp()))

            metadata = build_metadata(
                {
                    "version": "2.0.0",
                    "display": {"snapshot_max_age_hours": 24},
                },
                {"res_root": Path(tmp), "missing": Path(tmp) / "missing"},
                started_at,
                generated_at,
            )

        self.assertTrue(metadata["stale_at_creation"])
        self.assertEqual(metadata["max_age_hours"], 24)
        self.assertTrue(metadata["inputs"]["res_root"]["exists"])
        self.assertFalse(metadata["inputs"]["missing"]["exists"])
        self.assertEqual(
            metadata["latest_input_mtime"],
            changed_at.isoformat(),
        )
        self.assertTrue(metadata["config_digest"].startswith("sha256:"))

    def test_config_declares_citysimulation_and_snapshot_age_policy(self):
        config = scanner_main.CONFIG

        self.assertTrue(Path(config["paths"]["citysim_root"]).is_dir())
        self.assertGreater(config["display"]["snapshot_max_age_hours"], 0)


if __name__ == "__main__":
    unittest.main()
