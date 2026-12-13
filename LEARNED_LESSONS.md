# LEARNED_LESSONS — Greyish-wolf (@dreamworldstales) Autonomous Feedback Memory

> Auto-updated by `episode_learner.py` at `2026-12-13T08:52:20.493010+05:30` | Episodes analyzed: **2**

## Top Winning Patterns
- Open Frame 0 immediately with tilted dutch_hook + visual rule counter/signboard under 14 words.
- Keep 35+ snappy shots averaging 1.5-2.5s per cut with whip_pan / crash_zoom / prop_insert variety.
- Include literal 1:1 animated physical props (unplugging cords, holding chalkboards, pulling switches) matching narration lines.

## Mistakes & Drop-Off Causes to Eliminate
- Never open with slow greetings or static standing dialogue above 2.5 seconds.
- Never leave narration action nouns without matching animated 3D primitive props on screen.
- Never place camera rays behind characters, furniture, or props obscuring Greyish-wolf or text.
- Keep >=32 distinct camera cuts under 2.5s per shot.
- Enforce <=14-word rule+stakes hook on Frame 0 dutch_hook.
- Open immediately on oversized rule prop/counter + high-contrast stakes in Frame 0.
- Ensure 100% 1:1 prop visibility, unobstructed 3/4 blocking, and measurable non-freeze motion delta.

## Enforced Rules for Story, Blender & QA
- **Preferred Environments:** spaceship_bridge, shrink_school, underwater_lab, billionaire_bunker, gravity_city, town_square
- **Hook Rule:** Frame 0 `dutch_hook` with `<= 14` spoken words stating universe rule + stakes under 2 seconds.
- **Cut Pacing:** >= `32` shots (`<= 2.5s` avg cut), `245–360` spoken words.
- **Blender Visual Enforcement:** `min_motion_delta_non_freeze=0.7`, camera-facing badges, arm-clear chalkboard grip, 3/4 unobstructed plug-pull blocking, and Shorts safe-zone margins.

## Episode Post-Mortem Log
### Episode #1: In This Town, Everyone Gets 100 Words A Day #Shorts (`word_limit_100` / `town_square`)
- **Metrics:** YouTube ID `FL_O04Yehmo` | views=8, likes=2, comments=0 | tier=`needs_improvement`
- **Drop-Off / Mistake Critique:** Slow shot pacing (20 shots, est ~5.09s/cut vs Gneef target 1.5-2.5s / >=32 shots). First-2-second hook too wordy (19 words); tighten opener under 14 words with Frame 0 dutch_hook. Low early reach (8 views after 141.6h); strengthen Frame 0 visual rule prop & cliffhanger twist.
- **Post-Mortem Takeaway:** Slow shot pacing (20 shots, est ~5.09s/cut vs Gneef target 1.5-2.5s / >=32 shots). First-2-second hook too wordy (19 words); tighten opener under 14 words with Frame 0 dutch_hook. Low early reach (8 views after 141.6h); strengthen Frame 0 visual rule prop & cliffhanger twist.

### Episode #2: Trapped On A Broken Spaceship With An Alien Best Friend #Shorts (`spaceship_alien_friend` / `spaceship_bridge`)
- **Metrics:** YouTube ID `-i0KX398ifM` | views=5, likes=1, comments=0 | tier=`needs_improvement`
- **What Worked:** Strong Gneef-grade cut pacing (32 shots).
- **Drop-Off / Mistake Critique:** First-2-second hook too wordy (16 words); tighten opener under 14 words with Frame 0 dutch_hook. Logged QA alignment warnings: flagged_shots:13. Low early reach (5 views after 12.9h); strengthen Frame 0 visual rule prop & cliffhanger twist.
- **Post-Mortem Takeaway:** First-2-second hook too wordy (16 words); tighten opener under 14 words with Frame 0 dutch_hook. Logged QA alignment warnings: flagged_shots:13. Low early reach (5 views after 12.9h); strengthen Frame 0 visual rule prop & cliffhanger twist.

<!-- LEARNED_RULES_JSON_START
{
  "updated_at_ist": "2026-12-13T08:52:20.493010+05:30",
  "total_episodes_analyzed": 2,
  "preferred_environments": [
    "spaceship_bridge",
    "shrink_school",
    "underwater_lab",
    "billionaire_bunker",
    "gravity_city",
    "town_square"
  ],
  "avoid_environments": [],
  "recent_premises": [
    "word_limit_100",
    "spaceship_alien_friend"
  ],
  "hook_directives": {
    "open_on_dutch_hook": true,
    "max_hook_words": 14,
    "state_rule_and_stakes_under_2s": true
  },
  "pacing_targets": {
    "min_shots": 32,
    "max_sec_per_cut": 2.5,
    "target_words_min": 245,
    "target_words_max": 360,
    "max_hook_words": 14
  },
  "visual_enforcements": {
    "always_dutch_hook_frame0": true,
    "min_motion_delta_non_freeze": 0.7,
    "require_prop_unplug_motion": true,
    "min_unplug_motion_delta": 1.2,
    "prevent_arm_board_clip": true,
    "billboard_badges_to_cam": true,
    "unobstructed_3qtr_plug_pull": true,
    "avoid_camera_obstruction": true,
    "shorts_safe_zone_margins": true
  },
  "winning_tropes": [
    "Open Frame 0 immediately with tilted dutch_hook + visual rule counter/signboard under 14 words.",
    "Keep 35+ snappy shots averaging 1.5-2.5s per cut with whip_pan / crash_zoom / prop_insert variety.",
    "Include literal 1:1 animated physical props (unplugging cords, holding chalkboards, pulling switches) matching narration lines."
  ],
  "avoid_tropes": [
    "Never open with slow greetings or static standing dialogue above 2.5 seconds.",
    "Never leave narration action nouns without matching animated 3D primitive props on screen.",
    "Never place camera rays behind characters, furniture, or props obscuring Greyish-wolf or text.",
    "Keep >=32 distinct camera cuts under 2.5s per shot.",
    "Enforce <=14-word rule+stakes hook on Frame 0 dutch_hook.",
    "Open immediately on oversized rule prop/counter + high-contrast stakes in Frame 0.",
    "Ensure 100% 1:1 prop visibility, unobstructed 3/4 blocking, and measurable non-freeze motion delta."
  ]
}
LEARNED_RULES_JSON_END -->
