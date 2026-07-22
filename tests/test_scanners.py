import tempfile
import unittest
import json
from pathlib import Path

from scanner.scanners import (
    _find_preview_image,
    _resolve_build_key,
    scan_experts,
    scan_npc_interactions,
    scan_prefabs,
)


class BuildingKeyTests(unittest.TestCase):
    def test_city_clinic_normalizes_to_clinic(self):
        self.assertEqual(_resolve_build_key("city_clinic"), "clinic")

    def test_asset_keys_normalize_to_authoritative_build_types(self):
        self.assertEqual(_resolve_build_key("energy_center"), "energy_center")
        self.assertEqual(_resolve_build_key("oil_factory"), "iron_ore_plant")
        self.assertEqual(_resolve_build_key("recreation_square"), "plaza")


class AuthoritativeFurnitureConfigTests(unittest.TestCase):
    def test_resource_path_config_points_to_existing_authoritative_workbook(self):
        config_path = Path(__file__).parents[1] / "config.json"
        config = json.loads(config_path.read_text(encoding="utf-8"))
        workbook = Path(config["paths"]["resource_path_xlsx"])

        self.assertEqual(workbook.parent.name, "Common")
        self.assertTrue(workbook.is_file())

    def test_food_hall_and_clinic_model_ids_match_authoritative_config(self):
        config_path = Path(__file__).parents[1] / "config.json"
        config = json.loads(config_path.read_text(encoding="utf-8"))
        registry = config["furniture_name_registry"]
        building_registry = config["building_registry"]
        simulation_keys = config["building_categories"]["simulation"]

        self.assertIn("energy_center", building_registry)
        self.assertNotIn("power_core", building_registry)
        self.assertIn("energy_center", simulation_keys)
        self.assertNotIn("power_core", simulation_keys)
        self.assertIn("iron_ore_plant", building_registry)
        self.assertNotIn("refinery", building_registry)
        self.assertIn("plaza", building_registry)
        self.assertNotIn("town_square", building_registry)
        self.assertIn("iron_ore_plant", simulation_keys)
        self.assertNotIn("refinery", simulation_keys)
        self.assertIn("plaza", simulation_keys)
        self.assertNotIn("town_square", simulation_keys)
        self.assertEqual(registry["dining_hall"]["001"], ["烹饪台", 2])
        self.assertEqual(registry["dining_hall"]["003"], ["餐桌", 4])
        self.assertNotIn("005", registry["dining_hall"])
        self.assertEqual(registry["clinic"]["001"], ["制药台", 2])
        self.assertEqual(registry["clinic"]["003"], ["诊疗舱", 4])
        self.assertNotIn("005", registry["clinic"])
        self.assertNotIn("014", registry["clinic"])
        self.assertNotIn("015", registry["clinic"])


class ExpertConfigTests(unittest.TestCase):
    def test_expert_registry_contains_requested_roles_and_buildings(self):
        config_path = Path(__file__).parents[1] / "config.json"
        config = json.loads(config_path.read_text(encoding="utf-8"))
        registry = config["expert_registry"]

        self.assertEqual(len(registry), 16)
        self.assertEqual(sum(item["expected_count"] for item in registry.values()), 63)
        self.assertEqual(registry["engineer"]["expected_count"], 3)
        self.assertEqual(registry["engineer"]["building_prefab"], "build_city_power_core")
        self.assertEqual(registry["guard"]["cn_name"], "仓库哨兵")
        self.assertEqual(registry["guard"]["building_prefab"], "build_city_supply_depot")


class ExpertScanningTests(unittest.TestCase):
    def test_experts_are_grouped_by_profession_with_expected_slots(self):
        registry = {
            "engineer": {
                "cn_name": "技术员",
                "expected_count": 3,
                "building_name": "能源中心",
                "building_prefab": "build_city_power_core",
            },
            "fishman": {
                "cn_name": "渔业专家",
                "expected_count": 4,
                "building_name": "鱼肉厂",
                "building_prefab": "build_city_fishery",
            },
        }
        with tempfile.TemporaryDirectory() as tmp:
            npc_root = Path(tmp)
            (npc_root / "expert_engineer_01_low.prefab").touch()
            (npc_root / "expert_engineer_03_low.prefab").touch()
            (npc_root / "expert_engineer_04_low.prefab").touch()
            (npc_root / "expert_engineer_1_low.prefab").touch()
            (npc_root / "expert_engineer_001_low.prefab").touch()
            (npc_root / "expert_unknown_01_low.prefab").touch()
            (npc_root / "expert_engineer_bad_low.prefab").touch()

            result = scan_experts(npc_root, registry)

        engineer = result["types"][0]
        fishman = result["types"][1]
        self.assertEqual(result["type_count"], 2)
        self.assertEqual(result["expected_total"], 7)
        self.assertEqual(result["found_total"], 2)
        self.assertEqual(engineer["profession"], "engineer")
        self.assertEqual(engineer["found_count"], 2)
        self.assertEqual([slot["found"] for slot in engineer["slots"]], [True, False, True])
        self.assertEqual(fishman["found_count"], 0)
        self.assertEqual(
            engineer["extra_files"],
            ["Character/Prefab/npc/expert_engineer_04_low.prefab"],
        )
        self.assertEqual(result["unregistered_files"], ["expert_unknown_01_low.prefab"])
        self.assertEqual(
            result["unexpected_files"],
            [
                "expert_engineer_001_low.prefab",
                "expert_engineer_1_low.prefab",
                "expert_engineer_bad_low.prefab",
            ],
        )


class NpcInteractionTests(unittest.TestCase):
    def test_known_building_key_uses_longest_prefix(self):
        with tempfile.TemporaryDirectory() as tmp:
            res_root = Path(tmp)
            target = res_root / "Character" / "Prefab" / "npcComponent"
            target.mkdir(parents=True)
            (target / "dining_hall_knife_l.prefab").write_text(
                "m_Controller: {fileID: 0}",
                encoding="utf-8",
            )
            (target / "fishery_fish_cube.prefab").write_text(
                "m_Controller: {fileID: 0}",
                encoding="utf-8",
            )

            result = scan_npc_interactions(
                target,
                {},
                {"dining_hall": "食堂", "fishery": "鱼肉厂"},
            )

        by_key = {item["build_key"]: item for item in result["interactions"]}
        self.assertEqual(
            [item["action_type"] for item in by_key["dining_hall"]["prefabs"]],
            ["knife_l"],
        )
        self.assertEqual(
            [item["action_type"] for item in by_key["fishery"]["prefabs"]],
            ["fish_cube"],
        )


class FurnitureScanningTests(unittest.TestCase):
    def test_building_prefabs_emit_canonical_keys(self):
        with tempfile.TemporaryDirectory() as tmp:
            res_root = Path(tmp)
            target = res_root / "Scenes" / "Prefab" / "build"
            target.mkdir(parents=True)
            (target / "build_city_oil_factory_lv03.prefab").touch()
            (target / "build_city_recreation_square_lv03.prefab").touch()

            result = scan_prefabs(
                res_root,
                {},
                {},
                {"iron_ore_plant": "石油厂", "plaza": "休闲广场"},
            )

        buildings = result["内城建筑"]
        self.assertEqual(
            [item["key_name"] for item in buildings["configured"]],
            ["iron_ore_plant", "plaza"],
        )
        self.assertEqual(buildings["unconfigured"], [])

    def test_non_furniture_prefab_is_reported_but_not_counted(self):
        with tempfile.TemporaryDirectory() as tmp:
            res_root = Path(tmp)
            target = res_root / "Scenes" / "Prefab" / "furniture" / "city_clinic_lv03"
            target.mkdir(parents=True)
            (target / "furniture_city_clinic_lv03_001.prefab").touch()
            (target / "build_city_clinic_lv03_003_02.prefab").touch()

            result = scan_prefabs(
                res_root,
                {},
                {"clinic": {"001": ["制药台", 1]}},
                {"clinic": "诊疗室"},
            )

        furniture = result["家具"]
        self.assertEqual(furniture["total"], 1)
        self.assertEqual(
            furniture["configured"][0]["name"],
            "furniture_city_clinic_lv03_001",
        )
        self.assertEqual(
            furniture["unexpected_prefabs"],
            ["Scenes/Prefab/furniture/city_clinic_lv03/build_city_clinic_lv03_003_02.prefab"],
        )


class PreviewLookupTests(unittest.TestCase):
    def test_preview_lookup_uses_explicit_res_root(self):
        with tempfile.TemporaryDirectory() as tmp:
            res_root = Path(tmp)
            preview = res_root / "Spine" / "hero" / "hero_test_01" / "hero_test_01.png"
            preview.parent.mkdir(parents=True)
            preview.touch()

            result = _find_preview_image("hero_test_01", res_root)

        self.assertEqual(result, "Spine/hero/hero_test_01/hero_test_01.png")


if __name__ == "__main__":
    unittest.main()
