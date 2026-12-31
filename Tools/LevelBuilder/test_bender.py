"""Checks for the cloud-bending sheet and prefab written by bender.py."""
import re
import sys
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
import bender  # noqa: E402
import unity_scene  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
SWORD = {(174, 161, 188), (28, 26, 26)}      # colours only the sword and its arc use


def cells():
    sheet = np.asarray(Image.open(bender.SHEET_PNG).convert("RGBA"))
    warrior = [(r, c) for r, n in ((0, 2), (1, 8), (2, 8)) for c in range(n)]
    return {rc: sheet[rc[0] * 64:rc[0] * 64 + 64, rc[1] * 80:rc[1] * 80 + 80] for rc in warrior}


def test_no_sword_or_arc_left_in_the_poses():
    for rc, cell in cells().items():
        seen = {tuple(int(v) for v in p[:3]) for p in cell[cell[..., 3] > 0]}
        assert not seen & SWORD, rc
        xs = np.nonzero(cell[..., 3])[1]
        assert xs.min() > 20 and xs.max() < 62, "something is left floating beside him in %s" % (rc,)


def test_running_poses_keep_the_run_legs():
    run = np.asarray(Image.open(bender.WARRIOR_PNG).convert("RGBA"))[64:128]
    for (r, c), cell in cells().items():
        if r:
            legs = run[52:64, c * 80:c * 80 + 80]
            assert (cell[52:64] == legs).all(), (r, c)


def test_sheet_lines_up_with_the_warrior():
    index = unity_scene.guid_index(ROOT)
    warrior = Path(str(bender.WARRIOR_PNG) + ".meta").read_text()
    pivot = tuple(float(v) for v in re.search(r"name: Warrior_Idle_0\n.*?pivot: \{x: (\S+), y: (\S+)\}", warrior, re.S).groups())
    for ref in bender.sprites().values():
        path, (_, _, w, h), p, ppu, _ = unity_scene.sprite_info(ref.file_id, ref.guid, index)
        assert (w, h, ppu) == (80, 64, 67)
        assert tuple(p) == pivot


def test_prefab_is_complete_and_is_the_one_the_game_loads():
    index = unity_scene.guid_index(ROOT)
    name = re.search(r'PrefabName = "(.*?)"', (ROOT / "Assets/Scripts/CloudBender.cs").read_text()).group(1)
    prefab = unity_scene.SceneFile(ROOT / "Assets/Resources" / (name + ".prefab"))
    for file_id, guid in prefab.references():
        if guid is None:
            assert file_id == 0 or file_id in prefab.docs
        elif guid not in ("0000000000000000f000000000000000", "0000000000000000e000000000000000"):
            assert unity_scene.asset_has_file_id(index[guid], file_id), (file_id, guid)
    b = prefab.behaviours("CloudBender")[0]
    for field, count in (("standing", 2), ("runLegs", 8), ("runRaise", 8), ("runThrust", 8), ("airborne", 4), ("swirl", 5)):
        assert len(b.field(field)) == count, field
        assert all(ref["fileID"] for ref in b.field(field)), field
