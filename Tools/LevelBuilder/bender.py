"""The cloud-bending pose sheet and the prefab the game loads.

    python3 -I Tools/LevelBuilder/bender.py

Writes Assets/Sprites/Player/Warrior Bending.png (made from the drive
folder's warrior and wind effect) and Assets/Resources/Cloud Bender.prefab.
It never touches a level, so it is safe to rerun after editing levels in
Unity. It does overwrite settings changed on the prefab itself.
"""
import re
import sys
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
import assets  # noqa: E402
import scene as sc  # noqa: E402
import unity_ids  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
WARRIOR_PNG = assets.DRIVE / "GandalfHardcore FREE Warrior/GandalfHardcore Warrior.png"
SWIRL_PNG = (assets.DRIVE / "GandalfHardcore character effects/GandalfHardcore character effects"
             / "Character effects curved blue.png")
SHEET_PNG = ROOT / "Assets/Sprites/Player/Warrior Bending.png"
PREFAB = ROOT / "Assets/Resources/Cloud Bender.prefab"

W, H = 80, 64                      # one cell, the same as the warrior's sheet
PIVOT = (0.515625, 0.359375)       # the warrior's pivot, so the poses land where he stands
PPU = 67
BELT_RED = (81, 37, 31)
OUTLINE = (19, 19, 28, 255)
RUN_ROW, SWING_ROW = 1, 14
RAISE_FRAME, THRUST_FRAME = 1, 4   # of the sword swing

# where his hand is in a cell, in pixels from the top-left
RAISED_HAND, THRUST_HAND, AIR_HAND = (54, 22), (30, 42), (40, 15)


def _cell(sheet, row, column):
    return sheet[row * H:(row + 1) * H, column * W:(column + 1) * W].copy()


def raise_pose(sheet):
    """The top of the sword swing with the sword painted out: one arm up, open hand."""
    f = _cell(sheet, SWING_ROW, RAISE_FRAME)
    f[:22, 50:] = 0                # blade and hilt
    f[22, 49:] = 0
    f[22, 53:56] = OUTLINE         # close the top of the fist
    f[23:25, 57:] = 0
    return f


def thrust_pose(sheet):
    """The strike with the sword and its white arc painted out: arm out in front."""
    f = _cell(sheet, SWING_ROW, THRUST_FRAME)
    f[:18] = 0                     # the arc over his head
    f[:, :29] = 0                  # the arc and the blade
    f[:40, 29:32] = 0
    f[:40, 32][(f[:40, 32, :3] >= (174, 161, 188)).all(-1)] = 0
    f[44:, 29:32] = 0              # the hilt under the fist
    f[40:44, 29] = OUTLINE         # close the front of the fist
    f[40, 29] = f[43, 29] = 0
    return f


def _belt(cell):
    ys, xs = np.nonzero((cell[..., :3] == BELT_RED).all(-1) & (cell[..., 3] > 0))
    row = ys.max()
    return int(row), int(xs[ys == row].max())


HIP = 6      # rows below the belt where the run's own swinging hands end


def on_legs(pose, legs):
    """The pose down to the hips on another frame's legs, lined up at the belt."""
    (py, px), (ly, lx) = _belt(pose), _belt(legs)
    out = np.zeros_like(legs)
    ys, xs = np.nonzero(pose[:py + HIP + 1, :, 3])
    out[ys + ly - py, xs + lx - px] = pose[ys, xs]
    out[ly + HIP + 1:] = legs[ly + HIP + 1:]
    return out


def make_sheet():
    warrior = np.asarray(Image.open(WARRIOR_PNG).convert("RGBA"))
    swirl = np.asarray(Image.open(SWIRL_PNG).convert("RGBA"))
    up, out = raise_pose(warrior), thrust_pose(warrior)

    sheet = np.zeros((4 * H, 8 * W, 4), np.uint8)
    for c, pose in enumerate((up, out)):
        sheet[:H, c * W:(c + 1) * W] = pose
    for c in range(8):
        legs = _cell(warrior, RUN_ROW, c)
        sheet[H:2 * H, c * W:(c + 1) * W] = on_legs(up, legs)
        sheet[2 * H:3 * H, c * W:(c + 1) * W] = on_legs(out, legs)
    sheet[3 * H:, :5 * W] = swirl
    return Image.fromarray(sheet, "RGBA")


def _defs():
    names = [("Bend_Raise", 0, 0), ("Bend_Thrust", 0, 1)]
    names += [("Bend_Run_Raise_%d" % c, 1, c) for c in range(8)]
    names += [("Bend_Run_Thrust_%d" % c, 2, c) for c in range(8)]
    names += [("Bend_Swirl_%d" % c, 3, c) for c in range(5)]
    return tuple(assets.SpriteDef(n, c * W, r * H, W, H, PIVOT) for n, r, c in names)


TEXTURE = assets.Texture(SHEET_PNG, PPU, _defs())


def sprites():
    guid = assets.texture_guid(SHEET_PNG)
    return {d.name: assets.SpriteRef(SHEET_PNG, d.name, guid, assets.sprite_internal_id(SHEET_PNG, d.name),
                                     PPU, W, H, PIVOT) for d in TEXTURE.sprites}


def warrior_frames(kind, count):
    """References to the warrior's own frames, as sliced in Unity."""
    meta = Path(str(WARRIOR_PNG) + ".meta").read_text()
    guid = re.search(r"^guid: (\w+)", meta, re.M).group(1)
    ids = {n: int(i) for i, n in re.findall(r"      213: (-?\d+)\n    second: (.*)", meta)}
    return [sc.Raw("{fileID: %d, guid: %s, type: 3}" % (ids["Warrior_%s_%d" % (kind, i)], guid))
            for i in range(count)]


def _hand(pixel):
    """A hand's place in the art, in the warrior's own units from his pivot."""
    x, y = pixel
    return sc.Vec2(round((x + 0.5 - PIVOT[0] * W) / PPU, 4), round((H - y - 0.5 - PIVOT[1] * H) / PPU, 4))


def prefab_text():
    mine = {n: sc.Raw(r.yaml()) for n, r in sprites().items()}
    s = sc.Scene("Prefab Cloud Bender", [])
    s.add_object("Cloud Bender", components=[sc.behaviour("CloudBender", [
        ("standing", [mine["Bend_Raise"], mine["Bend_Thrust"]]),
        ("runLegs", warrior_frames("Run", 8)),
        ("runRaise", [mine["Bend_Run_Raise_%d" % i] for i in range(8)]),
        ("runThrust", [mine["Bend_Run_Thrust_%d" % i] for i in range(8)]),
        ("airborne", warrior_frames("Fall", 4)),
        ("raisedHand", _hand(RAISED_HAND)),
        ("thrustHand", _hand(THRUST_HAND)),
        ("airHand", _hand(AIR_HAND)),
        ("swirl", [mine["Bend_Swirl_%d" % i] for i in range(5)]),
        ("strength", 1),
    ])])
    return s.prefab_text()


def _meta(path, importer):
    meta = Path(str(path) + ".meta")
    if not meta.exists():
        meta.write_text("fileFormatVersion: 2\nguid: %s\n%s:\n  externalObjects: {}\n  userData: \n"
                        "  assetBundleName: \n  assetBundleVariant: \n"
                        % (unity_ids.new_guid(assets.relative(path)), importer))


def main():
    for folder in (SHEET_PNG.parent, PREFAB.parent):
        folder.mkdir(parents=True, exist_ok=True)
        assets.write_folder_meta(folder)
    make_sheet().save(SHEET_PNG)
    meta = Path(str(SHEET_PNG) + ".meta")
    if not meta.exists():
        template = Path(str(assets.PLATFORMER / "sun.png") + ".meta").read_text()
        meta.write_text(re.sub(r"^guid: \w+", "guid: " + unity_ids.new_guid(assets.relative(SHEET_PNG)),
                               template, count=1, flags=re.M))
    assets.write_texture_meta(TEXTURE)
    PREFAB.write_text(prefab_text())
    _meta(PREFAB, "PrefabImporter")
    print("wrote", assets.relative(SHEET_PNG), "and", assets.relative(PREFAB))


if __name__ == "__main__":
    main()
