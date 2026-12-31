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
JUMP_RUN = 5.5              # how far before an obstacle a jump onto it can start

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
    left_edge, right_edge = scene.camera_edges()
    for ob in facts.obstacles:
        spot = scene.spot(ob.spot)
        assert left_edge <= ob.x0 < ob.x1 <= right_edge, "%s is outside the level" % ob.name
        assert ground.top_at(ob.approach_x) is not None, ob.name
        # the highest ground a running jump could start from
        approach = max(t for t in (ground.top_at(x) for x in frange(max(ob.x0 - JUMP_RUN, left_edge + 0.1),
                                                                     ob.x0 - 0.25))
                       if t is not None)
        if ob.kind in ("height", "rain"):
            top = max(t for t in (ground.top_at(x) for x in frange(ob.x0, ob.x1 - 0.01)) if t is not None)
            assert top - approach > TOO_TALL, "%s: %.2f is low enough to jump" % (ob.name, top - approach)
        if ob.kind == "height":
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
        elif ob.kind == "rain":
            left, right = cloud_geometry.rain_span(ob.cloud, spot.x, spot.width)
            assert left < ob.x1 and right > ob.x0, "%s: the rain misses it" % ob.name
            # no cloud on the same spot can be stood on to climb over instead
            for other in OTHER_CLOUDS[spot.kind]:
                deck = cloud_geometry.deck_top(other, spot.y)
                assert deck - approach > TOO_TALL, "%s: a %s on its spot is a step over it" % (ob.name, other)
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


# ----------------------------------------------------------------------------
# Level by level
# ----------------------------------------------------------------------------

EIGHT = ["Level %d-%d" % (w, l) for w in (1, 2, 3, 4) for l in (1, 2)]


def test_build_order():
    text = (ROOT / "ProjectSettings/EditorBuildSettings.asset").read_text()
    paths = re.findall(r"path: (.*)", text)
    assert paths == ["Assets/Levels/%s.unity" % n for n in EIGHT]
    assert LEVEL_NAMES == EIGHT
    for name in EIGHT:
        meta = (ROOT / "Assets/Levels" / (name + ".unity.meta")).read_text()
        guid = re.search(r"guid: (\w+)", meta).group(1)
        assert "path: Assets/Levels/%s.unity\n    guid: %s" % (name, guid) in text
    assert not list((ROOT / "Assets/Levels").glob("Level[0-9].unity")), "old prototype scenes are still there"


def test_plateau_gate_blocks_flag():
    scene = load("Level 1-2")
    gate = scene.behaviours("Gate")[0]
    barrier = scene.doc(gate.field("barrier"))
    assert barrier.class_id == 61 and barrier.data["m_Enabled"] and not barrier.data["m_IsTrigger"]
    l, b, r, top = scene.box_bounds(barrier)
    ground = scene.ground()
    floor = ground.top_at(l - 0.25)
    assert top - floor > TOO_TALL, "the gate can be jumped"
    flag_x, _ = scene.behaviours("LevelExit")[0].owner_position()
    assert flag_x > r, "the flag is not behind the gate"
    # nothing between the gate and the flag is reachable without passing the gate
    assert scene.spots_between(r, flag_x + 2) == [], "a cloud spot past the gate"
    # standing on the plateau opens it
    openers = [s for s in scene.behaviours("Sign") if s.field("opens").get("fileID") == gate.doc.file_id]
    assert len(openers) == 1
    sign = openers[0]
    assert sign.field("onlyWhenGrounded") == 1
    assert sign.field("message") == "You found the plateau! A plateau is high land with a flat top."
    sx, sy = sign.owner_position()
    w, h = sign.field("area")["x"], sign.field("area")["y"]
    plateau_top = ground.top_at(sx)
    feet = plateau_top + 0.6
    assert sy - h / 2 <= feet <= sy + h / 2, "the plateau sign's area misses a player standing there"
    for x in frange(sx - w / 2 + 0.25, sx + w / 2 - 0.25):
        assert ground.top_at(x) == plateau_top, "the sign's area is wider than the flat top"


def test_soil_hole_fills_from_the_rock():
    scene = load("Level 2-1")
    hole = scene.behaviours("SoilHole")[0]
    rock = scene.behaviours("ErodibleRock")[0]
    assert hole.field("source")["fileID"] == rock.doc.file_id
    assert rock.field("weatheringMessage") == "Weathering: rain wears down the rock."
    assert hole.field("erosionMessage") == "Erosion: rainwater carries the pieces away."
    assert hole.field("formationMessage") == "Soil formation."
    fill = scene.doc(hole.field("fill"))
    assert fill.data["m_Enabled"] == 0, "the hole starts open"
    l, b, r, top = scene.box_bounds(fill)
    ground = scene.ground()
    assert r - l > TOO_WIDE, "the hole can be jumped"
    for x in frange(l + 0.1, r - 0.1):
        assert ground.top_at(x) is None
    assert abs(top - ground.top_at(l - 0.25)) < 0.05 and abs(top - ground.top_at(r + 0.25)) < 0.05, \
        "the filled hole is not level with the ground"
    flag_x, _ = scene.behaviours("LevelExit")[0].owner_position()
    rock_x, _ = rock.owner_position()
    assert rock_x < l and flag_x > r


def test_rain_covers_rock_and_soil():
    scene = load("Level 2-2")
    spots = scene.behaviours("CloudSpot")
    assert len(spots) == 1, "one spot, so the rain cannot fall on the rock alone"
    x, y = spots[0].owner_position()
    left, right = cloud_geometry.rain_span("Nimbus", x, spots[0].field("width"))
    for piece in ("ErodibleRock", "LooseSoil"):
        b = scene.behaviours(piece)[0]
        l, _, r, _ = scene.collider_bounds(b.owner)
        assert left < r and right > l, "the rain misses the %s" % piece
    rock = scene.behaviours("ErodibleRock")[0]
    assert rock.field("wearDownWhileEroding") == 0, "a half-worn rock could be jumped before the soil washes"


def test_riverbank_soil_resets_on_respawn():
    scene = load("Level 2-2")
    soil = scene.behaviours("LooseSoil")[0]
    assert soil.field("resetWhenPlayerRespawns") == 1
    assert soil.field("washedMessage") == "No roots to hold it: the soil washed into the river."
    assert soil.field("heldMessage") == "The roots hold the soil."
    spots = scene.behaviours("PlantingSpot")
    assert len(spots) == 3
    assert sorted(r["fileID"] for r in soil.field("roots")) == sorted(s.doc.file_id for s in spots)
    for s in spots:
        assert s.field("ground")["fileID"] == soil.doc.file_id
        assert scene.doc(s.field("marker")).class_id == 212 and scene.doc(s.field("tree")).class_id == 212
    rock = scene.behaviours("ErodibleRock")[0]
    assert rock.field("resetWhenPlayerRespawns") == 1, "the rock must come back with the soil"
    # without the soil the river cannot be crossed
    ground = scene.ground(exclude={soil.owner})
    l, _, r, _ = scene.collider_bounds(soil.owner)
    assert r - l > TOO_WIDE
    for x in frange(l + 0.1, r - 0.1):
        assert ground.top_at(x) is None


@pytest.mark.parametrize("name,first,last", [("Level 3-1", 0, 1), ("Level 3-2", 2, 3)])
def test_world3_exit_needs_checklist(name, first, last):
    scene = load(name)
    tracker = scene.behaviours("WaterCycleTracker")
    assert len(tracker) == 1
    assert (tracker[0].field("firstStage"), tracker[0].field("lastStage")) == (first, last)
    assert scene.behaviours("LevelExit")[0].field("requires")["fileID"] == tracker[0].doc.file_id


def test_sun_and_vapor_feed_the_lake_spot():
    scene = load("Level 3-1")
    sun = scene.behaviours("Sun")[0]
    blocker = scene.doc(sun.field("blocker"))
    blocker_spot = scene.behaviour_on(blocker.data["m_GameObject"]["fileID"], "CloudSpot")
    assert blocker_spot.field("startsWithCloud") == 1 and blocker_spot.field("startingCloud") == 2   # stratus
    vapor = scene.behaviours("VaporTrail")[0]
    assert vapor.field("sun")["fileID"] == sun.doc.file_id
    tracker = scene.behaviours("WaterCycleTracker")[0]
    assert vapor.field("tracker")["fileID"] == tracker.doc.file_id
    assert vapor.field("forms") == 1
    ocean = scene.behaviours("WaterBody")[0]
    vx, vy = vapor.owner_position()
    ol, ob, orr, ot = scene.sprite_bounds(ocean.owner)
    assert ol <= vx <= orr and abs(vy - ot) < 0.6, "the vapor does not start on the ocean"
    _, facts = build.make("Level 3-1")
    target = scene.doc(vapor.field("target"))
    assert scene.docs[target.data["m_GameObject"]["fileID"]].data["m_Name"] == facts.obstacles[0].spot


def test_raft_reaches_ledge_only_when_lake_full():
    scene = load("Level 3-2")
    raft = scene.behaviours("Raft")[0]
    lake = unity_scene.Behaviour(scene, scene.doc(raft.field("water")))
    assert lake.doc.data["m_Script"]["guid"] == scene.script_guid("WaterBody")
    assert lake.field("evaporationRate") == 0
    assert lake.field("floodDepth") > lake.field("maxRise"), "the full lake would drown the player on the raft"
    _, lb, _, surface = scene.sprite_bounds(lake.owner)
    rl, rb, rr, rt = scene.collider_bounds(raft.owner)
    offset = rt - (surface - raft.field("floatOffset"))     # raft top above its pivot
    start_top = surface - raft.field("floatOffset") + offset
    full_top = start_top + lake.field("fullThreshold")
    ground = scene.ground(exclude={raft.owner})
    flag_x, _ = scene.behaviours("LevelExit")[0].owner_position()
    ledge = ground.top_at(flag_x)
    assert ledge - start_top > TOO_TALL, "the ledge can be reached before the lake fills"
    assert ledge - full_top <= REACH, "the ledge is out of reach from the raft on a full lake"
    outflow = scene.behaviours("LakeOutflow")[0]
    assert outflow.field("lake")["fileID"] == lake.doc.file_id
    assert scene.doc(outflow.field("river")).class_id == 212
    spot = scene.behaviours("CloudSpot")[0]
    assert spot.field("startsWithCloud") == 1 and spot.field("startingCloud") == 1     # cumulus
    sx, sy = spot.owner_position()
    left, right = cloud_geometry.rain_span("Stratus", sx, spot.field("width"))
    ll, _, lr, _ = scene.sprite_bounds(lake.owner)
    assert left < lr and right > ll, "drizzle from the stratus misses the lake"


def test_storm_stages_in_order():
    track = load("Level 4-1").behaviours("StormTrack")[0]
    starts, stages = track.field("stageStartX"), track.field("stages")
    assert stages == [0, 1, 2, 3]
    assert starts == sorted(starts) and len(set(starts)) == 4
    after = load("Level 4-2").behaviours("StormTrack")[0]
    assert after.field("stages") == [4]


def storm_roads(scene):
    """(inland flag x, hill (left, right, top), wind (left, right, bottom, top), road level) of 4-1's split."""
    ground = scene.ground()
    wind = scene.behaviours("WindArea")[0]
    wx, wy = wind.owner_position()
    aw, ah = wind.field("area")["x"], wind.field("area")["y"]
    flag_x, _ = scene.behaviours("LevelExit")[0].owner_position()
    road = ground.top_at(flag_x)
    raised = [x for x in frange(flag_x, wx) if ground.top_at(x) > road + 0.1]
    assert raised, "no hill between the two roads"
    hill = (min(raised), max(raised), max(ground.top_at(x) for x in raised))
    return flag_x, hill, (wx - aw / 2, wx + aw / 2, wy - ah / 2, wy + ah / 2), road


def test_two_roads_are_side_by_side_at_ground_level():
    scene = load("Level 4-1")
    ground = scene.ground()
    flag_x, hill, wind, road = storm_roads(scene)
    _, right_edge = scene.camera_edges()
    assert road == ground.top_at(-6.5), "the roads are not at ground level"
    inland = [x for x in frange(flag_x - 3.0, hill[0] - 0.26)]
    coastal = [x for x in frange(hill[1] + 0.26, right_edge)]
    assert len(coastal) >= 10, "hardly any coastal road to see"
    for x in inland + coastal:
        assert ground.tops_at(x) == [road], "something is above or below the road at x=%.2f" % x


def test_hill_shelters_the_inland_road():
    scene = load("Level 4-1")
    track, wind_area = scene.behaviours("StormTrack")[0], scene.behaviours("WindArea")[0]
    assert [e["fileID"] for e in track.field("exposed")] == [wind_area.doc.file_id]
    flag_x, hill, wind, road = storm_roads(scene)
    assert hill[2] - road >= 2.0, "the hill is hardly taller than the player"
    assert flag_x < hill[0] < hill[1] <= wind[0] + 0.3, "the hill is not between the flag and the wind"
    assert wind[2] <= road + 0.6 and wind[3] >= road + 4.0, "the wind misses a player on the coastal road"
    assert wind[1] >= scene.camera_edges()[1], "the wind stops before the end of the road"
    _, flag_y = scene.behaviours("LevelExit")[0].owner_position()
    assert abs(flag_y - 1.28 - road) < 0.05, "the flag is not on the inland road"


def test_typhoon_hits_before_the_student_picks_a_road():
    scene = load("Level 4-1")
    ground = scene.ground()
    flag_x, hill, _, road = storm_roads(scene)
    typhoon = scene.behaviours("StormTrack")[0].field("stageStartX")[3]
    edge = max(x for x in frange(typhoon, flag_x) if ground.top_at(x) > road + 0.1)      # last bit of the ledge
    assert edge - typhoon >= 1.0, "the weather box changes too late to read"
    ledge = ground.top_at(typhoon)
    assert 0.4 <= ground.top_at(edge) - ledge <= 1.0, "nothing stops a running student at the split"
    # both roads are on the screen the ledge is on
    left, right = scene.camera_edges()
    screen = right - 14.2
    assert screen <= typhoon <= screen + 0.5 and left < screen
    labels = {s.field("label"): s.owner_position()[0] for s in scene.behaviours("Sign") if s.field("label")}
    assert screen < labels["INLAND ROAD"] < hill[0] < labels["Unsafe at Signal No. 3 and higher."] < right
    assert labels["COASTAL ROAD"] > hill[1]


def test_coastal_road_can_be_tried_and_left_again():
    scene = load("Level 4-1")
    ground = scene.ground()
    flag_x, hill, _, road = storm_roads(scene)
    spot = scene.spot("Cloud Spot (White) - Over the Inland Road")
    left, right = cloud_geometry.deck_span("Cumulus", spot.x)
    deck = cloud_geometry.deck_top("Cumulus", spot.y)
    edge = max(x for x in frange(spot.x - 6, spot.x) if ground.top_at(x) > road + 0.1)
    crest = min(x for x in frange(spot.x, spot.x + 6) if ground.top_at(x) >= hill[2] - 0.01)
    assert left - edge <= 3.5 and crest - right <= 3.5 and deck - ground.top_at(edge - 1.25) <= REACH
    assert hill[2] - deck <= REACH
    assert crest - edge > TOO_WIDE, "the hill can be reached without a cloud"
    # someone on the cloud or on the hill is clear of the flag's 1.6 reach, and a player fits under the cloud
    for x, feet in ((right, deck), (crest, hill[2])):
        assert ((x - flag_x) ** 2 + (feet - road - 1.28) ** 2) ** 0.5 > 1.7, "the flag is set off from above"
    assert cloud_geometry.art_bounds("Cumulus", spot.x, spot.y)[1] - road > 1.3
    # back up the hill from the coast in steps a jump can make
    steps = [ground.top_at(x) for x in frange(hill[0], hill[1])]
    assert max(b - a for a, b in zip([road] + steps[::-1], steps[::-1])) <= REACH


def test_after_the_storm():
    scene = load("Level 4-2")
    messages = [s.field("message") for s in scene.behaviours("Sign")]
    assert "The sky clears and the signals are lifted." in messages
    assert "After a tropical cyclone, the weather calms down, but floods, landslides and damage may remain." \
        in messages
    flood = scene.behaviours("WaterBody")[0]
    assert flood.field("floodDepth") == 0, "the flooded road must send the player back"
    _, facts = build.make("Level 4-2")
    tree = [o for o in facts.obstacles if o.name == "fallen tree"][0]
    walls = scene.walls()
    assert any(l < tree.x1 and r > tree.x0 for l, b, r, t in walls), "the fallen tree is not on the Wall layer"


PREFABS = ["Sign", "Gate", "Soil Hole", "Planting Spot", "Sun", "Raft", "Wind Area", "Checkpoint",
           "Goal Flag", "Water"]


@pytest.mark.parametrize("name", PREFABS)
def test_prefabs_reference_resolve(name, guid_index, template_guids):
    prefab = unity_scene.SceneFile(ROOT / "Assets/Prefabs/Level Pieces" / (name + ".prefab"))
    assert (ROOT / "Assets/Prefabs/Level Pieces" / (name + ".prefab.meta")).exists()
    roots = [d for d in prefab.docs.values() if d.class_id == 4 and d.data["m_Father"]["fileID"] == 0]
    assert len(roots) == 1
    for file_id, guid in prefab.references():
        if guid is None:
            assert file_id == 0 or file_id in prefab.docs, "dangling local fileID %d" % file_id
            continue
        if guid in BUILTIN_GUIDS:
            continue
        if guid not in guid_index:
            assert guid in template_guids, "unknown guid %s" % guid
            continue
        assert unity_scene.asset_has_file_id(guid_index[guid], file_id)


def mean_lightness(texture, rect):
    """Average lightness (0-255) of the visible pixels in a sprite's rect (x, y from the top-left)."""
    import numpy as np
    from PIL import Image
    x, y, w, h = rect
    pixels = np.asarray(Image.open(texture).convert("RGBA").crop((x, y, x + w, y + h)), dtype=float)
    seen = pixels[pixels[..., 3] > 0][:, :3]
    return float((seen @ [0.3, 0.59, 0.11]).mean())


@pytest.mark.parametrize("name", ["Level 2-1", "Level 2-2"])
def test_rocks_look_like_stone_not_dirt(name):
    import assets
    stone = assets.PROPS["stone_block"]
    scene = load(name)
    rocks = scene.behaviours("ErodibleRock")
    assert rocks
    for rock in rocks:
        renderer = next(d for d in scene.components(scene.docs[rock.owner]) if d.class_id == 212)
        assert renderer.data["m_Sprite"]["guid"] == stone.guid, "the rock is not drawn as stone"
    dirt = assets.SPRITES["autumn_fill"]
    stone_def = next(s for tex in assets.TEXTURES for s in tex.sprites if s.name == "stone_block")
    dirt_def = next(s for tex in assets.TEXTURES for s in tex.sprites if s.name == "autumn_fill")
    assert (mean_lightness(stone.texture, assets.resolved_rect(stone.texture, stone_def))
            > mean_lightness(dirt.texture, assets.resolved_rect(dirt.texture, dirt_def)) + 40), \
        "the stone is as dark as the terrain"


VIEW_TOP = 4.0              # the camera rests at y 0 with orthographic size 4


@pytest.mark.parametrize("name", LEVEL_NAMES)
def test_labels_are_in_view_and_clear_of_cloud_spots(name):
    scene = load(name)
    for sign in scene.behaviours("Sign"):
        label = sign.field("label")
        if not label:
            continue
        x, y = sign.owner_position()
        y += sign.field("labelHeight")
        assert y < VIEW_TOP - 0.3, "%s: the label %r is at the top edge of the screen" % (name, label)
        for spot in scene.behaviours("CloudSpot"):
            sx, sy = spot.owner_position()
            w, h = spot.field("width"), spot.field("height")
            inside = abs(x - sx) < w / 2 + 0.8 and abs(y - sy) < h / 2 + 0.3
            assert not inside, "%s: the label %r sits on a cloud spot" % (name, label)


def cloth_colour(scene, renderer):
    """Average colour of a sprite's most colourful pixels, as Unity draws them (pixels times the tint)."""
    import numpy as np
    from PIL import Image
    index = unity_scene.guid_index(ROOT)
    texture = index[renderer.data["m_Sprite"]["guid"]]
    pixels = np.asarray(Image.open(texture).convert("RGBA"), dtype=float)
    seen = pixels[pixels[..., 3] > 0][:, :3]
    spread = seen.max(axis=1) - seen.min(axis=1)
    cloth = seen[spread >= np.percentile(spread, 75)]
    tint = renderer.data["m_Color"]
    return cloth.mean(axis=0) * [tint["r"], tint["g"], tint["b"]]


@pytest.mark.parametrize("name", LEVEL_NAMES)
def test_exit_flag_is_yellow(name):
    scene = load(name)
    exit_ = scene.behaviours("LevelExit")[0]
    renderer = next(d for d in scene.components(scene.docs[exit_.owner]) if d.class_id == 212)
    r, g, b = cloth_colour(scene, renderer)
    assert r > 180 and g > 150 and b < 90 and abs(r - g) < 70, \
        "%s: the flag is drawn (%d, %d, %d), not yellow" % (name, r, g, b)
    tint = exit_.field("flagColour")
    assert (tint["r"], tint["g"], tint["b"]) == (1, 1, 1), "LevelExit re-tints the flag at runtime"
