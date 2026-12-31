# Cloud bending: design

## Why

The clouds should feel like the warrior's own power, the way bending looks in
*Avatar: The Last Airbender*. Today a click makes a cloud pop up on its spot
and the warrior does not react. This is a look of our own in that spirit: no
characters, symbols, names, music or art from the show.

## What the player sees

1. **Stance.** On a click the warrior turns to the spot, mist winds up around
   him, and he raises an arm, then thrusts at the spot. In the air he raises
   both arms. While running, his legs keep running.
2. **Stream.** Two twisting ribbons of mist fly from his hand to the spot.
3. **The cloud's own move:**
   - Cumulus: puffs roll inward into a ball.
   - Stratus: a flat ribbon sweeps across the spot.
   - Cirrus: thin, fast streaks shoot upward.
   - Nimbus: dark mist and droplets are pulled together.
   - Cumulonimbus: he lifts, and a spiral climbs with the tower. Changing it
     back winds the spiral down.
4. **Removing.** He pulls his arm back; the cloud splits and streams away.

## What does not change

Keys, spots, unlocks, hints, rain, the time a cloud takes to form and when it
can be stood on. Clouds the level makes itself (the ones it opens with, and
vapor condensing in 3-1) are nature's work, so nobody bends them.

## Approaches

- **Chosen: one bender that joins the player when a level starts.** A prefab in
  `Assets/Resources`, so no level scene changes and edits made in Unity are safe.
- Adding it to the player in all eight scenes: easier to see in the Hierarchy,
  but it rewrites scenes that are now edited in Unity.
- A new Animator state for the pose: the usual Unity way, but it needs run,
  stand and air versions wired by hand, and it could disturb the jump the user
  asked to keep.

## Parts

- `Bending.cs`: every position, size and time, as plain C# with unit tests.
- `CloudBender.cs`: draws what `Bending` says and puts the pose on the warrior.
- `Warrior Bending.png`: the drive's warrior swinging, with the sword and its
  arc painted out, standing and on the run's legs.
- `Tools/LevelBuilder/bender.py`: writes that sheet and the prefab. It never
  touches a level.
- Small hooks in `CloudController`, `Cloud` and `PlayerMovement`.

Unity cannot run where this is made. A preview is drawn from the numbers
`Bending.cs` itself produces, and the feel is judged in the user's play-test.
