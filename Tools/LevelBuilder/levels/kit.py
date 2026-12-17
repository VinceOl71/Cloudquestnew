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
    def __init__(self, s, key, style, left, right, fall_below, camera_y=0.0):
        self.s = s
        self.key = key
        self.world, self.level = (int(v) for v in key.split("-"))
        self.left, self.right = left, right
        self.fall_below = fall_below
        self.terrain = terrain.Terrain(style)
        self.facts = LevelFacts()

        cam_x = left + SCREEN / 2
        self.camera, cam = template.copy_object(s, "Main Camera", pos=(cam_x, camera_y, -10))
        cam["CameraMovement"][0].set("levelLeftEdge", left).set("levelRightEdge", right)
        self.view = cam["Camera"][0]
        s.add_object("Background", (0, 0, 20), [sc.sprite(assets.BACKGROUNDS[key], order=-100)],
                     parent=self.camera, scale=(1.2, 1.2, 1))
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
        flag_sprite = sc.sprite(EXIT_FLAG, order=5, color=FLAG_YELLOW)
        self.exit_behaviour = sc.behaviour("LevelExit", [
            ("radius", 1.6), ("playerMask", sc.EVERYTHING), ("advanceToNextLevel", 1),
            ("pauseBeforeAdvancing", 1.2), ("requires", requires.ref() if requires else None),
            ("flagColour", FLAG_YELLOW), ("lockedAlpha", 0.4)])
        self.exit = self.s.add_object("Exit Flag", (x, ground + EXIT_FLAG.size[1] / 2, 0),
                                      [flag_sprite, sc.box(EXIT_FLAG.size, trigger=True), self.exit_behaviour])
        return self.exit

    # --- signs, spots, props ----------------------------------------------

    def sign(self, x, ground, label="", message="", area=(2.0, 3.0), post=True, seconds=5.0,
             only_when_grounded=False, opens=None, name=None, label_height=1.6):
        name = name or "Sign - " + (label.title() if label else message[:24])
        behaviour = sc.behaviour("Sign", [
            ("label", label), ("message", message), ("area", sc.Vec2(*area)), ("seconds", seconds),
            ("onlyWhenGrounded", 1 if only_when_grounded else 0),
            ("opens", opens.ref() if opens is not None else None), ("labelHeight", label_height)])
        obj = self.s.add_object(name, (x, ground + area[1] / 2, 0), [behaviour])
        if post:
            self.s.add_object("Post", (0, -area[1] / 2, 0), [sc.sprite(assets.PROPS["signpost"], order=2)],
                              parent=obj)
        self.facts.signs[label or name] = obj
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
            sc.tilemap(self.terrain.solid_cells()), sc.tilemap_renderer(order=0), sc.tilemap_collider(),
            sc.rigidbody(body_type=2), sc.composite_collider(), sc.behaviour("TerrainColliders")],
            parent=grid, layer=sc.LAYER_GROUND)
        water = self.terrain.water_cells()
        if water:
            s.add_object("Water", (0, 0, 0), [sc.tilemap(water), sc.tilemap_renderer(order=6)],
                         parent=grid, layer=sc.LAYER_WATER)
        self.hud.fields += [("progress", self.progress.ref()), ("clouds", self.clouds.ref()),
                            ("exit", self.exit_behaviour.ref())]
        return self.facts
