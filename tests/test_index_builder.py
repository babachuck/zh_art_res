import tempfile
import unittest
from pathlib import Path

import openpyxl

from scanner.index_builder import load_cn_name_index


class ResourcePathIndexTests(unittest.TestCase):
    def test_blank_group_separator_does_not_truncate_remaining_rows(self):
        with tempfile.TemporaryDirectory() as tmp:
            workbook_path = Path(tmp) / "resourcePath.xlsx"
            workbook = openpyxl.Workbook()
            sheet = workbook.active
            sheet.cell(1, 1, "BEGIN")
            sheet.cell(2, 2, 9000001)
            sheet.cell(2, 3, "Character/Prefab/hero/hero_alpha_01_show.prefab")
            sheet.cell(2, 4, "阿尔法")
            sheet.cell(4, 2, 8000001)
            sheet.cell(4, 3, "Scenes/Prefab/build/build_city_clinic_lv03.prefab")
            sheet.cell(4, 4, "诊疗室")
            workbook.save(workbook_path)
            workbook.close()

            names, prefab_paths = load_cn_name_index(str(workbook_path))

        self.assertEqual(names["hero_alpha_01"], "阿尔法")
        self.assertEqual(names["clinic"], "诊疗室")
        self.assertEqual(
            prefab_paths["clinic"],
            ["Scenes/Prefab/build/build_city_clinic_lv03.prefab"],
        )


if __name__ == "__main__":
    unittest.main()
