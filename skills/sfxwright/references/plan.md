# Planning a sound list

Ask only what changes the list: medium, platform and memory limit, style, hero sounds, commercial or not, deadline. One event per file.

## From a game

Give each sound a job before it gets a file: feedback (did my action land), mood, space (where am I, how big), identity (whose sound is this) or pacing (what is about to happen). An object with no job gets no sound; a list that sounds everything turns to clutter. Sounds placed in 3D ship mono: the engine pans and attenuates them, and a stereo file built wide can cancel when summed, so run `check --mono` (on by default for `spatial: 3D`). Before handover, fire each event fast and over and over (kick one crate ten times, spam the button) to find the events that need a `max_instances`, a `priority` or a cooldown. Zdanowicz and Bambrick, *The Game Audio Strategy Guide* (Routledge, 2020, ch. 3 and 8): practitioner advice, book rule, unverified except the mono check.

List by category with `event`, `trigger`, `kind`, `spatial`, `priority`, `max_instances`. Mark hero sounds; they earn the budget. For each subcategory ask: would a player notice if this axis went away, is it heard often enough to pay for itself, can a parameter do it instead of a file? `sfx.py plan` prints the three shapes side by side. Tiers for repeated actions: soft, medium, large, over the top, each close and far when distance matters.

Mark what each event tells the player. A warning (an enemy closing in, a boulder rolling nearer and louder), a confirmation or a direction to look must stay audible over the mix and distinct from its neighbours, and if the game must play muted (phones in public), each needs a visual twin. Say how each event moves: fixed (a cutscene), adaptive (follows game state or a timer, such as birds by day and crickets at night) or interactive (the player sets it off, such as a sword swing). Record a dry source once and let the engine add the room per location instead of a file per room. Name impacts by object and material, such as `sword_wood_impact01`, so missing pairs show. A game played for tens of hours needs more variants of its often-heard sounds than a short one. Collins, *Game Sound* (MIT, 2008, ch. 5 and 7): taken from 2000s practice, so check it against current middleware.

For a player who cannot see the screen the twin runs the other way: an object the player must find or use gets a sound of its own placed on it (a short loop that belongs to the world), and a touch screen can let the player drag a finger across it to hear what lies under the finger. Make the informational sounds one class the player can learn: keep them consistent, and give the class a focused frequency range of its own, or a wider stereo spread for sounds the engine does not place, so it stands out of the mix while still sounding part of the world. Östblad, interview in Designing Sound (2016): one designer's practice from playtests of a blind-accessible adventure game, not measured.
<!-- harvestwright: designingsound-procedural-2 https://designingsound.org/2016/08/29/accessible-gameplay-for-blind-and-sighted-players-an-interview-with-per-anders-ostblad/ tier - 2026-12-21 -->

Tune melodic pickups and UI one-shots to the score's key (a root with its fifth under it), and let a burst of pickups climb in steps; a note a semitone or tritone off the key sticks out of the mix. A row of pickups grabbed faster than each one rings needs a `max_instances` or a steal rule. Let `priority` double as the cut order when memory runs short or the game is ported to a low-end phone, and log estimated against actual time per asset so the next estimate improves. Zizza, *Game Audio Fundamentals* (Focal, 2023, ch. 8 and 11): one designer's practice.

### Priorities and the voice pool

Set `--priority` from 0 to 100, higher wins, or `high` (80), `medium` (50), `low` (20). A starting order from Damian Kastbauer ("Game Audio: Set Your Priorities", 2011), one designer's list, to change per game: dialogue that matters 95; music, HUD and UI 90; the player's voice 85 and effects 80; boss 75; vehicles, weapons and explosions 65; NPC effects and voices 60; foley 55; physics debris 50; ambience 45. Unity counts the other way: 0 is the most important, 256 the least.

Then test it: have the game write a CSV line `t,id` (seconds, the sound's `id`) at each play call through its busiest minute and run `SFX voices sounds.json --log calls.csv --pool 32`. It lists what each sound loses, to the pool and to its own `max_instances`, flags any loss at priority 80 or more (`PROTECTED_LOST`), and gives the smallest pool that drops nothing (`pool_to_lose_nothing`) and the smallest that drops nothing protected (`pool_to_keep_protected`). A loop needs a `dur` in the log, or it counts as playing to the end. Run it again with the low-end device's pool. When a sound you need is lost, cap the crowd first (`--max-instances` on debris, foley and hits): that also stops the stutter of one blade dragging through one object. It models the pool only, not distance culling or virtual voices.
<!-- harvestwright: lost-chocolate-lab http://blog.lostchocolatelab.com/ tier - 2026-12-22 -->

## From a film cut

Spot against locked picture: `at_s`, `sync_point_s` (the moment inside the file that lands on the frame) and `sync_class`: `tight` for hits you can see, `loose` for near-sync, `bed` for backgrounds. Spend on what a viewer can see: a bed plus sold hits beats every footstep equal. Set `role`: hard, background, foley, design. Work order when others hold those tracks: dialogue, music, backgrounds, then hard effects. Picture means 48 kHz. Sync limit starts at 1 frame for tight hits, 2 for near-sync; a practitioner figure to test by eye. Late forgives more than early: one frame late passes, two is seen by many, three by most, while one frame early already feels wrong, so round toward late and never pre-shift for the speed of sound. Fixing sync, shift the whole run first, then move only the hits that draw the eye; snapping every step to its frame makes a stiff, kneeless walk. In a busy prop (gun handling, saddle), sync the one moment where eye and ear meet. Under a song or loud score keep only the prominent foley; match its style to the picture (lifelike for realistic animation, sparse and illustrative for a sketchy style). A recurring character can carry a signature sound.

Sound and picture fuse at a sync point almost whatever the sound is, so for a tight hit judge timing and isolation before a literal match: one clear sound per visible action binds, and a louder one binds harder. Choose how much material detail each sound carries (friction, grit, unevenness): more makes the scene tangible, less makes it abstract, and either can be right. A loud event in a real room also changes colour, rings the room and rattles nearby things; a big boom with none of that reads clean and detached. Check the cut by watching it silent, listening without picture, then both, and list what you hear but do not see and see but do not hear. Chion, *Audio-Vision* (2019 ed., ch. 3, 5, 9): theory argued from film examples, untested on generated sound.

When a sound starts and stops is your decision, not the picture's. An off-screen sound, a start before its source appears and a carry over the cut cannot be read from the image, so a video-to-sound model misses them. Write those times in the plan and generate one stem at a time (background, crowd, hard effects, foley). In one test on film material, stems made separately and summed came closer to the real mixes than a track made in one go (StemCue, arXiv:2612.17710; its model is not public).

## From a description

Write the list anyway, even for three sounds, so the files have a home.

## Question each sound

A lone effect with nothing around it (one car in an otherwise silent street) reads as an effect. Either build the world that makes it ordinary (other cars pass now and then) or cut it. Decide how far the world reaches: next room, building, street, and what each ring adds. Name foreground, middle and background: a bed with a clear foreground voice implies a person who is not there. Spend accuracy where a sound is prominent; a familiar wrong sound can beat an accurate unfamiliar one. Fry (2019), theatre practice and stated as opinion.

## Footsteps

The brief needs character, weight shift, shoe and exact surface. For the player on a budget project, plan 6 to 8 takes per surface; NPCs can share a set per group (book rule, unverified). Plan single hits per surface, then a sequence. Mix footfall kinds in one walk (some heel-toe, some flat, a scuff, a weight shift): all flat or all heel-toe sounds performed. One or two walkers on screen get per-step sync; three or more get one group footstep bed matched to surface, pace and room, with only a lead step synced where it draws the eye (Murch, *Suddenly Something Clicked*, ch. 21; book rule, unverified). A prop pickup may be heard where life is silent, but keep the scrape short.

## Foley and cloth

One low cloth track following movement; special garments apart. Excess gets cut, so keep it quiet. In a mixed prop layer, metal leads by accident: read each layer's peak.

Work foley one kind at a time through the cut, scene by scene, not sound by sound: a footsteps pass with shoes picked per character, then a props pass for what the actors handle, then a cloth pass. For a record route, add the sounds to the list in that order, so `record-sheet` prints them by pass. A foley stage records interiors on a close and a room microphone and balances the two for perspective, and exteriors on the close microphone alone: the direct-to-room balance of [Force and distance](#force-and-distance). Body, "Foley 101: A Crash Course" (SoundGirls, 2019): one foley mixer's account of her studio, no measurements.
<!-- harvestwright: foley-101 https://soundgirls.org/foley-101-a-crash-course/ tier - 2026-12-07 -->

## Force and distance

- **Louder is brighter:** a force axis must change the spectrum, not only the gain; harder hits have more highs. Check with `set --force` (Boulanger ed., *The Csound Book*, ch. 6).
- **Distance is the dry-to-reverb ratio:** farther means less direct sound against the same room, not just less gain; room size is the spacing of the early reflections (ch. 23). Width from a channel delay stays under about 10 ms, or it splits into an echo (`check` flags HAAS_ECHO, ch. 25).
- **Reverb is a mix return, not baked in:** variations stay dry and the game or mix sends them to one shared reverb; bake the room only into a fixed-space one-shot. A reverb per event instance was the CPU spike in Lanham, *Game Audio Development with Unity 5.X*, ch. 11.
- **Run a live model only where it is heard:** a runtime synth model costs CPU per voice, and models differ in cost where sample voices do not. Plan it for the nearest instance, or the one that must never repeat. For a crowd of one source (a horde, a squad's footsteps), render takes from the same recipe (`synth RECIPE --takes 8 --seed N`, `patch randomize --seed N`), play those from a random container, and hand only the closest instance to the live model; one model both ways keeps them matching. A bed masked by the action needs no model: layered takes with pitch, volume and filter variation will do. Judge a procedural sound on its cost as well as its sound (Fournel and Roth, Designing Sound, 2012 and 2014).
<!-- harvestwright: designingsound-procedural https://designingsound.org/2012/06/04/procedural-audio-an-interview-with-nicolas-fournel/ tier - 2026-12-15 -->

## Scene plans

For a stereo trailer or cinematic pass (a fly-by, an approach, a door across the room), write the motion as data and render it: `SFX scene --plan scene.json --out scene.wav [--report r.json] [--sr 48000] [--width 0.7]`. Game sounds stay dry and mono for the engine to place.

```
{"duration": 4, "room": "moderate",
 "sources": [{"file": "engine.wav", "keys": [[0, 90, 0, 1], [2, 0, 0, 2], [4, -90, 0, 4]],
              "gain_db": 0, "send_db": -12, "active": [0, 4], "loop": true}]}
```

- Keys are `[t, az_deg, el_deg, dist_m]`, interpolated in a straight line between keys and held past the ends; one key is a static source. Positive azimuth is left. Stereo cannot tell front from back: az 0 and 180 both sit centre.
- Rooms: `dry` 0.22 s, `moderate` 0.5 s, `reverberant` 1.0 s RT60, `outdoor` none (band midpoints from the room classes of AMBIT, arXiv:2610.34415); `"rt60": s` overrides, and `0` or `null` is dry in every room. The output runs one RT60 past `duration` so the tail is not cut.
- Per source: equal-power pan, gain 1/d past 1 m (4 m is 12 dB under 1 m), an air low-pass from 20 kHz at 1 m to 6 kHz at 50 m, and a reverb send that does not fall with distance, so far reads as far.
- `"doppler": true` (per source, or for the whole plan) adds propagation delay, distance over 343 m/s. A source sounds late at distance (34 m is 0.1 s), and one moving at radial speed v shifts pitch by c/(c-v) coming and c/(c+v) going, within 1% in the tests (Reiss and McPherson, *Audio Effects*, ch. 10). It is off by default, so older plans render as before. Use it for pass-bys built from a steady loop; a recorded pass-by already has its Doppler.
- The reverb return is one mono tail plus an all-pass side signal above 1 kHz, so L and R carry the same energy per band. Separate noise tails per channel pull a centred tone sideways. A steady tone above 1 kHz can still sit up to about 2 dB off centre from interference with the direct sound; that is a room effect, not a bug.
- One place, one room: use the same `room` for every shot in a place and change it only when the scene moves. Makers of video sound models rarely do. A system that generates each source dry and gives every place its own room response matched the sound of two shots in the same place in 75 % of the clips, against 42 to 59 % for the others, and eleven listeners preferred it (3.5 of 5 against 2.9; RoomSFX, arXiv:2612.09564).
- The report gives L/R dB (above 0 is left) and level per 0.5 s for the mix and per source, and `trim_db` when the mix was pulled under -1 dBFS peak. Check that a fly-by's L/R falls steadily before listening.

### Heard from a camera or a head

When the picture has a camera that moves, do not type keys: give the scene the camera's track and leave the sounds where they are in the world. Eight well-placed keys a source still miss the bearing by 2 to 19 degrees RMS on three test paths; the track is within 0.3 on the same ones, and one track serves every source.

```
{"duration": 6, "listener": {"file": "cam.csv", "fps": 24},
 "sources": [{"file": "robin.wav", "pos": [17, -7, 9], "loop": true},
             {"file": "cart.wav", "path": [[0, 4, 2, 0], [6, 30, 2, 0]]},
             {"file": "breath.wav", "keys": [[0, 0, 0, 1]]}],
 "events": [{"name": "jay", "files": ["jay1.wav", "jay2.wav"], "rate_per_min": 10, "pos": [-30, 34, 13]}]}
```

- **The track** has one row per film frame, row 0 at 0 s: `px py pz` the camera's place, `rx ry rz` its right-hand axis, `fx fy fz` its forward axis. CSV with that header (a `frame` column is allowed), or JSON `{"fps": 24, "frames": [[9 numbers], ...]}`. With the two axes no quaternion order, up axis or handedness has to be known. Everything stays in the axes and units of the program it came from, the sources too; `"metres_per_unit": 0.01` for centimetres.
- **Export from Blender** (run in 5.3; follows cameras bound to markers; multiply by `s.unit_settings.scale_length` through `metres_per_unit`):

```python
import bpy, csv
s = bpy.context.scene
with open("cam.csv", "w", newline="") as f:
    w = csv.writer(f)
    w.writerow("frame px py pz rx ry rz fx fy fz".split())
    for n in range(s.frame_start, s.frame_end + 1):
        s.frame_set(n)
        m = s.camera.matrix_world
        w.writerow([n, *m.translation, *m.col[0].xyz, *(-m.col[2].xyz)])
```

- **From polywright:** the `camera.json` of `pw.py camplan`, `crowd` or `duel` is read as it is: `"listener": "camera.json"`. It brings its own fps, and the sources use that scene's coordinates.
- **From an engine**, per rendered frame (names from their manuals, not run here): Unity `transform.position`, `.right`, `.forward`; Godot `global_position`, `global_basis.x`, `-global_basis.z`; Unreal `GetActorLocation`, `GetActorRightVector`, `GetActorForwardVector`, in centimetres; three.js the `matrixWorld` columns 3, 0 and minus 2.
- **First check:** each block of a world source in the report has `az` (left is positive) and `dist_m`. Compare one with the picture: a sound on the wrong side means a wrong column.
- **A cut** is a jump in one row. The sound changes sides there within 10 ms; drawn as motion it sweeps across for a frame, and with `doppler` it chirps. Cuts are found from the track (1,194 of 1,200 in random camera moves, 1 false in 144,000 rows) and listed in the report. Set `"cuts": [48, 96]` (rows) to list them all by hand, or `[]` when there are none.
  - Missed, so list them: a turn of less than 20 degrees on the spot, a jump of 0.3 m, and cuts in neighbouring rows (a shot of one frame). A `top_speed_mps` nobody drives is a missed cut.
  - Found where there is none: poses held for two rows, from animation on twos or a physics tick slower than the frame rate. Above about 5 m/s at 24 or 30 fps (10 m/s at 60), or a turn of 240 degrees a second at 24, nearly every row then counts as a cut. A long `cuts` list in the report is the sign; set `"cuts": []`, or export a pose per frame.
- `keys` still work and move with the head: breath, own steps. `"behind_db": 3` makes a sound straight behind that much quieter, a hint that stereo cannot give otherwise; a choice, not a measurement; default 0.
- `"doppler": true` counts the listener's motion too. At walking speed it shifts pitch by 7 cents, at 10 m/s by 50, so leave it off for walks. It also delays: what is seen 34 m away is heard 0.1 s late, and a one-shot that sounds across a cut can be heard twice or lose a piece. Turn it off for such a sound.
- A track shorter than the scene holds its last pose and says so under `warnings`.

## Ambience

Build from a quiet bed plus sparse events per location, not one long take. Practitioner advice, not a measurement.

Give each kind of event its own rate instead of placing hits by hand or at an even gap: many horns, few garbage trucks. In a scene plan, `events` does it (a Poisson process per category: random gaps, a fresh file, bearing, distance and level each time, no file twice in a row):

```json
{"duration": 60, "room": "outdoor", "seed": 3,
 "sources": [{"file": "street-bed.wav", "loop": true, "gain_db": -18}],
 "events": [{"name": "horn", "files": ["horn1.wav", "horn2.wav", "horn3.wav"], "rate_per_min": 6, "dist": [8, 40]},
            {"name": "truck", "files": ["truck.wav"], "rate_per_min": 0.5, "min_gap_s": 20, "dist": [15, 30]}]}
```

`az`, `el`, `dist` and `gain_db` take a number or `[low, high]`; `active: [from, to]` limits a category to part of the scene. `min_gap_s` is added between hits, so it lowers the real rate; the report gives that as `rate_with_gap`. The report lists each category's count and times. A hit near the end is cut with the scene, so render a few seconds more than you need or end `active` early. A short scene can draw zero hits of a rare kind: change `seed`, or place that one under `sources`. In a game, hand the engine the same rates rather than the rendered file.

On picture, ambience carries scene grammar (Holman, *Sound for Film and Television*, 3rd ed., p. 162-165): hold a location's ambience steady across a picture cut to say same place, change it at the cut to say new scene, and a deliberate drop at a cut can tell story even where physics would keep the level. Kept low under dialogue, it masks presence jumps between shots. Give ambience the lows and foley the highs so they do not mask each other, and keep quiet and loud effects on separate tracks. To cross a scene change, a prelap (J-cut) brings the next scene's sound in early and adds energy, a postlap (L-cut) carries the old scene over; even a straight cut is a very short crossfade so it does not click.

Keep single placeable elements (one cricket, a distant dog) in files of their own, apart from the bed of the same sound, so the mix can move them separately; a mixer on *Salt* put single crickets on the front channels and the cricket bed on the rest (Yewdall, *Practical Art of Motion Picture Sound*, 4th ed., p. 506).

Sources: Viers, Holman, Rose, Ament (ch. 5, 10, 11), Zdanowicz and Bambrick, Fuesslin in Somberg vol. 3; Fry; an r/sounddesign thread on backgrounds.

## Name the excitation

Miranda, *Computer Sound Design*, from instrument synthesis, untested on generated audio. Say what drives the sound before choosing a route, and put it in the prompt or recipe:

- **Impulsive** (hit, pluck): starts at its fullest; the top fades first.
- **Continuous** (bow, blow, motor): starts simple, gains partials, loses them in reverse when the force stops.
- **Iterating** (roll, rattle, ratchet): repeated impulses, so plan the rate and how it varies.

Then ask how pitched or noisy it is. A spectrum that fades the wrong way is a cue to listen, not a verdict.
