"""The parts every level shares: camera, light, player, level controller,
exit flag, signs, cloud spots, props and the painted terrain.

Coordinates are world units. y = 0 is the camera's resting centre; the camera
shows 4 units above and below it.
"""
from dataclasses import dataclass, field

import assets
import scene as sc
import template
import terrain

EXIT_FLAG = assets.SpriteRef(assets.ROOT / "Assets/Sprites/Clouds/exit_flag.png", "exit_flag",
                             "baff67744fbf442492404b97b53d3299", 21300000, 100.0, 128, 256, (0.5, 0.5))
FLAG_YELLOW = sc.Color(1, 0.85, 0.2, 1)
PLAYER_FEET = 0.587         # the player's feet are this far below its pivot
SCREEN = 14.2               # one screen at 16:9 with orthographic size 4

CLOUD = {"Cirrus": 0, "Cumulus": 1, "Stratus": 2, "Nimbus": 3, "Cumulonimbus": 4}
LOW, HIGH = 0, 1


@dataclass
class Obstacle:
    """Something the learner can only pass with `cloud` placed on `spot`.
    kind "height": ground between x0 and x1 rises more than a jump above approach_x.
    kind "gap": no ground between x0 and x1, wider than a jump."""
    name: str
    cloud: str
    spot: str
    kind: str
    approach_x: float
    x0: float
    x1: float


@dataclass
class LevelFacts:
    obstacles: list = field(default_factory=list)
    spots: dict = field(default_factory=dict)       # name -> GameObject
    signs: dict = field(default_factory=dict)       # label or name -> GameObject
    extra: dict = field(default_factory=dict)       # per-level objects the tests look up


class Level:
    def __init__(self, s, key, style, left, right, fall_below, camera_y=0.0, tint=sc.WHITE):
        self.s = s
        self.key = key
        self.world, self.level = (int(v) for v in key.split("-"))
        self.left, self.right = left, right
        self.fall_below = fall_below
        self.terrain = terrain.Terrain(style)
        self.tint = tint
        self.facts = LevelFacts()

        cam_x = left + SCREEN / 2
        self.camera, cam = template.copy_object(s, "Main Camera", pos=(cam_x, camera_y, -10))
        cam["CameraMovement"][0].set("levelLeftEdge", left).set("levelRightEdge", right)
        self.view = cam["Camera"][0]
        self.background = sc.sprite(assets.BACKGROUNDS[key], order=-100)
        s.add_object("Background", (0, 0, 20), [self.background], parent=self.camera, scale=(1.2, 1.2, 1))
        template.copy_object(s, "Global Light 2D")

        self.progress = sc.behaviour("LevelProgress", [("world", self.world), ("level", self.level)])
        self.fall = sc.behaviour("FallZone", [("below", fall_below), ("width", right - left + 4),
                                              ("playerMask", sc.EVERYTHING)])
        self.hud = sc.behaviour("LevelHud")
        self.level_object = s.add_object("Level", ((left + right) / 2, 0, 0), [self.progress, self.fall, self.hud])
        self.player = None
        self.exit = None

        # invisible walls at both ends, so the player cannot walk out of the level
        for side, x in (("Left", left - 0.5), ("Right", right + 0.5)):
            s.add_object("Edge Wall " + side, (x, 4, 0), [sc.box((1, 30))], layer=sc.LAYER_WALL)

    # --- the player and the exit -------------------------------------------

    def place_player(self, x, ground):
        self.player, parts = template.copy_object(self.s, "Player", pos=(x, ground + PLAYER_FEET + 0.02, 0))
        self.clouds = parts["CloudController"][0]
        self.clouds.set("progress", self.progress.ref())
        self.respawn = parts["PlayerRespawn"][0]
        self.movement = parts["PlayerMovement"][0]
        return self.player

    def place_exit(self, x, ground, requires=None):
        self.exit, self.exit_behaviour = goal_flag(self.s, x, ground, requires)
        return self.exit

    # --- signs, spots, props ----------------------------------------------

    def sign(self, x, ground, label="", message="", **kwargs):
        obj, behaviour = sign(self.s, x, ground, label, message, **kwargs)
        self.facts.signs[label or obj.name] = obj
        return obj

    def spot(self, name, x, y, width=2.6, height=1.6, kind=LOW, starts_with=None):
        behaviour = sc.behaviour("CloudSpot", [
            ("kind", kind), ("width", width), ("height", height),
            ("startsWithCloud", 1 if starts_with else 0), ("startingCloud", CLOUD[starts_with or "Cumulus"]),
            ("lowColour", sc.Color(1, 1, 1, 0.7)), ("highColour", sc.Color(0.45, 0.75, 1, 0.85)),
            ("sortingOrder", 4), ("pulseSeconds", 1.6)])
        obj = self.s.add_object(name, (x, y, 0), [behaviour])
        self.facts.spots[name] = obj
        return obj

    def prop(self, sprite_name, x, y, scale=1.0, order=1, flip=False, color=sc.WHITE, parent=None, name=None):
        ref = assets.PROPS[sprite_name]
        return self.s.add_object(name or sprite_name.replace("_", " ").title(), (x, y, 0),
                                 [sc.sprite(ref, order=order, flip_x=flip, color=color)],
                                 parent=parent, scale=(scale, scale, 1))

    def obstacle(self, *args, **kwargs):
        self.facts.obstacles.append(Obstacle(*args, **kwargs))

    # --- finishing ---------------------------------------------------------

    def finish(self):
        """Paints the terrain and wires the HUD. Call last."""
        assert self.player is not None and self.exit is not None
        s = self.s
        grid = s.add_object("Grid", (0, 0, 0), [sc.grid(terrain.CELL)])
        s.add_object("Terrain", (0, 0, 0), [
            sc.tilemap(self.terrain.solid_cells(), color=self.tint), sc.tilemap_renderer(order=0),
            sc.tilemap_collider(),
            sc.rigidbody(body_type=2), sc.composite_collider(), sc.behaviour("TerrainColliders")],
            parent=grid, layer=sc.LAYER_GROUND)
        water = self.terrain.water_cells()
        if water:
            s.add_object("Water", (0, 0, 0), [sc.tilemap(water), sc.tilemap_renderer(order=3)],
                         parent=grid, layer=sc.LAYER_WATER)
        self.hud.fields += [("progress", self.progress.ref()), ("clouds", self.clouds.ref()),
                            ("exit", self.exit_behaviour.ref())]
        return self.facts


# ----------------------------------------------------------------------------
# Level pieces. Each takes a Scene and returns (GameObject, its behaviour), so
# the same code builds the pieces in the levels and the prefabs.
# ----------------------------------------------------------------------------

SOIL = {"green": "green_soil", "autumn": "autumn_soil"}
STARTS_HIDDEN = {"SoilHole": ("soil", "sprout"), "PlantingSpot": ("tree",)}   # for previews


def gate(s, x, ground, width=1.0, height=3.0, name="Gate"):
    """A stone gate the player cannot pass; Gate.Open() sinks it into the ground."""
    barrier = sc.box((width, height))
    art = sc.sprite(assets.PROPS["wall"], order=2, tiled_size=(width, height))
    behaviour = sc.behaviour("Gate", [("barrier", barrier.ref()), ("art", art.ref()), ("sinkSeconds", 0.6)])
    obj = s.add_object(name, (x, ground + height / 2, 0), [barrier, behaviour], layer=sc.LAYER_WALL)
    s.add_object("Art", (0, -height / 2, 0), [art], parent=obj)
    return obj, behaviour


def rock(s, x0, x1, ground, height, weathering="", wear_down=True, reset_on_respawn=False, name="Cracked Rock"):
    """A rock heavy rain wears away (ErodibleRock), drawn as grey stone (the drive's block, recoloured)."""
    w = x1 - x0
    behaviour = sc.behaviour("ErodibleRock", [
        ("rainToErode", 3.0), ("wearDownWhileEroding", 1 if wear_down else 0),
        ("gritColour", sc.Color(0.55, 0.52, 0.5, 1)), ("weatheringMessage", weathering),
        ("drizzleMessage", "Too light to wear down the rock. Try heavier rain."),
        ("resetWhenPlayerRespawns", 1 if reset_on_respawn else 0)])
    obj = s.add_object(name, ((x0 + x1) / 2, ground + height / 2, 0), [
        sc.sprite(assets.PROPS["stone_block"], order=2, tiled_size=(w, height)), sc.box((w, height)), behaviour],
        layer=sc.LAYER_GROUND)
    return obj, behaviour


def soil_hole(s, x0, x1, top, source=None, style="autumn", name="Soil Hole"):
    """A hole that the worn rock's pieces fill with new soil (SoilHole); the fill starts off."""
    w = x1 - x0
    fill = sc.box((w, 1.0), enabled=False)
    soil = sc.sprite(assets.PROPS[SOIL[style]], order=1, tiled_size=(w, 1.0))
    sprout = sc.sprite(assets.PROPS["bush_small"], order=2)
    behaviour = sc.behaviour("SoilHole", [
        ("source", source.ref() if source is not None else None), ("fill", fill.ref()), ("soil", soil.ref()),
        ("sprout", sprout.ref()), ("erosionMessage", "Erosion: rainwater carries the pieces away."),
        ("formationMessage", "Soil formation."), ("travelSeconds", 1.6),
        ("gritColour", sc.Color(0.55, 0.52, 0.5, 1))])
    obj = s.add_object(name, ((x0 + x1) / 2, top - 0.5, 0), [fill, behaviour], layer=sc.LAYER_GROUND)
    s.add_object("Soil", (0, 0, 0), [soil], parent=obj)
    s.add_object("Sprout", (0, 0.5, 0), [sprout], parent=obj)
    return obj, behaviour


def loose_soil(s, x0, x1, top, washed="", reset_on_respawn=True, style="autumn", name="Loose Soil"):
    """A path of loose soil heavy rain washes away unless planted trees hold it (LooseSoil).
    Its `roots` are filled in by planting_spot()."""
    w = x1 - x0
    behaviour = sc.behaviour("LooseSoil", [
        ("rainToWashAway", 1.2), ("slump", 0.5), ("washSeconds", 0.6),
        ("mudColour", sc.Color(0.42, 0.3, 0.2, 1)), ("roots", []), ("heldMessage", "The roots hold the soil."),
        ("washedMessage", washed), ("resetWhenPlayerRespawns", 1 if reset_on_respawn else 0)])
    obj = s.add_object(name, ((x0 + x1) / 2, top - 0.5, 0), [
        sc.sprite(assets.PROPS[SOIL[style]], order=1, tiled_size=(w, 1.0)), sc.box((w, 1.0)), behaviour],
        layer=sc.LAYER_GROUND)
    return obj, behaviour


def planting_spot(s, x, top, soil=None, view=None, name="Planting Spot"):
    """A green spot on the soil; clicking it plants a tree whose roots hold the soil (PlantingSpot)."""
    marker = sc.sprite(assets.PROPS["bush_small"], order=3, color=sc.Color(0.45, 1, 0.45, 0.75))
    tree_scale = 0.8
    tree = sc.sprite(assets.PROPS["sapling"], order=2)
    behaviour = sc.behaviour("PlantingSpot", [
        ("area", sc.Vec2(1.2, 1.6)), ("marker", marker.ref()), ("tree", tree.ref()),
        ("ground", soil.ref() if soil is not None else None), ("view", view.ref() if view is not None else None)])
    obj = s.add_object(name, (x, top + 0.8, 0), [behaviour])
    s.add_object("Marker", (0, -0.8, 0), [marker], parent=obj)
    tree_h = assets.PROPS["sapling"].size[1] * tree_scale
    s.add_object("Tree", (0, -0.8 + tree_h / 2, 0), [tree], parent=obj, scale=(tree_scale, tree_scale, 1))
    if soil is not None:
        dict(soil.fields)["roots"].append(behaviour.ref())
    return obj, behaviour


def water_body(s, x0, x1, bottom, surface, max_rise=4.0, evaporation=0.0, full=3.5, flood_depth=0.0,
               name="Water"):
    """A body of water (WaterBody). It rises with rain; flood_depth 0 sends anyone who touches it back."""
    w, h = x1 - x0, surface - bottom
    behaviour = sc.behaviour("WaterBody", [
        ("maxRise", max_rise), ("evaporationRate", evaporation), ("fullThreshold", full),
        ("floodDepth", flood_depth), ("swimmerMask", sc.EVERYTHING)])
    obj = s.add_object(name, ((x0 + x1) / 2, (bottom + surface) / 2, 0), [
        sc.sprite(assets.PROPS["water_body"], order=3, tiled_size=(w, h)), sc.box((w, h), trigger=True),
        behaviour], layer=sc.LAYER_WATER)
    return obj, behaviour


def sun(s, x, y, blocker=None, name="Sun"):
    """The sun; a cloud on its blocker spot hides it, and once the spot is empty it shines (Sun)."""
    art = sc.sprite(assets.PROPS["sun"], order=-50)
    behaviour = sc.behaviour("Sun", [("blocker", blocker.ref() if blocker is not None else None),
                                     ("art", art.ref()), ("dimmed", 0.45), ("shineMessage", "")])
    obj = s.add_object(name, (x, y, 0), [art, behaviour], scale=(1.2, 1.2, 1))
    return obj, behaviour


def raft(s, x, surface, water=None, name="Raft"):
    """A raft that floats on a WaterBody and rises with it (Raft)."""
    behaviour = sc.behaviour("Raft", [("water", water.ref() if water is not None else None),
                                      ("floatOffset", 0.1), ("bob", 0.04)])
    obj = s.add_object(name, (x, surface - 0.1, 0), [
        sc.sprite(assets.PROPS["raft"], order=5), sc.box((2.2, 0.5), offset=(0, 0.14)),
        sc.rigidbody(body_type=1, gravity=0.0), behaviour], layer=sc.LAYER_GROUND)
    return obj, behaviour


def wind_area(s, x0, x1, y0, y1, name="Wind Area"):
    """Where the typhoon's wind reaches the player (WindArea), with streaks to show it."""
    behaviour = sc.behaviour("WindArea", [("area", sc.Vec2(x1 - x0, y1 - y0)), ("streaks", 18),
                                          ("streakSpeed", 14.0)])
    obj = s.add_object(name, ((x0 + x1) / 2, (y0 + y1) / 2, 0), [behaviour])
    return obj, behaviour


def checkpoint(s, x, ground, name="Checkpoint"):
    """Passing it moves the player's respawn point here (Checkpoint)."""
    behaviour = sc.behaviour("Checkpoint", [("area", sc.Vec2(1.0, 3.0))])
    obj = s.add_object(name, (x, ground + 1.5, 0), [behaviour])
    s.add_object("Marker", (0, -1.5, 0), [sc.sprite(EXIT_FLAG, order=1, color=sc.Color(1, 1, 1, 0.55))],
                 parent=obj, scale=(0.35, 0.35, 1))
    return obj, behaviour


def goal_flag(s, x, ground, requires=None, name="Exit Flag"):
    """The yellow flag that ends the level (LevelExit); `requires` locks it behind a water cycle checklist."""
    behaviour = sc.behaviour("LevelExit", [
        ("radius", 1.6), ("playerMask", sc.EVERYTHING), ("advanceToNextLevel", 1),
        ("pauseBeforeAdvancing", 1.2), ("requires", requires.ref() if requires is not None else None),
        ("flagColour", FLAG_YELLOW), ("lockedAlpha", 0.4)])
    obj = s.add_object(name, (x, ground + EXIT_FLAG.size[1] / 2, 0),
                       [sc.sprite(EXIT_FLAG, order=5, color=FLAG_YELLOW), sc.box(EXIT_FLAG.size, trigger=True),
                        behaviour])
    return obj, behaviour


def sign(s, x, ground, label="", message="", area=(2.0, 3.0), post=True, seconds=5.0, only_when_grounded=False,
         opens=None, name=None, label_height=1.6):
    """A sign: a label shown above it, and a message said when the player walks into its area (Sign)."""
    name = name or "Sign - " + (label.title() if label else message[:24].rstrip(" .:"))
    behaviour = sc.behaviour("Sign", [
        ("label", label), ("message", message), ("area", sc.Vec2(*area)), ("seconds", seconds),
        ("onlyWhenGrounded", 1 if only_when_grounded else 0),
        ("opens", opens.ref() if opens is not None else None), ("labelHeight", label_height)])
    obj = s.add_object(name, (x, ground + area[1] / 2, 0), [behaviour])
    if post:
        s.add_object("Post", (0, -area[1] / 2, 0), [sc.sprite(assets.PROPS["signpost"], order=2)], parent=obj)
    return obj, behaviour


def tracker(s, first, last, name="Water Cycle"):
    """The water cycle checklist (WaterCycleTracker); stages: 0 Evaporation ... 3 Collection."""
    behaviour = sc.behaviour("WaterCycleTracker", [("firstStage", first), ("lastStage", last)])
    obj = s.add_object(name, (0, 0, 0), [behaviour])
    return obj, behaviour


def vapor_trail(s, x, y, sun_behaviour, checklist, target, clouds, name="Vapor"):
    """Vapor that rises from the water at (x, y) while the sun shines and forms a cloud on `target` (VaporTrail)."""
    behaviour = sc.behaviour("VaporTrail", [
        ("sun", sun_behaviour.ref()), ("tracker", checklist.ref()), ("sourceWidth", 4.0),
        ("target", target.ref()), ("clouds", clouds.ref()), ("forms", CLOUD["Cumulus"]),
        ("riseSeconds", 2.5), ("driftSeconds", 3.5), ("perSecond", 7.0)])
    obj = s.add_object(name, (x, y, 0), [behaviour])
    return obj, behaviour


def lake_outflow(s, lake, checklist, x0, x1, ground, name="Lake Outflow"):
    """The river a full lake spills into, running from the lake toward the ocean (LakeOutflow).
    The river is drawn from x0 to x1 on the ground; it grows from the end nearer the lake."""
    river = sc.sprite(assets.TILES["water_top"].sprite, order=3, tiled_size=(x1 - x0, 0.5), enabled=False)
    behaviour = sc.behaviour("LakeOutflow", [
        ("lake", lake.ref()), ("tracker", checklist.ref()), ("precipitationRise", 0.3), ("river", river.ref()),
        ("flowSeconds", 2.0), ("spillMessage", "")])
    obj = s.add_object(name, (0, 0, 0), [behaviour])
    s.add_object("River", ((x0 + x1) / 2, ground + 0.2, 0), [river], parent=obj)
    return obj, behaviour


def storm_track(s, lv, starts, stages, exposed=(), name="Storm"):
    """The storm's stages along the level, the weather box, darkening sky, rain and wind (StormTrack).
    stages: 0 Low-Pressure Area, 1 Tropical Depression, 2 Tropical Storm, 3 Typhoon, 4 After the storm."""
    behaviour = sc.behaviour("StormTrack", [
        ("player", lv.movement.ref()), ("stageStartX", list(float(x) for x in starts)), ("stages", list(stages)),
        ("sky", [lv.background.ref()]), ("exposed", [w.ref() for w in exposed]), ("view", lv.view.ref()),
        ("maxDrops", 90)])
    obj = s.add_object(name, (0, 0, 0), [behaviour])
    return obj, behaviour
