# LEARNED_LESSONS — Greyish-wolf (@dreamworldstales) Autonomous Feedback Memory

> Auto-updated by `episode_learner.py` at `2026-12-13T10:56:34.499080+05:30` | Episodes analyzed: **3**

## Top Winning Patterns
- Open Frame 0 immediately with 'In this town, ...' + tilted dutch_hook + one clear mystery rule under 5s.
- Keep 22-28 snappy shots averaging 2.2-3.2s per cut across a full 62-85s standalone cause-and-effect arc.
- Include literal 1:1 animated physical props (unplugging cords, holding chalkboards, pulling switches) matching narration lines.

## Mistakes & Drop-Off Causes to Eliminate
- Never include floating 3D numbers, mid-air timers, or text labels inside the 3D scene.
- Never write multi-part episodes ('Part 2', 'Ep #N') or inject unrelated sci-fi/sector filler.
- Never leave narration action nouns without matching animated 3D primitive props or flat untextured surfaces.
- Open Shot 01 with 'In this town, ...' rule hook (<=15 words) on Frame 0 dutch_hook.
- Open immediately on oversized rule prop/counter + high-contrast stakes in Frame 0.
- Enforce zero floating 3D text, 3D articulated faces, PBR textured sets, 1:1 prop visibility, and measurable motion delta.

## Enforced Rules for Story, Blender & QA
- **Preferred Environments:** town_square, school_hallway, kitchen, haunted_park, shrink_school, gravity_city
- **Hook Rule:** Frame 0 `dutch_hook` with `<= 14` spoken words stating universe rule + stakes under 2 seconds.
- **Cut Pacing:** >= `22` shots (`<= 3.4s` avg cut), `160–235` spoken words (62–85s standalone runtime).
- **Blender Visual Enforcement:** `min_motion_delta_non_freeze=0.7`, articulated 3D faces (zero curved decals), zero floating 3D text, full procedural PBR world textures, unobstructed 3/4 plug-pull blocking, and Shorts safe-zone margins.

## Episode Post-Mortem Log
### Episode #1: In This Town, Everyone Gets 100 Words A Day #Shorts (`word_limit_100` / `town_square`)
- **Metrics:** YouTube ID `FL_O04Yehmo` | views=9, likes=2, comments=0 | tier=`needs_improvement`
- **Drop-Off / Mistake Critique:** First-3-second hook too wordy (19 words); open with 'In this town, ...' under 15 words on Frame 0 dutch_hook. Low early reach (9 views after 143.7h); strengthen Frame 0 visual rule prop & cliffhanger twist.
- **Post-Mortem Takeaway:** First-3-second hook too wordy (19 words); open with 'In this town, ...' under 15 words on Frame 0 dutch_hook. Low early reach (9 views after 143.7h); strengthen Frame 0 visual rule prop & cliffhanger twist.

### Episode #2: Trapped On A Broken Spaceship With An Alien Best Friend #Shorts (`spaceship_alien_friend` / `spaceship_bridge`)
- **Metrics:** YouTube ID `-i0KX398ifM` | views=8, likes=1, comments=0 | tier=`needs_improvement`
- **What Worked:** Crisp Gneef-grade cut pacing (32 shots).
- **Drop-Off / Mistake Critique:** First-3-second hook too wordy (16 words); open with 'In this town, ...' under 15 words on Frame 0 dutch_hook. Logged QA alignment warnings: flagged_shots:13. Low early reach (8 views after 14.9h); strengthen Frame 0 visual rule prop & cliffhanger twist.
- **Post-Mortem Takeaway:** First-3-second hook too wordy (16 words); open with 'In this town, ...' under 15 words on Frame 0 dutch_hook. Logged QA alignment warnings: flagged_shots:13. Low early reach (8 views after 14.9h); strengthen Frame 0 visual rule prop & cliffhanger twist.

### Episode #3: In This Town, Nobody Beats Level 10 At The Arcade #Shorts (`arcade_basement_glitch` / `haunted_park`)
- **Metrics:** YouTube ID `_Qr291vDFus` | views=0, likes=0, comments=0 | tier=`pending`
- **What Worked:** Crisp Gneef-grade cut pacing (22 shots). Punchy 'In this town' hook (14 words).
- **Post-Mortem Takeaway:** Clean Gneef pacing, hook length, and prop execution; preserve winning pattern.

<!-- LEARNED_RULES_JSON_START
{
  "updated_at_ist": "2026-12-13T10:56:34.499080+05:30",
  "total_episodes_analyzed": 3,
  "preferred_environments": [
    "town_square",
    "school_hallway",
    "kitchen",
    "haunted_park",
    "shrink_school",
    "gravity_city"
  ],
  "avoid_environments": [
    "spaceship_bridge"
  ],
  "recent_premises": [
    "word_limit_100",
    "spaceship_alien_friend",
    "arcade_basement_glitch"
  ],
  "hook_directives": {
    "open_on_dutch_hook": true,
    "max_hook_words": 14,
    "state_rule_and_stakes_under_2s": true
  },
  "pacing_targets": {
    "min_shots": 22,
    "max_sec_per_cut": 3.4,
    "target_words_min": 160,
    "target_words_max": 235,
    "max_hook_words": 15
  },
  "visual_enforcements": {
    "always_dutch_hook_frame0": true,
    "min_motion_delta_non_freeze": 0.7,
    "require_prop_unplug_motion": true,
    "min_unplug_motion_delta": 1.2,
    "prevent_arm_board_clip": true,
    "unobstructed_3qtr_plug_pull": true,
    "avoid_camera_obstruction": true,
    "shorts_safe_zone_margins": true,
    "forbid_floating_3d_text": true,
    "require_3d_face_rig": true,
    "require_world_pbr_textures": true
  },
  "winning_tropes": [
    "Open Frame 0 immediately with 'In this town, ...' + tilted dutch_hook + one clear mystery rule under 5s.",
    "Keep 22-28 snappy shots averaging 2.2-3.2s per cut across a full 62-85s standalone cause-and-effect arc.",
    "Include literal 1:1 animated physical props (unplugging cords, holding chalkboards, pulling switches) matching narration lines."
  ],
  "avoid_tropes": [
    "Never include floating 3D numbers, mid-air timers, or text labels inside the 3D scene.",
    "Never write multi-part episodes ('Part 2', 'Ep #N') or inject unrelated sci-fi/sector filler.",
    "Never leave narration action nouns without matching animated 3D primitive props or flat untextured surfaces.",
    "Open Shot 01 with 'In this town, ...' rule hook (<=15 words) on Frame 0 dutch_hook.",
    "Open immediately on oversized rule prop/counter + high-contrast stakes in Frame 0.",
    "Enforce zero floating 3D text, 3D articulated faces, PBR textured sets, 1:1 prop visibility, and measurable motion delta."
  ]
}
LEARNED_RULES_JSON_END -->
