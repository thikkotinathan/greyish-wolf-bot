# "In This Town" Style Bible — Greyish-wolf (`@dreamworldstales`)

Derived via the **REAS (Reverse-Engineer Any Style)** workflow from reference breakdown Part 4 (*"In This Town" Roblox Story Style*, `JmR5zS42Bt8` @ `10:01`), empirical study of 4 viral `@Gneef` Shorts (`GNEEF_QUALITY_STANDARD.md`), and `shot-director` 9:16 cinematography rules, tailored to **Greyish-wolf's** non-reflective blocky R6 Roblox aesthetic.

---

## 1. Format & Technical Lock
- **Aspect Ratio & Resolution:** `9:16` Vertical Shorts **only** (`1080x1920`). All `16:9` settings are banned.
- **Frame Rate:** `60.0 FPS` (`BEZIER` `AUTO_CLAMPED` motion curves inside shots; `CONSTANT` cuts on shot boundaries).
- **Duration & Gneef-Grade Pacing:** `95–110 seconds` (`~250–325 words`) across **`40–52` snappy cuts (`1.5–2.5s` per shot)**—every narration beat receives a dedicated visual cut and literal physical action.
- **YouTube Shorts Safe Zone (`1080x1920`):**
  - Keep **Greyish-wolf**, his 2D face decal, floating props/numbers, and captions strictly inside `x in [75 .. 885]` and `y in [190 .. 1440]`.
  - Never place characters, key badges, or text inside the top UI strip (`y < 190px`), right engagement rail (`x > 885px`), or bottom handle/title overlay (`y > 1460px`).

---

## 2. Greyish-wolf Visual Identity & Palette (Blocky R6, Non-Reflective)
- **Protagonist Lock:** Every episode stars **Greyish-wolf** built via [character_builder.py](file:///C:/Users/Busifrog/InThisTownBot/assets/character_builder.py) / [greyish_wolf_rig.blend](file:///C:/Users/Busifrog/InThisTownBot/assets/greyish_wolf_rig.blend):
  - **Proportions:** Classic beveled blocky R6/R15 torso, arms, and legs + smooth beveled cylindrical Roblox head.
  - **Head Gear & Hair:** Messy layered jet-black spiky hair over forehead/brows, silver-rimmed aviator/ski goggles perched on front hair, silver-and-black over-ear headphones, thick charcoal-black ribbed neck gaiter around neck/lower chin.
  - **Grey & Monochrome Palette:**
    - Black zip-up varsity jacket (`#14151A`) with crisp white shoulder/upper-arm panels (`#F2F4F8`), white lightning/scribble chest emblem (`+X` left chest), bold black **`7`** on outer left white sleeve.
    - Dark grey/black plaid shorts/waistband (`#2A2D36`), light-grey/white legs (`#DFE2E8`), dark/white sneakers.
- **Non-Reflective Shading & Infinite Universes:**
  - Clothing, skin, hair, gaiter, floors, and walls use **matte non-reflective Roblox PBR values** (`Roughness 0.78–0.90`, `Specular IOR Level 0.10–0.16`, `Metallic 0.0`) paired with selective emissive glow accents on screens, holograms, energy beams, lasers, and sparks.
  - Every episode after Episode #1 can transport **Greyish-wolf** into a unique wild Roblox universe (`spaceship_bridge`, `shrink_school`, `underwater_lab`, `haunted_park`, `gravity_city`, `billionaire_bunker`, or cozy suburban town) with procedural simple-shape characters (**aliens, robots, divers, monsters, or humans**) matching the plot.
  - Dynamic **2D Roblox vector face decals** (`512x512` atlas) keyframed mid-shot (`neutral`, `happy_grin`, `wide_eyed_shock`, `panicked_scream`, `scared_side_glance`, `sad_frown`, `crying`, `angry_furrowed`, `smirk`, `blink_closed`, `talking_open`) with automatic `blink_closed` blinks and `talking_open` speech pulses.

---

## 3. Script Hooks & Story Structure ("In This Town / Wild Universe" + Gneef 1:1 Rule)
1. **0–2.5s Dutch-Angle Hook + Signature Prop (`Frame 0 is the poster`):**
   - Open directly on Greyish-wolf + a bold world-rule prop using `dutch_hook` (`12°–15°` roll) — never black, never an empty wall.
   - First line starts with *"In this town..."* or *"In this world..."* paired immediately with a visual badge/prop.
2. **Literal 1:1 Visual Action Law:**
   - Every spoken clause specifies `environment_type`, `custom_props`, `exact_character_action`, and `camera_move` so characters physically interact with 3D procedural props (chalkboards, alarm clocks, sockets/plugs, buttons, levers, phones, doors, blasters, food plates, vehicles) instead of standing idle.
3. **Snappy Climax & Twist Reveals (`1.5–2.5s` shots):**
   - Escalate with `whip_pan`, `crash_zoom`, `prop_insert`, and `over_shoulder` shot–reverse cuts, ending on a physical climax + punchy 1-line button synced to `pop_ding`.

---

## 4. Shot-by-Shot Camera Direction (`shot-director` 9:16 + Gneef Moves)
- **Horizontal-Fit Wide-Normal Framing:** `sensor_fit = "HORIZONTAL"`, base `lens = 24.0mm` (`27.5–36.0mm` push/crash zoom on `reveal` / `panic` key beats).
- **Camera Move Vocabulary:** `dutch_hook` (`12°–15°` tilt), `whip_pan`, `crash_zoom`, `prop_insert`, `wide_establish`, `push_in`, `pull_out`, `closeup_face`, `over_shoulder`, `low_angle_hero`, `chase_follow`, `orbit_left`.
- **Sightline Law:** Foreground obstructors on `closeup_face`, `prop_insert`, and `over_shoulder` are cleared automatically, and indoor cameras remain inside room walls (`y >= -5.2m`).

---

## 5. Lighting & 60 FPS Character Movement Rules
- **Bright Clean Lighting (Never Muddy):**
  - Outdoor Sun: `energy = 3.8`, crisp sky world (`(0.44, 0.74, 0.98)`, `strength = 0.95`), `Standard` view transform (`exposure = -0.45`), soft fill area light (`85W`).
  - Indoor Kitchen & School Hallway: Bright overhead area panels (`85–105W`, `size = 3.5–4.5m`) + sunny glowing windows so every facial decal and jacket detail reads cleanly.
- **"Make the Characters Move More" (60 FPS Animation Law):**
  - Zero stiff mannequin poses: every shot assigns active blocking (`walk_in`, `sprint_forward`, `panic_hands`, `point_up`, `grab_prop`, `yank`, `cheer`, `jump_float`, `recoil`, `lean_in`, `shrug`) with sinusoidal leg/arm swing, torso lean, head turns, and subtle hop/recoil arcs at `60.0 FPS`.
