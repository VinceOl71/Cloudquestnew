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
from levels import world1  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
LEVEL_DIR = ROOT / "Assets/Levels"
BUILD_SETTINGS = ROOT / "ProjectSettings/EditorBuildSettings.asset"

LEVELS = [
    ("Level 1-1", world1.level_1_1),
]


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


if __name__ == "__main__":
    main()
