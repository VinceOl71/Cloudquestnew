"""Writes the eight level scenes and the build order.

    python3 -I Tools/LevelBuilder/build.py            # every level
    python3 -I Tools/LevelBuilder/build.py --only 1-1 # one level

Scenes go to Assets/Levels/Level <w>-<l>.unity. File IDs come from each
object's name and place in the scene, so rebuilding an unchanged level gives
the same file.
"""
import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import scene as sc  # noqa: E402
import template  # noqa: E402
import unity_ids  # noqa: E402
from levels import kit, world1, world2, world3, world4  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
LEVEL_DIR = ROOT / "Assets/Levels"
BUILD_SETTINGS = ROOT / "ProjectSettings/EditorBuildSettings.asset"

LEVELS = [
    ("Level 1-1", world1.level_1_1),
    ("Level 1-2", world1.level_1_2),
    ("Level 2-1", world2.level_2_1),
    ("Level 2-2", world2.level_2_2),
    ("Level 3-1", world3.level_3_1),
    ("Level 3-2", world3.level_3_2),
    ("Level 4-1", world4.level_4_1),
    ("Level 4-2", world4.level_4_2),
]
PREFAB_DIR = ROOT / "Assets/Prefabs/Level Pieces"

# Each prefab is a level piece at the origin, with nothing outside it filled in:
# drag it into a level and set the one or two references its tooltip asks for.
PREFABS = {
    "Sign": lambda s: kit.sign(s, 0, 0, "LABEL", "A message said when the player walks up."),
    "Gate": lambda s: kit.gate(s, 0, 0),
    "Soil Hole": lambda s: kit.soil_hole(s, -3.0, 3.0, 0),
    "Planting Spot": lambda s: kit.planting_spot(s, 0, 0),
    "Sun": lambda s: kit.sun(s, 0, 0),
    "Raft": lambda s: kit.raft(s, 0, 0),
    "Wind Area": lambda s: kit.wind_area(s, -5.0, 5.0, -1.5, 1.5),
    "Checkpoint": lambda s: kit.checkpoint(s, 0, 0),
    "Goal Flag": lambda s: kit.goal_flag(s, 0, 0, name="Goal Flag"),
    "Water": lambda s: kit.water_body(s, -2.0, 2.0, -1.5, 0, evaporation=0.05, flood_depth=2.5),
}


def make(name):
    """(scene text, LevelFacts) for the level called `name`."""
    build = dict(LEVELS)[name]
    s = sc.Scene(name, template.settings_docs())
    facts = build(s)
    return s.text(), facts


def scene_path(name):
    return LEVEL_DIR / (name + ".unity")


def scene_guid(name):
    meta = Path(str(scene_path(name)) + ".meta")
    if meta.exists():
        for line in meta.read_text().splitlines():
            if line.startswith("guid: "):
                return line[6:].strip()
    return unity_ids.new_guid("Assets/Levels/%s.unity" % name)


def write_scene(name):
    text, _ = make(name)
    path = scene_path(name)
    path.write_text(text)
    meta = Path(str(path) + ".meta")
    if not meta.exists():
        meta.write_text("fileFormatVersion: 2\nguid: %s\nDefaultImporter:\n  externalObjects: {}\n"
                        "  userData: \n  assetBundleName: \n  assetBundleVariant: \n" % scene_guid(name))
    return path


def make_prefab(name):
    s = sc.Scene("Prefab " + name, [])
    PREFABS[name](s)
    return s.prefab_text()


def write_prefab(name):
    PREFAB_DIR.mkdir(parents=True, exist_ok=True)
    folder_meta = Path(str(PREFAB_DIR) + ".meta")
    if not folder_meta.exists():
        folder_meta.write_text("fileFormatVersion: 2\nguid: %s\nfolderAsset: yes\nDefaultImporter:\n"
                               "  externalObjects: {}\n  userData: \n  assetBundleName: \n  assetBundleVariant: \n"
                               % unity_ids.new_guid("Assets/Prefabs/Level Pieces"))
    path = PREFAB_DIR / (name + ".prefab")
    path.write_text(make_prefab(name))
    meta = Path(str(path) + ".meta")
    if not meta.exists():
        meta.write_text("fileFormatVersion: 2\nguid: %s\nPrefabImporter:\n  externalObjects: {}\n  userData: \n"
                        "  assetBundleName: \n  assetBundleVariant: \n"
                        % unity_ids.new_guid("Assets/Prefabs/Level Pieces/%s.prefab" % name))
    return path


def build_settings_text(names):
    head = ("%YAML 1.1\n%TAG !u! tag:unity3d.com,2011:\n--- !u!1045 &1\nEditorBuildSettings:\n"
            "  m_ObjectHideFlags: 0\n  serializedVersion: 2\n  m_Scenes:\n")
    scenes = "".join("  - enabled: 1\n    path: Assets/Levels/%s.unity\n    guid: %s\n" % (n, scene_guid(n))
                     for n in names)
    return head + scenes


def write_build_settings(names):
    text = BUILD_SETTINGS.read_text()
    start = text.index("  m_Scenes:\n")
    end = text.index("  m_configObjects:") if "  m_configObjects:" in text else len(text)
    new = build_settings_text(names)
    text = text[:start] + new[new.index("  m_Scenes:\n"):] + text[end:]
    BUILD_SETTINGS.write_text(text)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--only", help="build one level, e.g. 1-1")
    args = parser.parse_args(argv)
    names = [n for n, _ in LEVELS]
    for name in names:
        if args.only and name != "Level " + args.only:
            continue
        print("wrote", write_scene(name).relative_to(ROOT))
    write_build_settings(names)
    print("build order:", ", ".join(names))
    if not args.only:
        for name in PREFABS:
            print("wrote", write_prefab(name).relative_to(ROOT))


if __name__ == "__main__":
    main()
