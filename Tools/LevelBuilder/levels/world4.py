"""World 4, Tropical cyclones: before, during and after a storm."""
import assets
import scene as sc
from levels.kit import LOW, Level, checkpoint, storm_track, water_body, wind_area

G = -2.0
STORMY = sc.Color(0.82, 0.84, 0.9, 1)
FAR_SEA = sc.Color(0.5, 0.58, 0.72, 1)      # duller than the near water, so it reads as out behind the road


def level_4_1(s):
    """The Storm Arrives: the weather box moves from a low-pressure area to a
    typhoon as the student goes right, with the sky darkening and the wind
    rising. A tall cliff is climbed by turning a cumulus into a cumulonimbus
    (in the calm before the wind). At the typhoon the road splits in two, side
    by side at ground level: the inland road, sheltered behind a hill, leads to
    the flag; the open coastal road past the hill is too windy to walk."""
    lv = Level(s, "4-1", "green", left=-8.0, right=34.6, fall_below=-3.2, tint=STORMY)
    t = lv.terrain
    t.block(-9, -5, 3, G)
    lv.place_player(-6.5, G)
    lv.sign(-4.5, G, message="Before a tropical cyclone, the sky becomes cloudy and the wind gets stronger.",
            area=(3.0, 3.0), name="Sign - Before a tropical cyclone")

    # The cliff: 4.5 high, out of reach from a cumulus (2.9 above its deck);
    # the cumulonimbus lifts the player to 0.58 below the top
    t.block(3, -5, 17, G + 4.5)
    lv.spot("Cloud Spot (White) - Cliff", 1.9, G + 1.6 - 0.3872, width=2.6, height=1.8, kind=LOW)
    lv.obstacle("tall cliff", "Cumulonimbus", "Cloud Spot (White) - Cliff", "height", -1.0, 3.0, 4.0)
    checkpoint(s, 5.0, G + 4.5)

    # The split, all on the last screen. The typhoon hits on a ledge; a low lip
    # stops a running student there, looking out over both roads.
    t.block(17, -5, 22, G + 3.0)
    t.block(21, G + 3.0, 22, G + 3.5)
    checkpoint(s, 19.0, G + 3.0, name="Checkpoint - The Split")

    # Down from the ledge: the inland road, in the lee of the hill
    t.block(22, -5, 35.5, G)
    lv.sign(23.7, G, "INLAND ROAD", post=False, label_height=0.2)
    lv.prop("logs", 25.2, G, order=-1)
    lv.place_exit(27.0, G)
    t.block(28.5, G, 31.5, G + 1.0)
    t.block(29, G + 1.0, 31, G + 2.5)

    # Past the hill: the open coastal road, with the sea behind it. A cumulus
    # over the inland road is the way across for a student who wants to try it.
    lv.spot("Cloud Spot (White) - Over the Inland Road", 25.25, G + 3.5 - 0.3872, width=2.6, height=1.8, kind=LOW)
    lv.sign(30.0, G + 2.5, "Unsafe at Signal No. 3 and higher.", area=(2.0, 2.0), label_height=0.6,
            name="Sign - Coastal Road")
    lv.sign(33.0, G, "COASTAL ROAD", post=False, label_height=0.6)
    sea = assets.PROPS["water_body"]
    s.add_object("Sea", (33.125, G - 0.4, 0), [sc.sprite(sea, order=-2, tiled_size=(4.25, 2.0), color=FAR_SEA)])
    coast_obj, coast = wind_area(s, 31.5, 36.0, G, G + 6.0, name="Wind Area - Coastal Road")
    storm_track(s, lv, [-8.0, 4.0, 12.5, 20.5], [0, 1, 2, 3], exposed=[coast])
    return lv.finish()


def level_4_2(s):
    """After the Storm: the sky clears and the signals are lifted. A flooded
    road is crossed on a stratus over a long spot, a fallen tree is climbed
    from a cumulus, and a small landslide is stepped over on the way to the flag."""
    lv = Level(s, "4-2", "green", left=-8.0, right=32.6, fall_below=-3.2)
    t = lv.terrain
    t.block(-9, -5, -2, G)
    lv.place_player(-6.5, G)
    lv.sign(-5.0, G, message="The sky clears and the signals are lifted.", area=(3.0, 3.0),
            name="Sign - The sky clears")

    # The flooded road: 14.5 wide, deep water that sends the player back
    water_body(s, -2.0, 12.5, -5.0, G - 0.5, evaporation=0.0, flood_depth=0.0, name="Flood")
    lv.spot("Cloud Spot (White) - Flood", 5.25, -2.12, width=15.0, height=1.0, kind=LOW)
    lv.sign(5.25, G, "FLOOD", post=False)
    lv.obstacle("flooded road", "Stratus", "Cloud Spot (White) - Flood", "gap", -3.0, -2.0, 12.5)

    # The fallen tree: 3 high, on the Wall layer, climbed from a cumulus
    t.block(12.5, -5, 34, G)
    tree_w, tree_h = 2.4, 3.0
    tree = s.add_object("Fallen Tree", (15.0 + tree_w / 2, G + tree_h / 2, 0), [sc.box((tree_w, tree_h))],
                        layer=sc.LAYER_WALL)
    lv.prop("tree_big", -tree_w / 2, 0, scale=0.38, order=2, parent=tree, name="Art")   # lying on its side
    tree.children[-1].rotation_z = -90.0
    lv.spot("Cloud Spot (White) - Fallen Tree", 13.9, G + 1.6 - 0.3872, width=2.6, height=1.8, kind=LOW)
    lv.obstacle("fallen tree", "Cumulus", "Cloud Spot (White) - Fallen Tree", "height", 13.5, 15.0, 15.0 + tree_w)
    lv.sign(16.2, G, "FALLEN TREE", post=False, label_height=2.4)

    # A small landslide, low enough to step over
    t.block(21, G, 23, G + 1.0)
    t.block(21.5, G + 1.0, 22.5, G + 1.5)
    lv.prop("boulders", 22.0, G + 1.0, scale=0.7, order=1)
    lv.sign(22.0, G + 1.5, "LANDSLIDE", post=False, area=(2.0, 2.0), label_height=0.9)
    lv.prop("logs", 25.0, G, order=-1)
    lv.sign(27.0, G, message="After a tropical cyclone, the weather calms down, but floods, landslides and damage "
            "may remain.", area=(3.0, 3.0), name="Sign - After a tropical cyclone")
    lv.place_exit(30.5, G)
    storm_track(s, lv, [-8.0], [4])
    return lv.finish()
