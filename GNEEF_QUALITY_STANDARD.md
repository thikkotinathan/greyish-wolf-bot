# Gneef-Level Viral Roblox Shorts Quality Standard (`GNEEF_QUALITY_STANDARD.md`)

Empirical breakdown derived from frame-by-frame analysis (`watch`, `rea-video`, `ffprobe` scene detection, and YouTube transcripts) of 4 viral `@Gneef` Roblox story Shorts:
- **`EuOvHh3rUIw`** (*"Sorry ⚡️"*, 15M views): `156.7s`, `127` FFmpeg scene cuts (`48.6 cuts/min`, median `1.13s/shot`, `rea-video` `132` detected shots, 100% `dynamic` motion in opening beats)
- **`4J9jkz03LyM`** (*"5 Second Rule ⏳"*, 8.5M views): `157.7s`, `142` cuts (`54.0 cuts/min`, median `1.03s/shot`)
- **`uyetGJXuepA`** (*"Achoo! 🦠"*, 6.7M views): `163.3s`, `45` scene-change frames in first `45s` (`~1.0s/shot`)
- **`5G4Ze_X--hQ`** (*"The Mars Project 📡"*, 4.1M views): `159.4s`, `107` cuts (`40.3 cuts/min`, median `1.40s/shot`)

---

## 1. Core Viral Retention Principles Observed in Gneef Shorts

1. **Dutch-Angle Hook + Signature Prop in Frame 0 (`t = 0.0–2.0s`):**
   - Never open on an empty corridor or static talking head.
   - Open on a tilted `12°–16°` **Dutch angle** (`dutch_hook`) showing a dramatic world-rule prop right in the frame (`NEVER SAY SORRY` signboard, glowing 5-second floor square, dual Mars glass domes, or towering quarantine wall).
   - Start narration with *"In this world..."* or *"In this town..."* followed immediately by a second concrete cut (`< 2.0s`).

2. **Literal 1:1 Visual Action Matching Every Line of Narration:**
   - Every spoken clause gets its own dedicated visual beat and **physical 3D prop interaction**:
     - Say *"unplugged the cord from the wall"* → spawn a wall socket plate, plug head, and curved Bezier cord, and animate two hands physically pulling the plug out while sparks burst.
     - Say *"held up a chalkboard saying EAT YOUR TOAST"* → Dad literally holds a framed 3D chalkboard bearing readable text.
     - Say *"set three alarm clocks"* → show ringing 3D twin-bell alarm clocks vibrating on the counter.
     - Say *"captured our words on his golden mic"* → animate an emissive energy stream pulling glowing orbs across the plaza straight into the mic.
   - Characters **never** stand stiffly idle while the narrator describes movement or object interaction.

3. **Hyper-Snappy Shot Pacing (`1.5 – 2.5s` Per Cut):**
   - For a `95–110s` Greyish-wolf Short, target **`40–52` distinct shots (`~24–32 cuts/min`, `1.5–2.5s` average per shot)**, tightening to `1.1–1.6s` during chases, reveals, and argument back-and-forths.
   - Combine camera vocabulary from `shot-director`:
     - `dutch_hook`: `12°–16°` horizon roll + slow push for tension/shock beats.
     - `whip_pan`: rapid lateral swing from speaker/action to reaction.
     - `crash_zoom`: sudden focal punch (`24mm -> 36mm`) on comedy punchlines or shock discoveries.
     - `prop_insert`: macro/close shot isolating hands pulling a plug, pressing a red button, throwing a lever, or reading a sign/phone.
     - `over_shoulder` + shot–reverse shot: alternating angles across dialogue lines.
     - `pull_out` / `low_angle_hero` / `chase_follow`: scale reveals and forward sprint energy.

4. **Expressive R6/R15 Acting & Comedy Beats:**
   - Combine torso forward/back leans (`torso_x`), head tilts/turns (`head_x`, `head_z`), two-handed grips (`grab_prop`, `pull_plug`, `hold_board`, `press_button`), `freeze_frame` comedic holds, and mid-shot 2D Roblox decal swaps (`neutral` → `wide_eyed_shock` → `panicked_scream` / `smirk`) + natural `4`-frame blinks.
   - Build bespoke sets and props cleanly from Blender geometric primitives (`cubes`, `cylinders`, `spheres`, `cones`, `toruses`, `BEZIER` curves, crisp matte PBR + selective emissive glows) so every episode inhabits a fresh Roblox universe without heavy asset bloat.

5. **Punchy Per-Beat SFX Sync & Crisp Center-Safe Captions:**
   - Lock hard audio punctuation to visual cuts: `unplug` (mechanical pull + snap), `click` (switch/button/lock), `bass_drop` (sub impact on shock reveals), `whoosh` (whip-pans/cuts), `pop` / `pop_ding` (props, counters, punchlines), `spark` (electrical arcs), `alarm`, `clock_tick`, `footsteps`, `bell`, `gasp`.
   - Keep **1–2 word** bold high-contrast white captions inside the YouTube Shorts safe zone (`x: 75..885px`, `y: 190..1440px`) aligned tightly to `WordBoundary` timestamps.
