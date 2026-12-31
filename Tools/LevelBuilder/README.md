# Level builder

Writes the game's level scenes (`Assets/Levels/Level 1-1.unity` …) as Unity
text files, checks them, and draws a preview of each. It runs outside Unity,
with Python 3, PyYAML, Pillow, NumPy and pytest.

```
python3 -I Tools/LevelBuilder/assets.py            # slice the drive folder's art, write the terrain tiles
python3 -I Tools/LevelBuilder/build.py             # write every level and the build order
python3 -I Tools/LevelBuilder/build.py --only 1-1  # write one level
python3 -I Tools/LevelBuilder/clouds.py            # remake the cloud art
python3 -I Tools/LevelBuilder/render.py "Level 1-1"   # previews/Level 1-1.png
python3 -m pytest Tools/LevelBuilder -q            # check the scenes
```

## What is where

| File | What it does |
| --- | --- |
| `assets.py` | Slices the drive folder's tiles, props and backgrounds; writes their `.meta` files, the Tile assets in `Assets/Tiles/Terrain`, and two images made from drive pixels in `Assets/Sprites/Level Pieces` (the signpost and the grey stone block). |
| `levels/kit.py` | The parts every level uses: camera, background, player, level controller, exit flag, signs, cloud spots, props, terrain, and the level pieces (gate, rock, soil hole, riverbank soil, planting spot, water, sun, raft, wind, checkpoint, storm track). |
| `levels/world1.py` … `world4.py` | One function per level, two per world. Each lays out its terrain in world units and returns the obstacles the checks test. |
| `build.py` | Writes the eight scenes, the build order, and the level pieces as prefabs in `Assets/Prefabs/Level Pieces`. |
| `bender.py` | Writes the warrior's cloud-bending poses (`Assets/Sprites/Player/Warrior Bending.png`) and the prefab the game loads (`Assets/Resources/Cloud Bender.prefab`). Never touches a level; does reset the prefab's own settings. |
| `clouds.py` | Makes the five clouds and the lightning bolt in `Assets/Sprites/Clouds` from the drive pack's `cloud1` to `cloud6` (cirrus and lightning are drawn). Never touches a level or the Cloud prefab. |
| `terrain.py` | Turns blocks, thin platforms and water into tiles, picking edge and corner tiles from the neighbours. |
| `scene.py` | Writes Unity's scene YAML. |
| `template.py` | Copies the camera, light and player from `template/Level1.unity` (the old first level). |
| `unity_scene.py` | Reads a scene file back for the checks and the previews. |
| `cloud_geometry.py` | Where a cloud's deck ends up on its spot, ported from `Cloud.cs`. |
| `render.py` | Draws previews into `previews/`. |
| `test_levels.py` | The checks: references resolve, one player, flag and level controller, each obstacle needs its cloud, falls respawn, 2–3 screens wide, labels in view, and one check per level for what it teaches (the plateau gate, soil from the rock, the riverbank reset, the water-cycle checklist, the lake and raft, the storm signals). |
| `test_bender.py` | Checks the poses line up with the warrior, no sword is left in them, and the prefab is complete. |
| `test_clouds.py` | Checks the cloud art has hard pixels, imports crisp at the terrain's scale, keeps its ids, shows against pale skies, and is under the player's feet all along the deck. |
| `test_assets.py` | Checks the drive art is sliced on the 16 px grid and imported crisp. |

## Editing a level

**From now on, edit the levels in Unity.** The eight scenes and the ten
prefabs were written by this builder because Unity could not run where they
were made. Rerunning `build.py` overwrites every scene and prefab, and any
change made in Unity's editor is lost. Use the builder again only if you
decide to make every change here instead.

To change a level in the builder: edit its function in `levels/`, run
`build.py`, then the tests and a preview.

The terrain is painted on Tilemaps (`Grid` > `Terrain`, `Water`), so you can
repaint it in Unity with the Tile Palette, using the tiles in
`Assets/Tiles/Terrain`. `TerrainColliders` rebuilds the terrain's collider
when the level starts. The level pieces in `Assets/Prefabs/Level Pieces` can
be dragged into any level; set the one or two fields each needs (for example
a gate's sign, or a soil hole's rock).

The previews show the whole level at once. In the game the background
follows the camera, so a preview's background changes at each screen edge.

Units: one tile is 0.5 world units, so every terrain edge sits on a multiple
of 0.5. The camera rests at y = 0 and shows 4 units above and below. Most
levels put the ground at y = −2.

The jump limits in `test_levels.py` come from `PlayerMovement`, stepped at
Unity's 0.02 s physics rate: the feet rise 2.45 units, 4.5 from a cirrus, and
a running jump clears about 5.4 units edge to edge. The checks ask a level to
need at most 2.2 (4.2 on a cirrus) and treat 2.7 high or 6.0 wide as
impassable without a cloud.
