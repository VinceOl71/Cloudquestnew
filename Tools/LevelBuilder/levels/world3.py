"""World 3, The water cycle: evaporation, condensation, precipitation and collection."""
from levels.kit import LOW, Level, lake_outflow, raft, sun, tracker, vapor_trail, water_body

G = -2.0


def level_3_1(s):
    """Up to the Sky: by the ocean a gray cloud blocks the sun. Once it is
    removed the sun heats the ocean and vapor rises (Evaporation), drifts over
    the lake and forms a cloud by itself (Condensation), the step up to the
    flag. The flag opens once both are ticked."""
    lv = Level(s, "3-1", "green", left=-8.0, right=22.6, fall_below=-3.2)
    t = lv.terrain
    ocean_obj, ocean = water_body(s, -9.0, -1.0, -5.0, G - 0.5, evaporation=0.0, flood_depth=0.0, name="Ocean")
    lv.sign(-5.0, G, "OCEAN", post=False)
    t.block(-1, -5, 10, G)
    lv.place_player(1.0, G)

    blocker = lv.spot("Cloud Spot (White) - Sun", -4.5, 2.6, width=4.0, height=1.2, kind=LOW, starts_with="Stratus")
    blocker_spot = blocker.components[0]
    _, sun_behaviour = sun(s, -4.5, 2.6, blocker=blocker_spot)
    checklist_obj, checklist = tracker(s, 0, 1)

    # The lake: the cloud that forms over it is the step up to the ledge
    t.water(10, 15, G - 1.0, -5.0)
    lake_spot = lv.spot("Cloud Spot (White) - Lake", 12.5, G + 1.6 - 0.3872, width=2.6, height=1.8, kind=LOW)
    lv.sign(12.5, G, "LAKE", post=False)
    vapor_trail(s, -5.0, G - 0.5, sun_behaviour, checklist, lake_spot.components[0], lv.clouds)
    t.block(15, -5, 23.5, G + 3.0)
    lv.obstacle("ledge", "Cumulus", "Cloud Spot (White) - Lake", "height", 8.5, 15.0, 22.5)
    lv.prop("tree_small", 17.5, G + 3.0, order=-1)
    lv.prop("bush_small", 19.0, G + 3.0, order=-1)
    lv.place_exit(21.0, G + 3.0, requires=checklist)
    return lv.finish()


def level_3_2(s):
    """Back to the Sea: the cloud over the lake becomes a stratus whose drizzle
    fills the lake (Precipitation); the raft the student stands on rises with
    it, and the full lake spills into a river back to the ocean (Collection).
    The ledge with the flag is only in reach from the raft on a full lake."""
    lv = Level(s, "3-2", "green", left=-8.0, right=21.0, fall_below=-4.2)
    t = lv.terrain
    water_body(s, -9.0, -2.0, -5.0, G - 0.5, evaporation=0.0, flood_depth=0.0, name="Ocean")
    lv.sign(-5.0, G, "OCEAN", post=False)
    t.block(-2, -5, 6, G)
    lv.place_player(0.0, G)
    checklist_obj, checklist = tracker(s, 2, 3)

    # The lake starts 1.8 below the shore and is full when it reaches it
    surface = G - 1.8
    lake_obj, lake = water_body(s, 6.0, 12.0, -5.0, surface, max_rise=2.0, evaporation=0.0, full=1.8,
                                flood_depth=5.0, name="Lake")
    lv.sign(9.0, G, "LAKE", post=False, label_height=0.0)
    raft(s, 8.5, surface, water=lake)
    lv.spot("Cloud Spot (White) - Lake", 9.0, 2.0, width=5.0, height=1.4, kind=LOW, starts_with="Cumulus")
    lake_outflow(s, lake, checklist, -2.0, 6.0, G)

    t.block(12, -5, 22, 0.0)
    lv.prop("tree_small", 15.0, 0.0, order=-1)
    lv.prop("plant_pot", 16.5, 0.0, order=1)
    lv.place_exit(18.5, 0.0, requires=checklist)
    return lv.finish()
