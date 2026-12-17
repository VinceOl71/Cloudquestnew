# Level builder

Writes the game's level scenes (`Assets/Levels/Level 1-1.unity` …) as Unity
text files, checks them, and draws a preview of each. It runs outside Unity,
with Python 3, PyYAML, Pillow, NumPy and pytest.

```
python3 -I Tools/LevelBuilder/assets.py            # slice the drive folder's art, write the terrain tiles
python3 -I Tools/LevelBuilder/build.py             # write every level and the build order
python3 -I Tools/LevelBuilder/build.py --only 1-1  # write one level
python3 -I Tools/LevelBuilder/render.py "Level 1-1"   # previews/Level 1-1.png
python3 -m pytest Tools/LevelBuilder -q            # check the scenes
```

## What is where

| File | What it does |
| --- | --- |
| `assets.py` | Slices the drive folder's tiles, props and backgrounds; writes their `.meta` files and the Tile assets in `Assets/Tiles/Terrain`. |
| `levels/kit.py` | The parts every level uses: camera, background, player, level controller, exit flag, signs, cloud spots, props, terrain. |
| `levels/world1.py` … | One function per level. Each lays out its terrain in world units and returns the obstacles the checks test. |
| `terrain.py` | Turns blocks, thin platforms and water into tiles, picking edge and corner tiles from the neighbours. |
| `scene.py` | Writes Unity's scene YAML. |
| `template.py` | Copies the camera, light and player from `template/Level1.unity` (the old first level). |
| `unity_scene.py` | Reads a scene file back for the checks and the previews. |
| `cloud_geometry.py` | Where a cloud's deck ends up on its spot, ported from `Cloud.cs`. |
| `render.py` | Draws previews into `previews/`. |
| `test_levels.py` | The checks: references resolve, one player, flag and level controller, each obstacle needs its cloud, falls respawn, 2–3 screens wide. |

## Editing a level

Change its function in `levels/`, run `build.py`, then the tests and a preview.
A level edited in Unity's editor is overwritten the next time `build.py`
writes it: either keep editing in Unity from then on, or make the change in
the builder.

Units: one tile is 0.5 world units, so every terrain edge sits on a multiple
of 0.5. The camera rests at y = 0 and shows 4 units above and below. Most
levels put the ground at y = −2.

The jump limits in `test_levels.py` come from `PlayerMovement`, stepped at
Unity's 0.02 s physics rate: the feet rise 2.45 units, 4.5 from a cirrus, and
a running jump clears about 5.4 units edge to edge. The checks ask a level to
need at most 2.2 (4.2 on a cirrus) and treat 2.7 high or 6.0 wide as
impassable without a cloud.
