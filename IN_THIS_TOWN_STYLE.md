# "In This Town" Style Bible — Greyish-wolf (`@dreamworldstales`)

Derived via the **REAS (Reverse-Engineer Any Style)** workflow from reference breakdown Part 4 (*"In This Town" Roblox Story Style*, `JmR5zS42Bt8` @ `10:01`) and `shot-director` 9:16 cinematography rules, tailored to **Greyish-wolf's** non-reflective blocky R6 Roblox aesthetic.

---

## 1. Format & Technical Lock
- **Aspect Ratio & Resolution:** `9:16` Vertical Shorts **only** (`1080x1920`). All `16:9` settings are banned.
- **Frame Rate:** `60.0 FPS` (`BEZIER` `AUTO_CLAMPED` motion curves inside shots; `CONSTANT` cuts on shot boundaries).
- **Duration & Shot Rhythm:** `95–110 seconds` (`~240–325 words`) across `18–22` distinct shots (`~4–6s` average shot length, tightening to `2.5–3.5s` during chase/reveal climaxes).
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
- **Non-Reflective Shading Law:**
  - Clothing, skin, hair, gaiter, floors, and walls use **matte non-reflective Roblox PBR values** (`Roughness 0.78–0.90`, `Specular IOR Level 0.10–0.16`, `Metallic 0.0`) so scenes stay crisp without plastic glare or muddy highlights.
  - Supporting cast is **100% human only** (Mom, Dad, best friends, teachers, neighbors, shopkeepers, Mayor)—no monsters, aliens, zombies, ghosts, or animals.
  - Dynamic **2D Roblox vector face decals** (`512x512` atlas) keyframed mid-shot (`neutral`, `happy_grin`, `wide_eyed_shock`, `panicked_scream`, `scared_side_glance`, `sad_frown`, `crying`, `angry_furrowed`, `smirk`, `blink_closed`, `talking_open`) with automatic `blink_closed` blinks and `talking_open` speech pulses.

---

## 3. Script Hooks & Story Structure ("In This Town..." Formula)
1. **0–3s Visual + Verbal Hook (`Frame 0 is the poster`):**
   - Open directly on Greyish-wolf centered in frame—never black, never an empty wall.
   - First line MUST start with *"In this town..."* or *"In this world..."* stating one bizarre, high-stakes social rule paired with an immediate visual signifier (glowing number, countdown, price tag, clock tower).
2. **3–28s Everyday Escalation (Kitchen -> School Hallway):**
   - Ground the rule in relatable human comedy with Mom (pink bathrobe + hair rollers), Dad (red flannel + glasses), and classmates (Liam, Maya).
   - Raise personal stakes fast (e.g., counter dropping toward `0`, classmates tricking Greyish-wolf, warning bell ringing).
3. **28–75s Twist & Discovery (Town Square Clock Tower):**
   - Greyish-wolf catches the antagonist (e.g., Mayor) exploiting the town rule via a physical rigged prop (microphone, brass gear, hidden cable, steel boots).
   - Shorten shot durations and escalate facial expressions (`scared_side_glance -> wide_eyed_shock -> angry_furrowed`).
4. **75–105s Physical Action Climax & Cheeky Button:**
   - Physical Roblox action (`sprint_forward`, `grab_prop`, `yank`, `cheer`) with sparks and crowd reaction, ending on a punchy 1-line twist callback synced to `pop_ding`.

---

## 4. Shot-by-Shot Camera Direction (`shot-director` 9:16 Rules)
- **Horizontal-Fit Wide-Normal Framing:** `sensor_fit = "HORIZONTAL"`, base `lens = 24.0mm` (`27.5–28.5mm` optical zoom only on dramatic `reveal` / `panic` key beats).
- **One Clear Move Per Shot:** Never mix dolly movement and optical zoom unintentionally; use `CONSTANT` interpolation across cut boundaries and `BEZIER` `AUTO_CLAMPED` smoothly inside shots.
- **Shot Archetypes:**
  - `wide_establish`: Indoor `y = -5.1m` (never outside room walls so floor edges never show); Outdoor `y = -7.6m`. Establishes geography before action.
  - `push_in`: Steady forward glide centered on focal subject (`lens 24mm -> 27.5mm` on reveals).
  - `closeup_face`: Positioned `2.25–2.55m` directly along the subject's front vector so no bystander blocks the lens; showcases 2D decal expression swaps.
  - `over_shoulder`: Frames Greyish-wolf in the center-left safe band (`x ~ 32%–50%`) looking toward the target, clear of right-side Shorts icons.
  - `low_angle_hero`: Subtle hero upward tilt for Clock Tower / Mayor / climax moments (`z_offset = -0.65m`).
  - `chase_follow`: Dynamic lateral/forward stride tracking sprint beats.

---

## 5. Lighting & 60 FPS Character Movement Rules
- **Bright Clean Lighting (Never Muddy):**
  - Outdoor Sun: `energy = 3.8`, crisp sky world (`(0.44, 0.74, 0.98)`, `strength = 0.95`), `Standard` view transform (`exposure = -0.45`), soft fill area light (`85W`).
  - Indoor Kitchen & School Hallway: Bright overhead area panels (`85–105W`, `size = 3.5–4.5m`) + sunny glowing windows so every facial decal and jacket detail reads cleanly.
- **"Make the Characters Move More" (60 FPS Animation Law):**
  - Zero stiff mannequin poses: every shot assigns active blocking (`walk_in`, `sprint_forward`, `panic_hands`, `point_up`, `grab_prop`, `yank`, `cheer`, `jump_float`, `recoil`, `lean_in`, `shrug`) with sinusoidal leg/arm swing, torso lean, head turns, and subtle hop/recoil arcs at `60.0 FPS`.
