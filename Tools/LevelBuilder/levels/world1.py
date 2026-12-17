"""World 1, Landforms: hills, valleys, rivers, mountains and plateaus."""
from levels.kit import HIGH, LOW, Level, checkpoint, gate

G = -2.0            # ground level


def level_1_1(s):
    """Hills and Valley: plains, two small hills, a big hill climbed with a
    cumulus step, a valley with a river crossed on a stratus bridge, and a
    village by the river."""
    lv = Level(s, "1-1", "green", left=-8.0, right=34.6, fall_below=-3.2)
    t = lv.terrain

    # Plains and two small hills, far enough from the big hill that no jump reaches it
    t.block(-9, -5, 14, G)
    t.block(-3.5, G, -1.5, -1.0)
    t.block(0, G, 2, -0.5)
    lv.place_player(-6.5, G)
    lv.sign(-5.0, G, "PLAINS")
    lv.sign(-0.75, G, "HILLS", "Bohol's Chocolate Hills are famous hills.", area=(7.0, 3.0))
    lv.prop("tree_small", -7.6, G, order=-1)
    lv.prop("bush_small", 3.6, G, order=-1)

    # The big hill: 3.5 high, more than a jump; a cumulus on the spot is the step
    t.block(7.5, G, 11.5, 1.5)
    lv.spot("Cloud Spot (White) - Big Hill", 6.0, -0.65, width=2.6, height=1.8, kind=LOW)
    lv.sign(9.5, 1.5, "BIG HILL", area=(3.0, 2.0), label_height=0.9)   # label stays under the top of the view
    lv.obstacle("big hill", "Cumulus", "Cloud Spot (White) - Big Hill", "height", 4.5, 7.5, 11.5)

    # The valley and its river: 14.5 wide, so neither a jump nor a cumulus
    # in the middle gets across; the stratus stretches over the whole spot
    lv.sign(13.0, G, "VALLEY")
    lv.prop("bush_big", 12.1, G, order=-1)
    checkpoint(s, 12.4, G)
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


def level_1_2(s):
    """Find the Plateau: a hill, a pointed mountain climbed from a cumulus,
    and a flat-topped plateau reached by a big jump from a cirrus. Standing
    on the plateau opens the gate in front of the flag."""
    lv = Level(s, "1-2", "green", left=-8.0, right=33.5, fall_below=-3.2)
    t = lv.terrain
    t.block(-9, -5, 34.5, G)
    lv.place_player(-6.5, G)
    lv.sign(-4.5, G, message="Find the plateau to open the gate.", area=(3.0, 3.0), name="Sign - Find the plateau")

    # A hill, ending 6 units before the mountain so no jump from it reaches the mountain's ledge
    t.block(-3, G, 0, G + 1.0)
    t.block(-2.5, G + 1.0, -0.5, G + 1.5)
    lv.sign(-1.5, G + 1.5, "HILL", area=(2.0, 2.0), label_height=0.9)

    # The mountain: a 3-high ledge climbed from a cumulus, then steps up to a pointed top
    t.block(6, G, 16, G + 3.0)
    t.block(7, G + 3.0, 15, G + 3.5)
    t.block(8, G + 3.5, 14, G + 4.0)
    t.block(9, G + 4.0, 13, G + 4.5)
    t.block(10, G + 4.5, 12, G + 5.0)
    t.block(10.5, G + 5.0, 11.5, G + 5.5)
    lv.spot("Cloud Spot (White) - Mountain", 4.9, G + 1.6 - 0.3872, width=2.6, height=1.8, kind=LOW)
    lv.obstacle("mountain ledge", "Cumulus", "Cloud Spot (White) - Mountain", "height", 3.0, 6.0, 7.0)
    lv.sign(2.0, G, "MOUNTAIN")
    lv.sign(11.0, G + 4.5, message="This is a mountain: pointed top. Not the plateau. Keep looking!",
            area=(4.0, 3.0), post=False, name="Sign - Mountain top")
    lv.prop("cypress", 17.0, G, order=-1)
    checkpoint(s, 18.0, G)

    # The plateau: 5.5 high, flat on top. Only a big jump from a cirrus on the
    # blue spot reaches it; nothing else stands within a jump of its top.
    t.block(22, G, 28, G + 5.5)
    lv.spot("Cloud Spot (Blue) - Plateau", 20.6, G + 1.8 - 0.096, width=3.0, height=1.2, kind=HIGH)
    lv.obstacle("plateau", "Cirrus", "Cloud Spot (Blue) - Plateau", "height", 18.5, 22.0, 28.0)

    # The gate in front of the flag, opened by standing on the plateau
    gate_obj, gate_behaviour = gate(s, 30.0, G)
    lv.sign(25.0, G + 5.5, message="You found the plateau! A plateau is high land with a flat top.",
            area=(6.0, 1.6), only_when_grounded=True, opens=gate_behaviour, name="Sign - Plateau")
    lv.prop("bush_big", 26.6, G + 5.5, order=-1)
    lv.place_exit(32.0, G)
    return lv.finish()
