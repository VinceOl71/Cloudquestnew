"""World 1, Landforms: hills, valleys, rivers, mountains and plateaus."""
from levels.kit import LOW, Level

G = -2.0            # ground level


def level_1_1(s):
    """Hills and Valley: plains, two small hills, a big hill climbed with a
    cumulus step, a valley with a river crossed on a stratus bridge, and a
    village by the river."""
    lv = Level(s, "1-1", "green", left=-8.0, right=34.6, fall_below=-3.2)
    t = lv.terrain

    # Plains and hills
    t.block(-9, -5, 14, G)
    t.block(-3.5, G, -1.5, -1.0)                  # small hill
    t.block(0, G, 2.5, -0.5)                      # small hill
    lv.place_player(-6.5, G)
    lv.sign(-4.75, G, "PLAINS")
    lv.sign(-0.75, G, "HILLS", "Bohol's Chocolate Hills are famous hills.", area=(7.0, 3.0))
    lv.prop("tree_small", -7.6, G, order=-1)
    lv.prop("bush_small", 3.6, G, order=-1)

    # The big hill: 3.5 high, more than a jump; a cumulus on the spot is the step
    t.block(6.5, G, 10.5, 1.5)
    lv.spot("Cloud Spot (White) - Big Hill", 5.0, -0.65, width=2.6, height=1.8, kind=LOW)
    lv.sign(9.25, 1.5, "BIG HILL", area=(3.0, 2.0), label_height=0.9)   # label stays under the top of the view
    lv.obstacle("big hill", "Cumulus", "Cloud Spot (White) - Big Hill", "height", 3.0, 6.5, 10.5)

    # The valley and its river: 14.5 wide, so neither a jump nor a cumulus
    # in the middle gets across; the stratus stretches over the whole spot
    lv.sign(12.25, G, "VALLEY")
    lv.prop("bush_big", 11.2, G, order=-1)
    t.water(14, 28.5, -3.0, -5.0)
    lv.spot("Cloud Spot (White) - River", 21.25, -2.12, width=15.0, height=1.0, kind=LOW)
    lv.sign(21.25, G, "RIVER", post=False)
    lv.obstacle("river", "Stratus", "Cloud Spot (White) - River", "gap", 13.0, 14.0, 28.5)

    # The village
    t.block(28.5, -5, 36, G)
    lv.sign(29.6, G, "VILLAGE", "The river gives water to the village and its plants.", area=(3.0, 3.0))
    lv.prop("tree_big", 31.9, G, scale=0.5, order=-2)
    lv.prop("tent_small", 31.3, G, order=-1)
    lv.prop("flower_pot", 30.5, G, order=1)
    lv.prop("plant_pot", 32.6, G, order=1)
    lv.place_exit(33.7, G)
    return lv.finish()
