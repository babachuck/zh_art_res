import unittest

from scanner.incremental import count_assets


class IncrementalCountTests(unittest.TestCase):
    def test_fgui_count_uses_snapshot_count(self):
        snapshot = {
            "assets": {
                "fgui": {
                    "count": 2,
                    "modules": [{"name": "A"}, {"name": "B"}],
                }
            }
        }

        self.assertEqual(count_assets(snapshot)["FGUI"], 2)

    def test_expert_count_uses_found_total_and_defaults_to_zero(self):
        self.assertEqual(
            count_assets({"assets": {"experts": {"found_total": 5}}})["专家"],
            5,
        )
        self.assertEqual(count_assets({"assets": {}})["专家"], 0)


if __name__ == "__main__":
    unittest.main()
