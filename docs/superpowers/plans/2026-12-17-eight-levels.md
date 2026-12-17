# Eight Levels Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Replace the five prototype scenes with the eight levels of the January plan (1-1 to 4-2), each playing out as the run-through describes, on Tilemap terrain and backgrounds from the drive folder.

**Architecture:** New level rules that need no engine (messages, the water-cycle checklist, storm stages) are plain C# in `Assets/Scripts`, unit-tested outside Unity. New level pieces are small MonoBehaviours in the style of the existing `ErodibleRock`/`CloudPresenceGate`. Scenes, tiles and prefabs are written by a Python builder in `Tools/LevelBuilder` that copies the player, camera and HUD from the existing `Level1.unity` and adds a Grid with painted Tilemaps; a checker loads every generated file back, resolves every reference, renders a preview PNG per level and checks each obstacle needs the cloud it teaches.

**Tech Stack:** Unity 6000.4 (URP 2D, Input System, Tilemap), C#; .NET 8 SDK + NUnit for tests outside Unity; `UnityEngine.Modules` 2021.3.33 from NuGet for compile checks; Python 3 + PyYAML + Pillow + pytest for the builder.

**Spec:** `docs/superpowers/specs/2026-12-17-levels-design.md` (read it with the two Claude Docs it names: *CloudQuest Final Game Design Plan (January Version)* and *CloudQuest Game Run-Through (Final)*).

## Global Constraints

- Scene names `Level 1-1` … `Level 4-2` in `Assets/Levels`, in that build order; `Level1.unity`–`Level5.unity` deleted.
- On-screen science wording copied exactly from the run-through (quoted strings in this plan are the source).
- Clouds, keys and unlocks unchanged (`CloudScience`, `CloudCurriculum`).
- Physics layers: Ground = 3, Water = 4, Wall = 6. Terrain Tilemaps are on Ground.
- Terrain tiles: GandalfHardcore `Floor Tiles1.png` (16 px grid), 32 pixels per unit, so one tile = 0.5 world units; Grid cell size 0.5. Point filtering, no compression.
- Camera orthographic size 4 (view 8 units tall); each level 2 to 3 screens wide.
- Player jump reaches 2.55 units (jumpForce 10, gravity scale 2); from a cirrus 4.64 units; walking jump clears a gap of about 4.5 units.
- Pure-logic files use no `UnityEngine` (like `CloudScience.cs`).
- `Tools/` is outside `Assets/`, so Unity never imports it.

## Review Focus

- **A level finished without doing what it teaches** (anti-goal): every gated obstacle is taller than 2.7 units or wider than 4.8 units without its cloud, and reachable with it. Pinned by `test_obstacles_need_their_cloud` (Task 10).
- **Falling into a pit, river or flood** must respawn the player, never drop them out of the world. Pinned by `test_every_gap_has_a_fall_zone` (Task 10).
- **2-2 soil reset after a fall:** the path comes back so the learner can try trees-first. Pinned by `PlayerRespawn.Respawned` tests in Task 5 and `test_riverbank_soil_resets_on_respawn` (Task 10).
- **Order of the water cycle:** a later stage cannot tick before an earlier one, and 3-2 starts with stages 1–2 done. Pinned in Task 2.
- **A reference Unity cannot resolve** (missing fileID or guid) loads as "Missing" with no error until play. Pinned by `test_all_references_resolve` (Task 9).

---

### Task 1: Verification harness

**Files:**
- Create: `Tools/Verify/Compile/Compile.csproj`, `Tools/Verify/Compile/InputSystemStubs.cs`, `Tools/Verify/Tests/Tests.csproj`, `Tools/Verify/Tests/CloudCurriculumTests.cs`, `Tools/Verify/run.sh`, `Tools/Verify/README.md`
- Modify: `.gitignore` (ignore `Tools/Verify/**/bin/`, `Tools/Verify/**/obj/`, `Tools/Verify/.build/`)

**Interfaces:**
- Produces: `Tools/Verify/run.sh` — exit 0 when every script under `Assets/Scripts` compiles and every NUnit test passes. Later tasks add test files to `Tools/Verify/Tests/` and pure-logic sources to the `<Compile Include>` list in `Tests.csproj`.

- [ ] **Step 1:** Install the SDK: `apt-get install -y dotnet-sdk-8.0`. Check: `dotnet --version` prints `8.0.x`.
- [ ] **Step 2:** `Compile.csproj`: `netstandard2.1` class library, `LangVersion 9`, `PackageReference UnityEngine.Modules 2021.3.33`, compiling `.build/Scripts/**/*.cs` plus `InputSystemStubs.cs`. `run.sh` first copies `Assets/Scripts` to `Tools/Verify/.build/Scripts`, replacing `.linearVelocity` with `.velocity` (Unity 6 rename absent from the 2021 assemblies; document this in the README).
- [ ] **Step 3:** `InputSystemStubs.cs`: namespace `UnityEngine.InputSystem` with `Keyboard.current`, `Mouse.current`, the key and button controls the scripts use (`aKey`, `dKey`, `spaceKey`, `leftArrowKey`, `rightArrowKey`, `digit1Key`–`digit5Key`, `numpad1Key`–`numpad5Key`, `leftButton`, `rightButton`, `position.ReadValue()`), each with `isPressed` / `wasPressedThisFrame`. Get the list with `grep -ho "keyboard\.\w*\|mouse\.\w*" Assets/Scripts/*.cs | sort -u`.
- [ ] **Step 4:** `Tests.csproj`: `net8.0`, NUnit 3 + NUnit3TestAdapter + Microsoft.NET.Test.Sdk, compiling `Assets/Scripts/CloudScience.cs` and `Assets/Scripts/CloudCurriculum.cs` by relative path. Write `CloudCurriculumTests`:
  ```csharp
  [Test] public void Cirrus_UnlocksIn_1_2() => Assert.AreEqual("1-2", CloudCurriculum.UnlocksIn(CloudType.Cirrus).ToString());
  [Test] public void Rain_IsOffInWorld1() { Assert.IsFalse(CloudCurriculum.RainFallsIn(1)); Assert.IsTrue(CloudCurriculum.RainFallsIn(2)); }
  ```
- [ ] **Step 5:** Run `Tools/Verify/run.sh`. Expected: compile succeeds with 0 errors, `Passed! - Failed: 0, Passed: 2`. Fix stubs until it does; never edit game scripts to satisfy the harness.
- [ ] **Step 6:** Commit `Tools/Verify`, `.gitignore`: "Add a compile and test harness that runs outside Unity".

### Task 2: Messages, water-cycle checklist and storm stages (pure logic)

**Files:**
- Create: `Assets/Scripts/LevelMessages.cs`, `Assets/Scripts/WaterCycle.cs`, `Assets/Scripts/StormScience.cs` (+ `.meta` files with fresh guids, `MonoImporter` like `CloudScience.cs.meta`)
- Test: `Tools/Verify/Tests/LevelMessagesTests.cs`, `WaterCycleTests.cs`, `StormScienceTests.cs`

**Interfaces:**
- Produces (namespace `CloudQuest`, no UnityEngine):
  - `static class LevelMessages { const float DefaultSeconds = 4f; static void Say(string text, float now, float seconds = DefaultSeconds); static string Current(float now); static void Clear(); }` — `Current` returns `""` once `now > saidAt + seconds`; a later `Say` replaces the earlier one.
  - `enum WaterCycleStage { Evaporation, Condensation, Precipitation, Collection }`
  - `class WaterCycleChecklist { WaterCycleChecklist(WaterCycleStage first, WaterCycleStage last); bool Tick(WaterCycleStage s); bool IsTicked(WaterCycleStage s); bool LevelDone { get; } static string Label(WaterCycleStage s); }` — stages before `first` start ticked; `Tick` succeeds only for the next unticked stage; `LevelDone` when every stage up to `last` is ticked.
  - `enum StormStage { LowPressureArea, TropicalDepression, TropicalStorm, Typhoon, AfterTheStorm }`
  - `static class StormScience { static string Name(StormStage s); static string Signal(StormStage s); static float Darkness(StormStage s); static float RainShare(StormStage s); static float WindPush(StormStage s, bool exposed); }`

- [ ] **Step 1: Write the failing tests**
  ```csharp
  // LevelMessagesTests
  [Test] public void Say_ThenCurrent_ReturnsText() { LevelMessages.Clear(); LevelMessages.Say("a", 10f, 3f); Assert.AreEqual("a", LevelMessages.Current(12.9f)); }
  [Test] public void Current_AfterItsSeconds_IsEmpty() { LevelMessages.Clear(); LevelMessages.Say("a", 10f, 3f); Assert.AreEqual("", LevelMessages.Current(13.01f)); }
  [Test] public void LaterSay_Replaces() { LevelMessages.Clear(); LevelMessages.Say("a", 1f); LevelMessages.Say("b", 2f); Assert.AreEqual("b", LevelMessages.Current(2.5f)); }
  [Test] public void Clear_Empties() { LevelMessages.Say("a", 1f); LevelMessages.Clear(); Assert.AreEqual("", LevelMessages.Current(1f)); }
  // WaterCycleTests
  [Test] public void Level3_1_StartsEmpty() { var c = new WaterCycleChecklist(WaterCycleStage.Evaporation, WaterCycleStage.Condensation); Assert.IsFalse(c.IsTicked(WaterCycleStage.Evaporation)); Assert.IsFalse(c.LevelDone); }
  [Test] public void Level3_2_StartsWithFirstTwoTicked() { var c = new WaterCycleChecklist(WaterCycleStage.Precipitation, WaterCycleStage.Collection); Assert.IsTrue(c.IsTicked(WaterCycleStage.Condensation)); Assert.IsFalse(c.IsTicked(WaterCycleStage.Precipitation)); }
  [Test] public void Tick_OutOfOrder_IsRefused() { var c = new WaterCycleChecklist(WaterCycleStage.Evaporation, WaterCycleStage.Condensation); Assert.IsFalse(c.Tick(WaterCycleStage.Condensation)); Assert.IsFalse(c.IsTicked(WaterCycleStage.Condensation)); }
  [Test] public void Tick_InOrder_FinishesLevel() { var c = new WaterCycleChecklist(WaterCycleStage.Evaporation, WaterCycleStage.Condensation); Assert.IsTrue(c.Tick(WaterCycleStage.Evaporation)); Assert.IsTrue(c.Tick(WaterCycleStage.Condensation)); Assert.IsTrue(c.LevelDone); }
  [Test] public void Tick_Twice_SecondReturnsFalse() { var c = new WaterCycleChecklist(WaterCycleStage.Evaporation, WaterCycleStage.Collection); c.Tick(WaterCycleStage.Evaporation); Assert.IsFalse(c.Tick(WaterCycleStage.Evaporation)); }
  [Test] public void Label_IsNumberedName() => Assert.AreEqual("4. Collection", WaterCycleChecklist.Label(WaterCycleStage.Collection));
  // StormScienceTests
  [TestCase(StormStage.LowPressureArea, "Low-Pressure Area", "No signal")]
  [TestCase(StormStage.TropicalDepression, "Tropical Depression", "Signal No. 1")]
  [TestCase(StormStage.TropicalStorm, "Tropical Storm", "Signal No. 2")]
  [TestCase(StormStage.Typhoon, "Typhoon", "Signal No. 4")]
  [TestCase(StormStage.AfterTheStorm, "After the storm", "Signals lifted")]
  public void Words_MatchRunThrough(StormStage s, string name, string signal) { Assert.AreEqual(name, StormScience.Name(s)); Assert.AreEqual(signal, StormScience.Signal(s)); }
  [Test] public void Sky_DarkensUpToTyphoon_AndClearsAfter() { Assert.Less(StormScience.Darkness(StormStage.LowPressureArea), StormScience.Darkness(StormStage.TropicalDepression)); Assert.Less(StormScience.Darkness(StormStage.TropicalStorm), StormScience.Darkness(StormStage.Typhoon)); Assert.AreEqual(0f, StormScience.Darkness(StormStage.AfterTheStorm)); }
  [Test] public void Typhoon_PushesBackHarderThanWalking_OnlyWhenExposed() { Assert.Greater(StormScience.WindPush(StormStage.Typhoon, true), 5f); Assert.AreEqual(0f, StormScience.WindPush(StormStage.Typhoon, false)); }
  [Test] public void Depression_PushesLightlyEverywhere() => Assert.AreEqual(1.5f, StormScience.WindPush(StormStage.TropicalDepression, false));
  [Test] public void RainOnScreen_FromTropicalStorm() { Assert.AreEqual(0f, StormScience.RainShare(StormStage.TropicalDepression)); Assert.Greater(StormScience.RainShare(StormStage.TropicalStorm), 0f); Assert.AreEqual(1f, StormScience.RainShare(StormStage.Typhoon)); }
  ```
- [ ] **Step 2:** Add the three sources to `Tests.csproj`; run `Tools/Verify/run.sh`. Expected: build fails (types missing).
- [ ] **Step 3:** Implement the three files. Values: Darkness 0 / 0.3 / 0.55 / 0.8 / 0; RainShare 0 / 0 / 0.5 / 1 / 0; WindPush 0 / 1.5 / 3 / 6.5 / 0, except Typhoon unexposed = 0.
- [ ] **Step 4:** Run `Tools/Verify/run.sh`. Expected: all tests pass, scripts compile.
- [ ] **Step 5:** Commit: "Add level messages, the water cycle checklist and storm stages".

### Task 3: Wire messages, wind and respawn into existing scripts

**Files:**
- Modify: `Assets/Scripts/CloudController.cs` (`Say` and `Message` go through `LevelMessages`), `Assets/Scripts/LevelHud.cs` (`Awake` calls `LevelMessages.Clear()`; hint line reads `LevelMessages.Current(Time.time)`), `Assets/Scripts/PlayerMovement.cs`, `Assets/Scripts/PlayerRespawn.cs`, `Assets/Scripts/WaterBody.cs`, `Assets/Scripts/ErodibleRock.cs`, `Assets/Scripts/LevelExit.cs`

**Interfaces:**
- Produces:
  - `PlayerMovement.Wind { get; set; }` (float, units/s, positive = rightward), added to the horizontal velocity in `FixedUpdate` after the wall check: `move * speed + Wind`.
  - `PlayerRespawn.Respawned` — `public static event System.Action Respawned`, raised at the end of a successful `Respawn()`.
  - `WaterBody.SurfaceY` (float, world Y of the water's top edge).
  - `ErodibleRock`: `[SerializeField, TextArea] string weatheringMessage` (default empty; said once when wear starts), `[SerializeField, TextArea] string drizzleMessage = "Too light to wear down the rock. Try heavier rain."` (said when non-erosive rain lands, at most every 3 s); `public bool StartedWearing`.
  - `LevelExit`: `[SerializeField] WaterCycleTracker requires` (Task 6); while `requires != null && !requires.LevelDone` the exit is not reached and its art is drawn at 40% alpha. The flag art is tinted yellow `(1, 0.85, 0.2)`.

- [ ] **Step 1:** Make the edits. `LevelExit` refers to `WaterCycleTracker`, so add an empty `public class WaterCycleTracker : MonoBehaviour { public bool LevelDone { get { return true; } } }` in `Assets/Scripts/WaterCycleTracker.cs` now; Task 6 fills it in.
- [ ] **Step 2:** Run `Tools/Verify/run.sh`. Expected: compiles, tests pass.
- [ ] **Step 3:** Commit: "Route hints through LevelMessages and add wind, respawn and water surface hooks".

### Task 4: Signs, gates and checkpoints

**Files:**
- Create: `Assets/Scripts/Sign.cs`, `Assets/Scripts/Gate.cs`, `Assets/Scripts/Checkpoint.cs` (+ metas)

**Interfaces:**
- Produces:
  - `Sign : MonoBehaviour` — `[SerializeField] string label` (world caption drawn in `OnGUI` above the object, e.g. "PLAINS"), `[SerializeField, TextArea] string message` (said via `LevelMessages` when the player first enters), `[SerializeField] Vector2 area = (2, 3)` (centred on the object), `[SerializeField] float seconds = 5`, `[SerializeField] bool onlyWhenGrounded` (for the plateau), `[SerializeField] Gate opens` (opened on entry). Player detection: `Physics2D.OverlapBoxAll` and `GetComponent<PlayerMovement>()`, like `LevelExit`. `PlayerMovement` gains `public bool Grounded` (read-only) for `onlyWhenGrounded`.
  - `Gate : MonoBehaviour` — `[SerializeField] Collider2D barrier; [SerializeField] SpriteRenderer art; public bool IsOpen; public void Open()` — collider off at once, art sinks by its height over 0.6 s then hides.
  - `Checkpoint : MonoBehaviour` — `[SerializeField] Vector2 area`; on player entry sets the player's `PlayerRespawn` spawn point to this transform. `PlayerRespawn` gains `public void SetSpawn(Transform point)`.

- [ ] **Step 1:** Implement; `OnDrawGizmos` draws each area so it can be placed in the editor.
- [ ] **Step 2:** Run `Tools/Verify/run.sh`. Expected: compiles.
- [ ] **Step 3:** Commit: "Add signs, gates and checkpoints".

### Task 5: World 2 pieces: soil hole and planting spots

**Files:**
- Create: `Assets/Scripts/SoilHole.cs`, `Assets/Scripts/PlantingSpot.cs` (+ metas)
- Modify: `Assets/Scripts/LooseSoil.cs`

**Interfaces:**
- Consumes: `ErodibleRock.HasEroded`, `ErodibleRock.StartedWearing`, `LevelMessages.Say`, `PlayerRespawn.Respawned`.
- Produces:
  - `SoilHole : MonoBehaviour` — `[SerializeField] ErodibleRock source; [SerializeField] Collider2D fill; [SerializeField] SpriteRenderer soil; [SerializeField] SpriteRenderer sprout; [SerializeField, TextArea] string erosionMessage = "Erosion: rainwater carries the pieces away."; [SerializeField, TextArea] string formationMessage = "Soil formation."; [SerializeField] float travelSeconds = 1.6f; public bool Filled`. When `source.HasEroded`: says the erosion message, sends grit (`SpriteParticles.Debris`) in an arc from the rock to the hole over `travelSeconds`, then enables `fill`, grows `soil` and pops `sprout`, says the formation message.
  - `PlantingSpot : MonoBehaviour` — `[SerializeField] Vector2 area = (1, 1.4); [SerializeField] SpriteRenderer marker; [SerializeField] SpriteRenderer tree; [SerializeField] LooseSoil ground; public bool Planted`. Left-click inside `area` (Input System `Mouse.current`, `Camera.main.ScreenToWorldPoint`) plants: tree grows from scale 0 over 0.5 s, marker fades. While `ground != null && ground.HasWashedAway` the spot hides and `Planted` resets to false.
  - `LooseSoil` additions: `[SerializeField] PlantingSpot[] roots; [SerializeField, TextArea] string heldMessage = "The roots hold the soil."; [SerializeField, TextArea] string washedMessage; [SerializeField] bool resetWhenPlayerRespawns; public void ResetSoil()`. Erosive rain is ignored (heldMessage said, at most every 3 s) when `roots.Length > 0` and all are planted. `ResetSoil` restores position, colour, renderer, collider and clears `absorbed`/`HasWashedAway`; subscribed to `PlayerRespawn.Respawned` in `OnEnable` when `resetWhenPlayerRespawns`.

- [ ] **Step 1:** Implement.
- [ ] **Step 2:** Run `Tools/Verify/run.sh`. Expected: compiles.
- [ ] **Step 3:** Commit: "Add the soil hole and planting spots for World 2".

### Task 6: World 3 pieces: sun, vapor, raft, lake and checklist

**Files:**
- Create: `Assets/Scripts/Sun.cs`, `Assets/Scripts/VaporTrail.cs`, `Assets/Scripts/Raft.cs`, `Assets/Scripts/LakeOutflow.cs` (+ metas)
- Modify: `Assets/Scripts/WaterCycleTracker.cs` (replace the Task 3 stand-in)

**Interfaces:**
- Consumes: `WaterCycleChecklist`, `WaterCycleStage`, `CloudController.Place(CloudSpot, CloudType, bool)`, `CloudSpot.IsEmpty`, `WaterBody.Rise/IsFull/SurfaceY`.
- Produces:
  - `WaterCycleTracker : MonoBehaviour` — `[SerializeField] WaterCycleStage firstStage, lastStage; public bool Tick(WaterCycleStage s)` (says `"✓ " + Label(s)` on success); `public bool LevelDone`; `OnGUI` draws the checklist panel top right, one line per stage, `[✓]` or `[ ]`.
  - `Sun : MonoBehaviour` — `[SerializeField] CloudSpot blocker; [SerializeField] SpriteRenderer art; public bool Shining` (true once `blocker` is empty after `Start`); dim at 45% while blocked, rays (pulsing `CloudFx.SoftDot`) while shining.
  - `VaporTrail : MonoBehaviour` — `[SerializeField] Sun sun; [SerializeField] WaterCycleTracker tracker; [SerializeField] float sourceWidth = 4; [SerializeField] CloudSpot target; [SerializeField] CloudController clouds; [SerializeField] CloudType forms = CloudType.Cumulus; [SerializeField] float riseSeconds = 2.5f, driftSeconds = 3.5f`. While the sun shines, vapor dots rise from the strip at this transform and drift to `target`; first dot ticks Evaporation; after `riseSeconds + driftSeconds` calls `clouds.Place(target, forms, true)` once and ticks Condensation.
  - `Raft : MonoBehaviour` — `[SerializeField] WaterBody water; [SerializeField] float floatOffset = 0.1f`; kinematic `Rigidbody2D`, `MovePosition` to keep its bottom at `water.SurfaceY - floatOffset` in `FixedUpdate`.
  - `LakeOutflow : MonoBehaviour` — `[SerializeField] WaterBody lake; [SerializeField] WaterCycleTracker tracker; [SerializeField] float precipitationRise = 0.3f; [SerializeField] SpriteRenderer river; [SerializeField] float flowSeconds = 2f`. Ticks Precipitation once `lake.Rise >= precipitationRise`; when `lake.IsFull`, grows `river` (tiled sprite width from 0 to full, from the lake toward the ocean) over `flowSeconds`, then ticks Collection.

- [ ] **Step 1:** Implement.
- [ ] **Step 2:** Run `Tools/Verify/run.sh`. Expected: compiles.
- [ ] **Step 3:** Commit: "Add the sun, vapor, raft, lake outflow and water cycle checklist for World 3".

### Task 7: World 4 pieces: storm track and wind

**Files:**
- Create: `Assets/Scripts/StormTrack.cs`, `Assets/Scripts/WindArea.cs` (+ metas)

**Interfaces:**
- Consumes: `StormScience`, `StormStage`, `PlayerMovement.Wind`.
- Produces:
  - `WindArea : MonoBehaviour` — `[SerializeField] Vector2 area; public bool Contains(Vector2 point)`; draws leftward wind streaks (`CloudFx.Streak`) inside its area.
  - `StormTrack : MonoBehaviour` — `[SerializeField] PlayerMovement player; [SerializeField] float[] stageStartX; [SerializeField] StormStage[] stages; [SerializeField] SpriteRenderer[] sky; [SerializeField] WindArea[] exposed; [SerializeField] Camera view`. Each `FixedUpdate`: stage = last entry whose `stageStartX <= player x`; `player.Wind = -StormScience.WindPush(stage, any exposed.Contains(player))`; sky renderers tinted toward `(0.25, 0.28, 0.35)` by `Darkness`; screen rain particles around the camera at `RainShare`. `OnGUI`: weather box top right with "Weather", `Name(stage)`, `Signal(stage)`.

- [ ] **Step 1:** Implement.
- [ ] **Step 2:** Run `Tools/Verify/run.sh`. Expected: compiles.
- [ ] **Step 3:** Commit: "Add the storm track and wind areas for World 4".

### Task 8: Tile and background imports

**Files:**
- Create: `Tools/LevelBuilder/assets.py`, `Tools/LevelBuilder/unity_ids.py`; generated `Assets/Tiles/Terrain/*.asset` (+ metas)
- Modify (generated): `.meta` of `Floor Tiles1.png`, `Other Tiles1.png`, `GandalfHardcore Water Tiles sheet.png`, `sun.png`, `Tree1.png`, `Decor.png` (only if signs are taken from it), and the eight chosen backgrounds

**Interfaces:**
- Produces:
  - `unity_ids.internal_id(name) -> int` and `sprite_id(internal_id) -> str` (same scheme as the Warrior re-slice: SHA-1 of the name; sprite ID is the reversed hex of the ID + `0800000000000000`); `unity_ids.new_guid(name) -> str` (MD5 hex of the path, so reruns are stable).
  - `assets.slice_grid(png, cell, ppu, names)` rewrites a texture meta as Multiple sprites (same YAML layout the Warrior meta uses), point filter, no compression.
  - `assets.TILES: dict[str, TileRef]` — named tiles per terrain style (`green`, `autumn`) × piece (`top_left`, `top`, `top_right`, `left`, `fill`, `right`, `bottom_left`, `bottom`, `bottom_right`, `thin_left`, `thin`, `thin_right`) plus `water_top`, `water`, `plank`. `TileRef(guid, sprite_file_id)`. Tile assets: `MonoBehaviour` with `m_Script: {fileID: 13312, guid: 0000000000000000e000000000000000, type: 0}`, `m_Sprite`, white `m_Color`, identity `m_Transform`, `m_Flags: 1`, `m_ColliderType: 2` (grid) for terrain, `0` for water.
  - `assets.BACKGROUNDS: dict[str, SpriteRef]` for `1-1` Summer2, `1-2` nature_3, `2-1` nature_7, `2-2` Summer3, `3-1` nature_8, `3-2` Summer7, `4-1` Summer8, `4-2` Summer4 (576×324 versions, `PPU 36` so 324 px = 9 units, covering the 8-unit view).

- [ ] **Step 1: Write the failing test** `Tools/LevelBuilder/test_assets.py::test_tiles_slice_on_the_16px_grid`: for every `TileRef`, the sprite rect in its meta has width and height 16 and x, y multiples of 16; `test_tile_assets_point_at_real_sprites`: each `.asset` file's `m_Sprite` fileID is in its texture's `nameFileIdTable`.
- [ ] **Step 2:** Run `python3 -m pytest Tools/LevelBuilder/test_assets.py -q`. Expected: fails (module missing).
- [ ] **Step 3:** Implement; pick the 9-slice cells by looking at `Floor Tiles1.png` with a 16 px grid overlay (the green 6×6 block at tiles x 0–5, y 0–5; autumn at y 12–17; thin platform at x 12–17, y 10–11).
- [ ] **Step 4:** Run the tests. Expected: pass.
- [ ] **Step 5:** Commit: "Import the drive folder's terrain tiles and backgrounds".

### Task 9: Level builder core, checker and preview renderer, with Level 1-1

**Files:**
- Create: `Tools/LevelBuilder/scene.py` (YAML document writers), `Tools/LevelBuilder/template.py` (copies Main Camera, Global Light 2D, Player and Level objects from `Assets/Levels/Level1.unity` with fresh fileIDs), `Tools/LevelBuilder/terrain.py` (shapes → tile cells), `Tools/LevelBuilder/levels/world1.py`, `Tools/LevelBuilder/build.py`, `Tools/LevelBuilder/render.py`, `Tools/LevelBuilder/cloud_geometry.py`, `Tools/LevelBuilder/test_levels.py`, `Tools/LevelBuilder/README.md`; generated `Assets/Levels/Level 1-1.unity` (+ meta)

**Interfaces:**
- Consumes: `assets.TILES`, `assets.BACKGROUNDS`, `unity_ids`.
- Produces:
  - `terrain.Terrain(style)` with `.block(x0, y0, x1, y1)` (solid area in tile cells, auto 9-slice edges), `.platform(x0, x1, y)` (thin tiles), `.water(x0, x1, y0, y1)`; `.cells() -> dict[(x, y), TileRef]`.
  - `scene.Scene(name)` with `.add_object(name, pos, components, parent=None, layer=0) -> ObjectRef`, component builders `sprite(...)`, `box(...)`, `behaviour(script_name, fields)`, `tilemap(cells, collider=True)`, `grid(cell=0.5)`; `.write(path)`. Script guids read from `Assets/Scripts/<Name>.cs.meta`.
  - `levels.world1.level_1_1(s: Scene)` and later `level_1_2`, etc., each also returning a `LevelFacts` (obstacles with the cloud each needs, gaps, spots) for the checker.
  - `build.py [--only 1-1]`: writes the scenes and updates `ProjectSettings/EditorBuildSettings.asset`.
  - `render.py <scene>` → `Tools/LevelBuilder/previews/<scene>.png`, drawing tiles, sprites, spots (white/blue boxes), signs' labels, player and flag.
  - `cloud_geometry.deck_top(cloud_type, spot_y) -> float`, ported from `Cloud.SizeOf`, `DeckShape`, `DeckOf` and `Baseline` in `Assets/Scripts/Cloud.cs` (cite the line numbers in a comment).

- [ ] **Step 1: Write the failing tests** in `test_levels.py`, parametrised over the scenes `build.py` knows:
  - `test_all_references_resolve`: every `{fileID: N}` with no guid is a document in the same file; every `{fileID, guid}` names an existing asset whose meta (or, for sprites, `nameFileIdTable`) has that fileID; built-in guids `0000000000000000e000000000000000` / `…f000…` are allowed.
  - `test_scripts_exist`: every `m_Script` guid matches a `.cs.meta` in `Assets/Scripts` or a package guid already used by `Level1.unity`.
  - `test_level_has_one_player_exit_and_progress`: exactly one `PlayerMovement`, one `LevelExit`, one `LevelProgress` whose `world`/`level` match the scene name.
  - `test_obstacles_need_their_cloud`: for each obstacle in `LevelFacts`, height above the approach > 2.7 or gap > 4.8 without the cloud, and with the cloud on its spot `deck_top` − approach ≤ 2.4 and obstacle top − `deck_top` ≤ 2.4 (cirrus: ≤ 4.4).
  - `test_every_gap_has_a_fall_zone`: every column with no ground under the player's path has the level's `FallZone` below it (`below` above the lowest tile − 1).
  - `test_level_fits_two_to_three_screens`: camera `levelRightEdge − levelLeftEdge` between 28.4 and 42.7 (2–3 × 14.2).
- [ ] **Step 2:** Run `python3 -m pytest Tools/LevelBuilder -q`. Expected: fails (no builder).
- [ ] **Step 3:** Implement the builder and Level 1-1 as in the spec: PLAINS label at the start; two small hills (Sign message "Bohol's Chocolate Hills are famous hills."); a big hill > 2.7 high with a white spot before it; a valley with a river > 4.8 wide, its long white spot (width ≥ valley) for the stratus; a VILLAGE with houses/trees from the drive (`Tree1.png`) and Sign message "The river gives water to the village and its plants."; yellow flag. Labels: PLAINS, HILLS, BIG HILL, VALLEY, RIVER, VILLAGE. Green tiles; Summer2 background as a child of Main Camera.
- [ ] **Step 4:** Run the tests and `python3 Tools/LevelBuilder/render.py "Level 1-1"`; look at the PNG. Expected: tests pass; the preview shows the run-through's sketch left to right.
- [ ] **Step 5:** Commit: "Add the level builder and Level 1-1".

### Task 10: Remaining seven levels

**Files:**
- Create: `Tools/LevelBuilder/levels/world2.py`, `world3.py`, `world4.py`; generated `Assets/Levels/Level 1-2.unity` … `Level 4-2.unity`, prefabs `Assets/Prefabs/Level Pieces/{Sign,Gate,Soil Hole,Planting Spot,Sun,Raft,Wind Area,Checkpoint,Goal Flag,Water}.prefab`
- Modify: `Tools/LevelBuilder/levels/world1.py` (add 1-2), `Tools/LevelBuilder/test_levels.py`
- Delete: `Assets/Levels/Level1.unity` … `Level5.unity` (+ metas), after `template.py` is changed to read its template from a copy kept at `Tools/LevelBuilder/template/Level1.unity`

Level contents (all messages verbatim):
- **1-2:** Sign "Find the plateau to open the gate." at the start; hill, pointed mountain (label MOUNTAIN, Sign "This is a mountain: pointed top. Not the plateau. Keep looking!"), flat-topped plateau reachable only from a cirrus on a blue spot (plateau top − cumulus deck > 2.7); plateau Sign with `onlyWhenGrounded` "You found the plateau! A plateau is high land with a flat top." opening a Gate in front of the flag.
- **2-1:** cliff with a tunnel blocked by an `ErodibleRock` (taller than 2.7) with `weatheringMessage` "Weathering: rain wears down the rock." under a white spot; a hole past the rock (gap > 4.8, FallZone below) with a `SoilHole` watching the rock; autumn tiles, nature_7 background.
- **2-2:** an `ErodibleRock` then a `LooseSoil` path over a river (river gap > 4.8 without the soil), three `PlantingSpot`s on the soil (`ground` = the soil, soil `roots` = the three, `resetWhenPlayerRespawns` on, `washedMessage` "No roots to hold it: the soil washed into the river."); one long white spot whose nimbus rain column covers both the rock and the whole soil path.
- **3-1:** ocean `WaterBody` at the left, `Sun` with a white spot starting with a Stratus (`startsWithCloud`), `VaporTrail` from the ocean to a white spot over a lake that the formed cumulus lets the player cross; `WaterCycleTracker` Evaporation→Condensation; exit `requires` the tracker.
- **3-2:** lake `WaterBody` (`evaporationRate` 0, `floodDepth` above `maxRise`) with a `Raft`; white spot over the lake starting with a Cumulus; `LakeOutflow` river sprite toward the ocean at the left; ledge whose top is reachable from the raft only when the lake is full; `WaterCycleTracker` Precipitation→Collection; exit `requires` it.
- **4-1:** `StormTrack` stages at x = start, ⅓, ⅔ and the road split (Low-Pressure Area, Tropical Depression, Tropical Storm, Typhoon); Sign "Before a tropical cyclone, the sky becomes cloudy and the wind gets stronger." near the start; a tall cliff (> 2.7 above the cumulus deck) with a white spot for cumulus → cumulonimbus; after the cliff an upper open coastal road inside a `WindArea` with Sign label "Unsafe at Signal No. 3 and higher." and a lower sheltered inland road behind a hill leading to the flag.
- **4-2:** `StormTrack` with one stage AfterTheStorm; Sign "The sky clears and the signals are lifted." at the start; a flooded road (`WaterBody` already above `floodDepth`) crossed on a stratus over a long spot; a fallen tree (Wall layer, > 2.7 tall) with a white spot for a cumulus step; a small landslide pile (< 2 high); Sign near the flag "After a tropical cyclone, the weather calms down, but floods, landslides and damage may remain."

- [ ] **Step 1: Write the failing tests** (added to `test_levels.py`): `test_build_order` (EditorBuildSettings lists exactly the eight scenes in order); `test_plateau_gate_blocks_flag` (1-2's Gate barrier spans the only path to the flag); `test_rain_covers_rock_and_soil` (2-2: nimbus rain column from `cloud_geometry` over the spot covers the rock's and the soil's x ranges); `test_riverbank_soil_resets_on_respawn` (2-2 soil has `resetWhenPlayerRespawns: 1` and three roots); `test_world3_exit_needs_checklist` (3-1, 3-2 `LevelExit.requires` set; tracker stages 3-1 Evaporation→Condensation, 3-2 Precipitation→Collection); `test_storm_stages_in_order` (4-1 four stages with rising start x; 4-2 one stage AfterTheStorm); `test_coastal_road_is_windy_and_inland_road_reaches_flag` (4-1: the WindArea covers the upper road; the flag sits at the end of the lower road); `test_prefabs_reference_resolve` (same check as scenes, over the ten prefabs).
- [ ] **Step 2:** Run `python3 -m pytest Tools/LevelBuilder -q`. Expected: the new tests fail.
- [ ] **Step 3:** Implement the seven levels, the prefabs and the build-settings update; move the template; delete the five old scenes.
- [ ] **Step 4:** Run `python3 -m pytest Tools/LevelBuilder -q`, `Tools/Verify/run.sh`, and render all eight previews. Expected: all pass; each preview matches its run-through sketch.
- [ ] **Step 5:** Commit: "Build the remaining seven levels and their prefabs".

### Task 11: Hand-over

**Files:**
- Modify: `Tools/LevelBuilder/README.md` (how the scenes were made; edit them in Unity from now on, rerunning the builder overwrites them)

- [ ] **Step 1:** Run every check once more: `Tools/Verify/run.sh && python3 -m pytest Tools/LevelBuilder -q`. Expected: all pass.
- [ ] **Step 2:** Push the branch. Send the user the eight preview PNGs and a play-test checklist: open each level, play it, and note anything that does not load, look right or play as the run-through says.
- [ ] **Step 3:** Commit and push: "Document the level builder and hand over for play-testing".
