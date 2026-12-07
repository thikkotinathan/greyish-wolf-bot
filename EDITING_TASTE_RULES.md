# Permanent Pro Editing Rulebook — `EDITING_TASTE_RULES.md`

Permanent channel taste profile and self-critique workflow modeled on Ronin Editor's pro editing pipeline (`9Vp5TUE1v5s`), REAS reference iteration (`JmR5zS42Bt8`), `watch`, `shot-director`, and `webapp-testing`.

---

## 1. Channel Taste Profile (`Greyish-wolf / @dreamworldstales`)
| Parameter | Permanent Standard |
|---|---|
| **Format & Aspect Ratio** | Strictly `9:16` Vertical (`1080x1920`), **60.0 FPS** (`yuv420p`) |
| **Runtime Window** | `95.0 – 110.0 seconds` (`~5,700 – 6,600` frames) |
| **Visuals-Per-Minute Pacing** | **Gneef Viral Tier:** `24–32` hard shot cuts/min (`40–52` shots total, `1.5–2.5s` each) + `110–140` 1–2 word caption pops/min + mid-shot prop actions & expression swaps |
| **Audio Loudness Target** | `-14 LUFS` integrated (`TP <= -1.5 dBTP`, `LRA <= 7 LU`), music ducked `-17 dB` under voice |
| **Shorts Safe Zone** | Keep subjects, badges, and text inside `x: 75..885px`, `y: 190..1440px` |

---

## 2. Permanent Profile Rules (Never Repeat Past Visual Mistakes)
1. **Shorts Safe-Zone Lock:** Never place captions, numbers, or Greyish-wolf's face under the right engagement rail (`x > 885px`) or bottom title/handle overlay (`y > 1460px`). Captions lock to `MarginL=90, MarginR=195, MarginV=480` (`Fontsize=76`).
2. **Frame 0 Is The Thumbnail Poster:** Frame `0` must immediately show Greyish-wolf centered and expressive in a bright, readable scene—never black, never mid-fade, never half-cropped.
3. **Zero Indoor Floor-Edge or Wall-Clip Framing:** Indoor cameras (`wide_establish`, `push_in`) stay strictly inside room floor bounds (`y >= -5.2m`), and rooms extend past `-8.5m`.
4. **No Off-Set Bystanders Crashing Scenes:** Characters not belonging to the active location (`SET_DEFAULT_MEMBERS`) are parked off-scene per shot so the Mayor or Teacher doesn't stand inside the family Kitchen.
5. **Clear Sightlines on `closeup_face`:** Always position close-up cameras along the focused character's front `-Y` vector (`2.25–2.55m` clear) so Greyish-wolf's back/shoulder never blocks another character's face.
6. **Dynamic Gneef Camera Moves (`dutch_hook`, `whip_pan`, `crash_zoom`, `prop_insert`):** Opening/shock hooks tilt `12°–15°` (`dutch_hook`); dialogue & twists use `whip_pan`, `over_shoulder`, and `24mm -> 34mm` `crash_zoom` resets cleanly at every cut.
7. **Literal 1:1 Prop Interaction Law:** Every spoken object or action (`wall_socket_cord`, `red_button`, `lever`, `chalkboard`, `alarm_clock`, `phone`, `laser_blaster`, `food_plate`, `vehicle`) must be procedurally spawned via `assets/procedural_builder.py` and animated with the character's hands.
8. **1–2 Word Bold Pop-In Captions Only:** Use bundled `Montserrat Black` (`76px`, pure white `#FFFFFF`, `9px` black outline, `3px` shadow), synced to exact `edge-tts` `WordBoundary` timestamps—never 3+ word walls of text.
9. **Beat-Synced Foley & Mood Transitions:** Every cut triggers synced Foley (`whoosh`, `unplug`, `click`, `bass_drop`, `clock_tick`, `footsteps`, `gasp`, `bell`, `alarm`, `spark`, `laser`, `shrink`, `pop`, `pop_ding`), and background harmony switches dynamically between bright major (`curious`/`happy`/`triumph`) and tense minor (`tense`/`panic`/`chase`).

---

## 3. Reusable Scene Templates ("Promote Winner" Library)
Saved in [scene_templates.json](file:///C:/Users/Busifrog/InThisTownBot/scene_templates.json) so proven high-retention setups are reused consistently across daily episodes:
- `kitchen_hook_centered` — Greyish-wolf centered in Cozy Kitchen with Mom & Dad behind, `24mm` push-in, cyan badge above head.
- `kitchen_reaction_closeup` — Front-vector `closeup_face` on Mom or Dad (`2.25m`), unobstructed sightline.
- `hallway_locker_urgency` — School Hallway `over_shoulder` / `closeup_face` by colorful lockers with `scared_side_glance -> panicked_scream`.
- `plaza_tower_reveal` — Town Square `low_angle_hero` framing Mayor on stage beneath Clock Tower + `24mm -> 28.5mm` beat zoom.
- `plaza_chase_sprint` — `chase_follow` dynamic stride across cobblestone plaza toward Clock Tower.
- `plaza_climax_spark` — Action grab/yank + 8 flying gold spark cubes + `bell` SFX.
- `kitchen_punchline_button` — Final `closeup_face` smirk/shrug button synced to `pop_ding`.

---

## 4. Frame-by-Frame Self-Critique Checklist (`V1 -> V2` With `watch` & `webapp-testing`)
Before accepting any new build or after revising a scene:
1. **Generate Visual + Script-Alignment QA Bundle:** Run `python review_frames.py --video <mp4> --playwright` (builds `work/qa/qa_contact_sheet.jpg`, `work/qa/qa_review.html`, `work/qa/qa_alignment_report.json`, and `work/qa/qa_safezone_check.png`, checking resolution, brightness, inter-frame motion delta, and **Script-to-Visual Alignment** of every narration prop/action).
2. **Inspect With `watch` / `read_file`:**
   - **Frame 0 Check:** Is Frame `0` bright, centered on Greyish-wolf or signature prop with Dutch hook, and thumbnail-worthy?
   - **Script-to-Visual 1:1 Check:** Does every action line (*"unplugged the cord from the wall"*, *"held up a chalkboard"*, *"alarm clock"*, etc.) visibly animate the matching 3D prop + character hand in start/mid/end keyframes?
   - **Safe-Zone & Motion Check:** Do any captions or badges touch the right rail (`x > 885px`) or bottom overlay (`y > 1460px`), and does every shot show non-zero motion delta?
3. **Patch Only Failing Shots (`V1 -> V2`):**
   - Never throw away good shots. Edit only the flagged shot(s) in `work/episode_script.json` / `blender_director.py` and run:
     ```powershell
     python run_pipeline.py --revise-shots 04,11
     ```
     or auto-patch any edited shots:
     ```powershell
     python run_pipeline.py --patch-changed
     ```
     or re-burn captions/audio onto cached frames in seconds:
     ```powershell
     python run_pipeline.py --reassemble-only
     ```
