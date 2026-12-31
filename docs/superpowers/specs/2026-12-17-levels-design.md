# CloudQuest levels: 4 worlds × 2 levels

Approved in chat on 2026-12-17. Sources: *CloudQuest Final Game Design Plan (January Version)*, sections
"The 8 levels" and "How to build each level", and *CloudQuest Game Run-Through (Final)*, which gives
each level step by step.

## Intent

Grade 5 students play all four Fourth Quarter topics in January. Each level is a short platforming
stretch where clouds get the student past obstacles, and each obstacle teaches part of the topic.
The levels must teach what the run-through says, in that order, with its wording.

## Goals

- Eight scenes, `Level 1-1` to `Level 4-2`, in build order, each ending at a yellow flag.
- Each level plays out as the run-through describes, using its exact on-screen messages.
- Terrain painted on a Unity Tilemap from the drive folder's GandalfHardcore tiles, so it can be
  repainted with the brush later. Backgrounds from the drive folder's Summer and Nature packs.
- One tileset for all worlds; each world changes tint, backdrop and a few decorations
  (World 1 green, World 2 rock and cliff, World 3 grass and water, World 4 dark sky with rain).
- New level pieces as prefabs that need only a value or two set in the Inspector.

## Non-goals

- Help button, pre-tests and post-tests, Learn page, world map, login, saving, teacher report.
  They are other parts of the plan.
- New cloud rules. The five clouds, their keys and unlocks stay as they are
  (`CloudScience`, `CloudCurriculum`).

## Anti-goals

- A level that can be finished without doing what it teaches (for example skipping the trees in 2-2).
- Science wording that differs from the run-through.

## Constraints

- Unity cannot run where this is built, so scenes, tiles and prefabs are written as Unity's text
  files and checked by script, not in the editor. The developer play-tests in Unity afterwards and
  reports problems for one fix round.
- Unity 6000.4, URP 2D, the new Input System, the existing player, cloud and camera code.
- The camera moves one screen at a time; each level is 2 to 3 screens wide.

## Approaches

1. **Write the scenes directly, with painted Tilemaps (picked).** Each level is a normal scene with
   a Grid and Tilemaps holding tile data, plus prefab pieces. It opens ready to play and can be
   repainted. Risk: files are written without the editor, so the first open may need a fix round.
2. **An editor menu command that builds the scenes inside Unity.** Unity writes the files, so there
   is no format risk, but the layouts would live as coordinates in code, which the plan rules out,
   and the developer has to run it.
3. **Keep plain sprite blocks for terrain.** Least risk, but it ignores the plan's Tilemap step and
   cannot be repainted with a brush.

Picked 1: it delivers levels as the plan describes them, and a text-level check catches most
format mistakes before Unity sees them.

## Decided

- The five prototype scenes are replaced (they stay in git history).
- Level contents, per the run-through:
  - **1-1 Hills and Valley:** PLAINS label, small hills (Chocolate Hills message), a big hill climbed
    with a cumulus step, Stratus unlocks, a valley with a river crossed by a stratus bridge on a long
    spot, a village with plants and the river message.
  - **1-2 Find the Plateau:** sign "Find the plateau to open the gate."; a hill, a pointed mountain and
    a flat-topped plateau; climb with cumulus, then cirrus on a blue spot for a big jump; mountain and
    plateau messages; standing on the plateau opens the gate.
  - **2-1 The Cracked Rock:** a cracked rock blocks a tunnel in a cliff; nimbus rain wears it down
    ("Weathering: rain wears down the rock."); the pieces wash down ("Erosion: rainwater carries the
    pieces away.") and fill a hole as new soil with a sprout ("Soil formation."), which the student
    walks across. Drizzle gives "Too light to wear down the rock. Try heavier rain."
  - **2-2 The Riverbank:** a rock blocks the way; the path over the river is loose soil with three
    green planting spots. Clicking a planting spot plants a tree. Rain before all three trees: the soil
    slides into the river and the path is gone; falling in the river resets the soil. Trees first, then
    rain: roots hold the soil, the rock breaks and the student crosses.
  - **3-1 Up to the Sky:** by the ocean a gray cloud blocks the sun; right-click removes it; the sun
    heats the water and vapor rises (Evaporation ticked); the vapor drifts above a lake and a cloud
    forms by itself (Condensation ticked), which the student uses to reach the flag.
  - **3-2 Back to the Sea:** the cloud over the lake is changed into a stratus; the student stands on a
    raft; drizzle fills the lake and the raft rises (Precipitation ticked); the full lake spills into a
    river back to the ocean (Collection ticked); with all four ticked the exit opens and the student
    jumps from the raft to the ledge.
  - **4-1 The Storm Arrives:** weather box stages Low-Pressure Area (no signal) → Tropical Depression,
    Signal No. 1 → Tropical Storm, Signal No. 2 → Typhoon, Signal No. 4 as the student moves right, with
    the sky darkening, wind and rain; the "Before a tropical cyclone…" message; a tall cliff climbed by
    changing a cumulus into a cumulonimbus; at the typhoon the road splits in
    two, side by side at ground level and both in view: a sheltered inland road behind a hill, with the
    exit, and past the hill an open coastal road with an "Unsafe at Signal No. 3 and higher." sign and
    wind pushing back.
  - **4-2 After the Storm:** clear sky, signals lifted; a flooded road crossed on a stratus bridge; a
    fallen tree passed with a cumulus step; a small landslide pile hopped over; the closing message
    "After a tropical cyclone, the weather calms down, but floods, landslides and damage may remain."
- World 3 shows the four-step water cycle checklist; World 4 shows the weather box.
- New prefabs: Sign (message on entering an area, optional world label), Plateau Zone with Gate,
  Soil Hole, Planting Spot, Sun, Raft, Weather Zone, Wind Zone, plus the checklist and weather box on
  the HUD. Goal Flag is the existing exit, made yellow.

## Left to the builder

- Exact layouts, spot sizes and distances, as long as each obstacle needs its cloud.
- Tile size, which tiles make up each terrain shape, and which background suits each level
  (suggested: plains for 1-1, mountain for 1-2, rock pillars for 2-1, river for 2-2, ocean coast for
  3-1, lake country for 3-2, storm clouds for 4-1, clear sky for 4-2).
- How messages are shown on the existing HUD.
