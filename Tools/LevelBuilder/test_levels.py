"""Checks every generated level: references resolve, the parts are there, and
each obstacle can only be passed with the cloud it teaches.

Geometry is read back from the scene files, not taken from the builder, so a
builder bug cannot hide behind its own numbers. The builder only says which
obstacle uses which cloud spot (LevelFacts).
"""
import re
from pathlib import Path

import pytest

import build
import cloud_geometry
import unity_scene

ROOT = Path(__file__).resolve().parents[2]
TEMPLATE = Path(__file__).resolve().parent / "template/Level1.unity"
BUILTIN_GUIDS = {"0000000000000000e000000000000000", "0000000000000000f000000000000000"}

# From PlayerMovement (jumpForce 10, gravity scale 2, falls 1.6x faster, speed 5,
# coyote time 0.1 s), stepped at Unity's 0.02 s: the feet rise 2.45 at most,
# 4.5 from a cirrus (boost 1.35), and a running jump clears a gap of 4.9
# edge to edge, 5.4 when jumping late off a ledge. The limits keep a margin.
REACH = 2.2                 # what a level may ask of one jump
CIRRUS_REACH = 4.2
TOO_TALL = 2.7              # taller than this cannot be jumped
TOO_WIDE = 6.0              # wider than this cannot be jumped across

# standable clouds that form on each spot kind (CloudScience.CanFormAt): low, high
OTHER_CLOUDS = {0: ("Cumulus", "Stratus"), 1: ("Cirrus",)}

LEVEL_NAMES = [name for name, _ in build.LEVELS]


@pytest.fixture(scope="module")
def guid_index():
    return unity_scene.guid_index(ROOT)


@pytest.fixture(scope="module")
def template_guids():
    return set(re.findall(r"guid: (\w{32})", TEMPLATE.read_text()))


def load(name):
    return unity_scene.SceneFile(ROOT / "Assets/Levels" / (name + ".unity"))


@pytest.mark.parametrize("name", LEVEL_NAMES)
def test_scene_file_is_up_to_date(name):
    text, _ = build.make(name)
    assert (ROOT / "Assets/Levels" / (name + ".unity")).read_text() == text, "run build.py"


@pytest.mark.parametrize("name", LEVEL_NAMES)
def test_all_references_resolve(name, guid_index, template_guids):
    scene = load(name)
    for file_id, guid in scene.references():
        if guid is None:
            assert file_id == 0 or file_id in scene.docs, "dangling local fileID %d" % file_id
            continue
        if guid in BUILTIN_GUIDS:
            continue
        if guid not in guid_index:
            assert guid in template_guids, "unknown guid %s" % guid   # package asset the old scene used too
            continue
        assert unity_scene.asset_has_file_id(guid_index[guid], file_id), \
            "%s has no fileID %d" % (guid_index[guid], file_id)


@pytest.mark.parametrize("name", LEVEL_NAMES)
def test_scripts_exist(name, guid_index, template_guids):
    scripts = {p.read_text().split("guid: ")[1][:32] for p in (ROOT / "Assets/Scripts").glob("*.cs.meta")}
    for guid in load(name).script_guids():
        assert guid in scripts or guid in template_guids, guid


@pytest.mark.parametrize("name", LEVEL_NAMES)
def test_level_has_one_player_exit_and_progress(name):
    scene = load(name)
    assert len(scene.behaviours("PlayerMovement")) == 1
    assert len(scene.behaviours("LevelExit")) == 1
    progress = scene.behaviours("LevelProgress")
    assert len(progress) == 1
    world, level = name.split(" ")[1].split("-")
    assert (progress[0].field("world"), progress[0].field("level")) == (int(world), int(level))


@pytest.mark.parametrize("name", LEVEL_NAMES)
def test_obstacles_need_their_cloud(name):
    scene = load(name)
    _, facts = build.make(name)
    ground = scene.ground()
    for ob in facts.obstacles:
        spot = scene.spot(ob.spot)
        approach = ground.top_at(ob.approach_x)
        assert approach is not None, ob.name
        if ob.kind == "height":
            top = max(t for t in (ground.top_at(x) for x in frange(ob.x0, ob.x1)) if t is not None)
            assert top - approach > TOO_TALL, "%s: %.2f is low enough to jump" % (ob.name, top - approach)
            first = "Cumulus" if ob.cloud == "Cumulonimbus" else ob.cloud
            step = cloud_geometry.deck_top(first, spot.y)
            assert step - approach <= REACH, "%s: the cloud is out of reach (%.2f)" % (ob.name, step - approach)
            lift = cloud_geometry.deck_top(ob.cloud, spot.y)
            reach = CIRRUS_REACH if ob.cloud == "Cirrus" else REACH
            assert top - lift <= reach, "%s: %.2f from the cloud to the top" % (ob.name, top - lift)
            # the cloud sits beside the obstacle, not out in the open
            deck_left, deck_right = cloud_geometry.deck_span(ob.cloud, spot.x, spot.width)
            gap_to_obstacle = max(ob.x0 - deck_right, deck_left - ob.x1, 0)
            assert gap_to_obstacle <= 2.0, "%s: cloud is %.2f away" % (ob.name, gap_to_obstacle)
        else:
            assert ob.x1 - ob.x0 > TOO_WIDE, "%s is narrow enough to jump" % ob.name
            for x in frange(ob.x0 + 0.1, ob.x1 - 0.1):
                assert ground.top_at(x) is None, "%s has ground at %.2f" % (ob.name, x)
            left, right = ground.top_at(ob.x0 - 0.25), ground.top_at(ob.x1 + 0.25)
            assert left is not None and right is not None, "%s needs ground on both sides" % ob.name
            deck = cloud_geometry.deck_top(ob.cloud, spot.y)
            deck_left, deck_right = cloud_geometry.deck_span(ob.cloud, spot.x, spot.width)
            assert deck_left <= ob.x0 + 1.0 and deck_right >= ob.x1 - 1.0, "%s: bridge too short" % ob.name
            assert -2.0 <= deck - left <= REACH and right - deck <= REACH, "%s: bridge height" % ob.name
            # another cloud on the same spot must not do as a stepping stone
            for other in OTHER_CLOUDS[spot.kind]:
                if other == ob.cloud:
                    continue
                o_left, o_right = cloud_geometry.deck_span(other, spot.x, spot.width)
                assert max(o_left - ob.x0, ob.x1 - o_right) > TOO_WIDE, \
                    "%s can be crossed on a %s" % (ob.name, other)


@pytest.mark.parametrize("name", LEVEL_NAMES)
def test_every_gap_has_a_fall_zone(name):
    scene = load(name)
    ground = scene.ground()
    left, right = scene.camera_edges()
    zone = scene.behaviours("FallZone")[0]
    below = zone.field("below")
    centre = zone.owner_position()[0]
    width = zone.field("width")
    assert centre - width / 2 <= left and centre + width / 2 >= right, "fall zone does not span the level"
    assert below >= ground.lowest_bottom() - 1.0, "fall zone is far under the terrain"
    for x in frange(left + 0.25, right - 0.25):
        for top in ground.tops_at(x):
            assert top > below + 0.1, "ground at x=%.2f (y=%.2f) is inside the fall zone" % (x, top)


@pytest.mark.parametrize("name", LEVEL_NAMES)
def test_level_fits_two_to_three_screens(name):
    left, right = load(name).camera_edges()
    assert 28.4 <= right - left <= 42.7


def frange(a, b, step=0.25):
    x = a
    while x <= b + 1e-9:
        yield x
        x += step
