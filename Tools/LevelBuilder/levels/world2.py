"""World 2, Weathering, erosion and soil: rain wears rock down, water carries
it away, and plant roots hold soil in place."""
from levels.kit import LOW, Level, checkpoint, loose_soil, planting_spot, rock, soil_hole

G = -2.0
# A spot this high keeps a cumulus or stratus on it out of reach (decks 3.29 and 3.02
# above the ground), so the only use of the spot is rain
RAIN_SPOT_Y = G + 2.9


def level_2_1(s):
    """The Cracked Rock: a rock blocks the tunnel through a cliff. Nimbus rain
    wears it away; the pieces wash into the hole past the tunnel and fill it
    as new soil, with a sprout, so the student can walk across."""
    lv = Level(s, "2-1", "autumn", left=-8.0, right=30.0, fall_below=-3.2)
    t = lv.terrain
    t.block(-9, -5, 15.5, G)
    t.block(6, G + 2.0, 14, G + 6.5)            # the cliff; the tunnel runs under it
    lv.place_player(-6.5, G)
    lv.prop("boulders", -3.0, G, order=-1)
    lv.prop("rocks_small", 1.0, G, order=-1)

    rock_obj, rock_behaviour = rock(s, 4.0, 6.0, G, 3.0, weathering="Weathering: rain wears down the rock.")
    lv.spot("Cloud Spot (White) - Rock", 4.4, RAIN_SPOT_Y, width=3.0, height=1.8, kind=LOW)
    lv.obstacle("cracked rock", "Nimbus", "Cloud Spot (White) - Rock", "rain", 2.0, 4.0, 6.0)
    lv.sign(1.5, G, "CLIFF")

    # Past the tunnel: a hole the worn rock fills with soil
    checkpoint(s, 14.6, G)
    soil_hole(s, 15.5, 22.0, G, source=rock_behaviour)
    t.block(22, -5, 31, G)
    lv.prop("logs", 24.0, G, order=-1)
    lv.prop("tree_autumn", 26.0, G, scale=0.45, order=-2)
    lv.place_exit(28.0, G)
    return lv.finish()


def level_2_2(s):
    """The Riverbank: a rock blocks the way, and past it the path over the
    river is loose soil with three planting spots. The one cloud spot rains on
    the rock and the soil together, so the rock can only be worn away without
    losing the path once trees have been planted on it."""
    lv = Level(s, "2-2", "autumn", left=-8.0, right=22.0, fall_below=-3.2)
    t = lv.terrain
    t.block(-9, -5, -1, G)
    lv.place_player(-6.5, G)
    lv.sign(-5.0, G, "RIVERBANK")

    # No wearing down while it rains, so the soil always washes away before
    # the rock is gone; it comes back with the soil when the player falls in
    rock(s, -3.0, -1.0, G, 3.0, wear_down=False, reset_on_respawn=True)
    lv.spot("Cloud Spot (White) - Riverbank", -1.0, RAIN_SPOT_Y, width=3.0, height=1.8, kind=LOW)
    lv.obstacle("rock", "Nimbus", "Cloud Spot (White) - Riverbank", "rain", -4.5, -3.0, -1.0)

    # The loose soil path over the river, with three planting spots on it
    t.water(-1, 6, G - 1.0, -5.0)
    soil_obj, soil_behaviour = loose_soil(s, -1.0, 6.0, G,
                                          washed="No roots to hold it: the soil washed into the river.")
    for i, x in enumerate((0.5, 2.5, 4.5)):
        planting_spot(s, x, G, soil=soil_behaviour, view=lv.view, name="Planting Spot %d" % (i + 1))

    t.block(6, -5, 23, G)
    lv.prop("tree_autumn", 10.0, G, scale=0.45, order=-2)
    lv.prop("bush_big", 14.0, G, order=-1)
    lv.prop("logs", 16.5, G, order=-1)
    lv.place_exit(19.5, G)
    return lv.finish()
