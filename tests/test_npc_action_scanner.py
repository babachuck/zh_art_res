import tempfile
import unittest
from pathlib import Path

from scanner.npc_action_scanner import BUILD_ID_MAP, _extract_behaviour_seqs, scan_npc_actions


SCRIPT_GUID = "152e90e6280b4b22a4bb9972c7ea94b8"


def behaviour_prefab(steps: str) -> str:
    return f"""--- !u!114 &1
MonoBehaviour:
  m_Script: {{fileID: 11500000, guid: {SCRIPT_GUID}, type: 3}}
  isWork: 1
  isLoop: 1
  behaviourList:
{steps}
--- !u!1 &2
GameObject:
  m_Name: MustNotBecomeAnAction
"""


class NpcActionParsingTests(unittest.TestCase):
    def test_build_ids_use_authoritative_canonical_keys(self):
        self.assertEqual(BUILD_ID_MAP["101100005"], "plaza")
        self.assertEqual(BUILD_ID_MAP["101200003"], "iron_ore_plant")
        self.assertEqual(BUILD_ID_MAP["101200021"], "iron_ore_plant")

    def test_blank_move_name_does_not_consume_next_line(self):
        yaml_content = behaviour_prefab(
            """  - moveAniName:
    aniName: stir
    isLoopAni: 1
    extraModelDatas:
    - extraModelId: 8200008
      aniName:
    chatBubbleDatas:
    - content: hello"""
        )

        result = _extract_behaviour_seqs(yaml_content)

        self.assertEqual(
            result,
            [
                {
                    "isWork": True,
                    "isLoop": True,
                    "steps": [
                        {
                            "moveAniName": "",
                            "aniName": "stir",
                            "isLoopAni": True,
                            "extraModels": ["ID:8200008"],
                        }
                    ],
                }
            ],
        )

    def test_scanned_sequence_keeps_source_prefab_and_build_id(self):
        with tempfile.TemporaryDirectory() as tmp:
            city_root = Path(tmp)
            build_dir = city_root / "build"
            build_dir.mkdir()
            source = build_dir / "厨房_101100001.prefab"
            source.write_text(
                behaviour_prefab(
                    """  - moveAniName: moving02
    aniName: commonac
    isLoopAni: 0
    extraModelDatas: []"""
                ),
                encoding="utf-8",
            )

            result = scan_npc_actions(city_root, {"dining_hall": "食堂"})

        sequence = result["dining_hall"][0]
        self.assertEqual(sequence["source_prefab"], "厨房_101100001.prefab")
        self.assertEqual(sequence["build_id"], "101100001")


if __name__ == "__main__":
    unittest.main()
