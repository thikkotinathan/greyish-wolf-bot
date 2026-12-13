"""Gneef-grade standalone 'In This Town...' story generator for Greyish-wolf (@dreamworldstales)."""

from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import os
import random
import re
from pathlib import Path
from typing import Any

BASE_DIR = Path(__file__).resolve().parent
EPISODES_DIR = BASE_DIR / "episodes"
HISTORY_PATH = EPISODES_DIR / "history.json"
WORK_DIR = BASE_DIR / "work"
LESSONS_PATH = BASE_DIR / "LEARNED_LESSONS.md"

GAG_CLIP_1080P60 = "assets/gags/backrooms_crab_rave_clean.mp4"
GAG_CLIP_720P30 = "assets/gags/backrooms_crab_rave_clean_720p30.mp4"
GAG_CLIP_DURATION_SEC = 5.22

# Dedicated surreal environments / themes where a Backrooms Crab Rave twist fits naturally
SURREAL_GAG_ENVS = {
    "haunted_park",
    "gravity_city",
    "shrink_school",
    "spaceship_bridge",
    "underwater_lab",
    "billionaire_bunker",
}
FITTING_GAG_REGEX = re.compile(
    r"\b(?:glitch|glitches|glitched|mirror|mirrors|basement|arcade|dream|dreams|dreaming|portal|trapdoor|hallucinat(?:e|ing|ion)|warp|dimension)\b",
    re.IGNORECASE,
)

IST = dt.timezone(dt.timedelta(hours=5, minutes=30))

VALID_ENVIRONMENTS = {
    "kitchen",
    "school_hallway",
    "town_square",
    "spaceship_bridge",
    "shrink_school",
    "underwater_lab",
    "haunted_park",
    "gravity_city",
    "billionaire_bunker",
}
VALID_PRESETS = {
    "mom",
    "dad",
    "best_friend_boy",
    "best_friend_girl",
    "teacher",
    "mayor",
    "neighbor",
    "shopkeeper",
    "townsperson",
    "alien",
    "robot",
    "ghost",
    "monster",
}
VALID_EXPRS = {
    "neutral",
    "happy_grin",
    "wide_eyed_shock",
    "panicked_scream",
    "scared_side_glance",
    "sad_frown",
    "crying",
    "angry_furrowed",
    "smirk",
    "blink_closed",
    "talking_open",
}
VALID_CAM_MOVES = {
    "dutch_hook",
    "whip_pan",
    "crash_zoom",
    "prop_insert",
    "wide_establish",
    "push_in",
    "pull_out",
    "closeup_face",
    "over_shoulder",
    "low_angle_hero",
    "chase_follow",
    "orbit_left",
    "freeze_frame",
}


def _beat(
    env: str,
    cam: str,
    action: str,
    focus: str,
    expr: list[str],
    mood: str,
    sfx: str,
    text: str,
    props: list[str] | None = None,
    num_gw: str | None = None,
    num_color: str = "cyan",
    num_other: dict[str, str] | None = None,
    pause: float = 0.16,
    scale_override: dict[str, float] | None = None,
    actor_positions: dict[str, list[float]] | None = None,
) -> dict[str, Any]:
    """Build one crisp 3D visual beat (no floating mid-air badges)."""
    del num_gw, num_color, num_other  # Kept in signature for compatibility; floating 3D badges are banned.
    cleaned_props = [p for p in (props or []) if not str(p).startswith("signboard_")]
    b: dict[str, Any] = {
        "environment_type": env,
        "set": env,
        "camera_move": cam,
        "cam": cam,
        "mood": mood,
        "sfx": sfx,
        "pause": float(pause),
        "focus": focus,
        "gw_action": action,
        "gw_expr": expr,
        "custom_props": cleaned_props,
        "exact_character_action": {
            "actor": focus if action in ("hold_board", "beam_steal") else "gw",
            "action": action,
            "target_prop": (cleaned_props[0] if cleaned_props else None),
            "freeze": cam == "freeze_frame" or action == "freeze_pose",
            "two_handed": action in ("pull_plug", "grab_plug", "yank", "grab_prop", "hold_board", "press_button", "pull_lever"),
        },
        "text": text,
    }
    if scale_override:
        b["scale_override"] = scale_override
    if actor_positions:
        b["actor_positions"] = actor_positions
    return b


CURATED_STORIES: list[dict[str, Any]] = [
    {
        "premise_id": "word_limit_100",
        "universe": "suburban_word_rule",
        "environment_type": "town_square",
        "gag_candidate": False,
        "title": "In This Town, Everyone Gets Only 100 Words A Day #Shorts",
        "hook": "In this town, every person gets only one hundred spoken words per day.",
        "theme": "word_counter_mystery",
        "twist": "The Mayor rigged a hidden plug behind the clock tower to siphon everyone's daily words until Greyish-wolf pulled the cord.",
        "cast": [
            {"id": "mom", "preset": "mom", "label": "Mom"},
            {"id": "dad", "preset": "dad", "label": "Dad"},
            {"id": "liam", "preset": "best_friend_boy", "label": "Liam"},
            {"id": "teacher", "preset": "teacher", "label": "Teacher"},
            {"id": "mayor", "preset": "mayor", "label": "Mayor"},
        ],
        "shots": [
            _beat("kitchen", "dutch_hook", "point_up", "gw", ["neutral", "wide_eyed_shock"], "curious", "bass_drop",
                  "In this town, you only get one hundred words per day.",
                  props=["alarm_clock"], pause=0.14),
            _beat("kitchen", "prop_insert", "panic_hands", "gw", ["wide_eyed_shock", "panicked_scream"], "panic", "click",
                  "Hit zero, and your jaw snaps mute until midnight.",
                  props=["lock_jaw_chip"], pause=0.14),
            _beat("kitchen", "over_shoulder", "nod", "mom", ["happy_grin", "neutral"], "happy", "whoosh",
                  "Mom whispered beside breakfast, 'Save words for school!'",
                  props=["food_plate"], pause=0.14),
            _beat("kitchen", "prop_insert", "hold_board", "dad", ["smirk", "neutral"], "curious", "click",
                  "Dad silently pointed at a chalkboard beside toast.",
                  props=["chalkboard_toast", "food_plate"], pause=0.14),
            _beat("school_hallway", "wide_establish", "walk_in", "gw", ["neutral", "scared_side_glance"], "tense", "door_slam",
                  "At school, Liam bolted through the door panicked.",
                  props=["door"], pause=0.14),
            _beat("school_hallway", "closeup_face", "panic_hands", "liam", ["scared_side_glance", "panicked_scream"], "panic", "gasp",
                  "His phone buzzed red—four words left!",
                  props=["phone"], pause=0.14),
            _beat("school_hallway", "whip_pan", "recoil", "teacher", ["angry_furrowed", "smirk"], "panic", "bell",
                  "Then Teacher locked the door for a pop quiz!",
                  props=["door", "chalkboard_quiz"], pause=0.14),
            _beat("school_hallway", "crash_zoom", "talk_fast", "gw", ["panicked_scream", "wide_eyed_shock"], "panic", "clock_tick",
                  "Answers burned words fast, so I sprinted outside.",
                  props=["chalkboard_quiz"], pause=0.14),
            _beat("town_square", "pull_out", "run_stop", "gw", ["scared_side_glance", "wide_eyed_shock"], "tense", "whoosh",
                  "Outside, muted neighbors stood completely frozen.",
                  props=["door"], pause=0.14),
            _beat("town_square", "low_angle_hero", "point_up", "mayor", ["smirk", "angry_furrowed"], "reveal", "bass_drop",
                  "On stage, the Mayor yelled into a golden mic!",
                  props=["golden_mic"], pause=0.14),
            _beat("town_square", "prop_insert", "beam_steal", "mayor", ["smirk", "happy_grin"], "reveal", "spark",
                  "Glowing beams drained voices straight into his amp!",
                  props=["golden_mic", "beam_stream"], pause=0.15),
            _beat("town_square", "chase_follow", "sprint_forward", "gw", ["angry_furrowed", "panicked_scream"], "chase", "footsteps",
                  "Behind the pillar, I spotted one power cord.",
                  props=["wall_socket_cord"], pause=0.14),
            _beat("town_square", "over_shoulder", "grab_plug", "gw", ["angry_furrowed", "talking_open"], "chase", "whoosh",
                  "With two words left, I gripped the plug.",
                  props=["wall_socket_cord"], pause=0.14),
            _beat("town_square", "prop_insert", "pull_plug", "gw", ["angry_furrowed", "smirk"], "triumph", "unplug",
                  "And I unplugged the cord from the wall!",
                  props=["wall_socket_cord"], pause=0.16),
            _beat("town_square", "whip_pan", "panic_hands", "mayor", ["panicked_scream", "wide_eyed_shock"], "triumph", "spark",
                  "ZAP! The Mayor froze mute while everyone cheered!",
                  props=["golden_mic"], pause=0.15),
            _beat("kitchen", "crash_zoom", "shrug", "gw", ["smirk", "happy_grin"], "triumph", "pop_ding",
                  "At dinner Mom asked about math—I said: 'Nope!'",
                  props=["food_plate", "alarm_clock"], pause=0.35),
        ],
    },
    {
        "premise_id": "arcade_basement_glitch",
        "universe": "arcade_basement_rule",
        "environment_type": "haunted_park",
        "gag_candidate": True,
        "title": "In This Town, Nobody Beats Level 10 At The Arcade #Shorts",
        "hook": "In this town, beating level ten on the square arcade opens a hidden basement.",
        "theme": "arcade_glitch_mystery",
        "twist": "The town Mayor hid a glitching prize machine down below—until winning jammed the trapdoor wide open.",
        "cast": [
            {"id": "liam", "preset": "best_friend_boy", "label": "Liam"},
            {"id": "maya", "preset": "best_friend_girl", "label": "Maya"},
            {"id": "mayor", "preset": "mayor", "label": "Mayor"},
            {"id": "shopkeeper", "preset": "shopkeeper", "label": "Attendant"},
        ],
        "shots": [
            _beat("haunted_park", "dutch_hook", "point_up", "gw", ["wide_eyed_shock", "scared_side_glance"], "curious", "bass_drop",
                  "In this town, beating level ten opens a floor trapdoor.",
                  props=["red_button"], pause=0.14),
            _beat("haunted_park", "over_shoulder", "lean_in", "liam", ["scared_side_glance", "talking_open"], "tense", "pop",
                  "Liam whispered fast. 'Seriously, stop at level nine!'",
                  props=["phone"], pause=0.14),
            _beat("haunted_park", "prop_insert", "press_button", "gw", ["smirk", "happy_grin"], "curious", "click",
                  "Instead I grinned and tapped the red button.",
                  props=["red_button"], pause=0.14),
            _beat("haunted_park", "closeup_face", "recoil", "maya", ["wide_eyed_shock", "panicked_scream"], "panic", "alarm",
                  "Glitch! Neon lights flickered while every lever froze.",
                  props=["lever"], pause=0.14),
            _beat("haunted_park", "whip_pan", "point_prop", "shopkeeper", ["angry_furrowed", "scared_side_glance"], "tense", "whoosh",
                  "The Attendant rushed past waving toward a side door.",
                  props=["door"], pause=0.14),
            _beat("haunted_park", "chase_follow", "sprint_forward", "gw", ["scared_side_glance", "talking_open"], "chase", "footsteps",
                  "Maya and I slipped past bumper cars inside.",
                  props=["vehicle", "door"], pause=0.14),
            _beat("haunted_park", "low_angle_hero", "point_up", "mayor", ["smirk", "angry_furrowed"], "reveal", "bass_drop",
                  "Below sat the Mayor hoarding gold trophies!",
                  props=["treasure_gold", "wall_socket_cord"], pause=0.14),
            _beat("haunted_park", "crash_zoom", "talk_fast", "mayor", ["angry_furrowed", "panicked_scream"], "panic", "gasp",
                  "'Lock the room!' he yelled, pulling a lever.",
                  props=["lever"], pause=0.14),
            _beat("haunted_park", "prop_insert", "grab_plug", "gw", ["angry_furrowed", "talking_open"], "chase", "whoosh",
                  "I dove past gold and gripped the cord.",
                  props=["wall_socket_cord", "treasure_gold"], pause=0.14),
            _beat("haunted_park", "prop_insert", "pull_plug", "gw", ["angry_furrowed", "smirk"], "triumph", "unplug",
                  "And I unplugged the arcade cable from the wall!",
                  props=["wall_socket_cord"], pause=0.16),
            _beat("haunted_park", "wide_establish", "cheer", "liam", ["happy_grin", "smirk"], "triumph", "bell",
                  "Gold tokens rained upstairs while everybody cheered!",
                  props=["treasure_gold"], pause=0.14),
            _beat("haunted_park", "push_in", "recoil", "gw", ["wide_eyed_shock", "scared_side_glance"], "reveal", "spark",
                  "One basement glitch shook every arcade screen across the whole fairground.",
                  props=["door"], pause=0.14),
            _beat("haunted_park", "closeup_face", "shrug", "gw", ["smirk", "happy_grin"], "triumph", "pop_ding",
                  "Now level ten is banned—but nobody took away my free tokens!",
                  props=["treasure_gold"], pause=0.35),
        ],
    },
    {
        "premise_id": "frozen_crosswalk_rule",
        "universe": "crosswalk_magnet_rule",
        "environment_type": "town_square",
        "gag_candidate": False,
        "title": "In This Town, Stepping Off The Crosswalk Freezes You Solid #Shorts",
        "hook": "In this town, one step off a crosswalk freezes both sneakers solid.",
        "theme": "crosswalk_magnet_mystery",
        "twist": "The Mayor buried giant electromagnet coils beneath Main Street controlled from a sidewalk breaker cord.",
        "cast": [
            {"id": "mom", "preset": "mom", "label": "Mom"},
            {"id": "liam", "preset": "best_friend_boy", "label": "Liam"},
            {"id": "neighbor", "preset": "neighbor", "label": "Neighbor"},
            {"id": "mayor", "preset": "mayor", "label": "Mayor"},
        ],
        "shots": [
            _beat("town_square", "dutch_hook", "point_up", "gw", ["neutral", "wide_eyed_shock"], "curious", "bass_drop",
                  "In this town, stepping off crosswalks freezes your sneakers.",
                  props=["vehicle"], pause=0.14),
            _beat("kitchen", "over_shoulder", "nod", "mom", ["happy_grin", "scared_side_glance"], "happy", "whoosh",
                  "Mom checked my phone route twice before breakfast.",
                  props=["phone", "food_plate"], pause=0.14),
            _beat("town_square", "wide_establish", "walk_in", "gw", ["neutral", "scared_side_glance"], "tense", "footsteps",
                  "Outside, kids walked along narrow painted stripes.",
                  props=["vehicle"], pause=0.14),
            _beat("town_square", "whip_pan", "recoil", "liam", ["wide_eyed_shock", "panicked_scream"], "panic", "click",
                  "Then Liam chased loose toast past the curb.",
                  props=["food_plate"], pause=0.14),
            _beat("town_square", "closeup_face", "freeze_pose", "liam", ["panicked_scream", "wide_eyed_shock"], "panic", "alarm",
                  "CLANK! His shoes froze while traffic rolled closer!",
                  props=["vehicle"], pause=0.14),
            _beat("town_square", "over_shoulder", "panic_hands", "neighbor", ["scared_side_glance", "panicked_scream"], "tense", "gasp",
                  "Even Neighbor froze beside the crosswalk button.",
                  props=["red_button"], pause=0.14),
            _beat("town_square", "low_angle_hero", "point_up", "mayor", ["smirk", "angry_furrowed"], "reveal", "bass_drop",
                  "Behind the meter grinned the Mayor holding a lever!",
                  props=["lever"], pause=0.14),
            _beat("town_square", "prop_insert", "beam_steal", "mayor", ["smirk", "happy_grin"], "reveal", "spark",
                  "Street magnets ran off one thick pillar cord!",
                  props=["lever", "wall_socket_cord"], pause=0.14),
            _beat("town_square", "chase_follow", "sprint_forward", "gw", ["angry_furrowed", "talking_open"], "chase", "footsteps",
                  "I hopped along white paint toward his outlet.",
                  props=["wall_socket_cord"], pause=0.14),
            _beat("town_square", "over_shoulder", "grab_plug", "gw", ["angry_furrowed", "panicked_scream"], "chase", "whoosh",
                  "He yelled stop—I gripped that orange cable!",
                  props=["wall_socket_cord"], pause=0.14),
            _beat("town_square", "prop_insert", "pull_plug", "gw", ["angry_furrowed", "smirk"], "triumph", "unplug",
                  "And I unplugged the magnet cord from the wall!",
                  props=["wall_socket_cord"], pause=0.16),
            _beat("town_square", "crash_zoom", "cheer", "liam", ["happy_grin", "smirk"], "triumph", "bell",
                  "SNAP! Frozen shoes freed right before the bus!",
                  props=["vehicle"], pause=0.14),
            _beat("town_square", "whip_pan", "panic_hands", "mayor", ["panicked_scream", "wide_eyed_shock"], "triumph", "click",
                  "The Mayor tripped onto paint dropping gold coins!",
                  props=["treasure_gold"], pause=0.14),
            _beat("town_square", "push_in", "shrug", "gw", ["smirk", "happy_grin"], "triumph", "pop_ding",
                  "Now we skate everywhere—and guard our toast.",
                  props=["food_plate"], pause=0.35),
        ],
    },
    {
        "premise_id": "homework_door_lock",
        "universe": "homework_lock_rule",
        "environment_type": "school_hallway",
        "gag_candidate": False,
        "title": "In This Town, Your Front Door Locks Until Homework Hits Zero #Shorts",
        "hook": "In this town, your front door stays bolted until every homework sheet ends.",
        "theme": "homework_lock_mystery",
        "twist": "The Teacher wired an extra secret quiz into the hallway breaker cord so kids stayed trapped late.",
        "cast": [
            {"id": "dad", "preset": "dad", "label": "Dad"},
            {"id": "maya", "preset": "best_friend_girl", "label": "Maya"},
            {"id": "liam", "preset": "best_friend_boy", "label": "Liam"},
            {"id": "teacher", "preset": "teacher", "label": "Teacher"},
        ],
        "shots": [
            _beat("kitchen", "dutch_hook", "point_up", "gw", ["neutral", "wide_eyed_shock"], "curious", "bass_drop",
                  "In this town, doors lock until homework hits zero.",
                  props=["door"], pause=0.14),
            _beat("kitchen", "prop_insert", "hold_board", "dad", ["smirk", "neutral"], "happy", "click",
                  "Dad tapped his morning chalkboard beside toast.",
                  props=["chalkboard_toast", "food_plate"], pause=0.14),
            _beat("school_hallway", "wide_establish", "walk_in", "gw", ["neutral", "scared_side_glance"], "tense", "door_slam",
                  "At five I finished—but doors stayed bolted!",
                  props=["door"], pause=0.14),
            _beat("school_hallway", "over_shoulder", "panic_hands", "maya", ["wide_eyed_shock", "panicked_scream"], "panic", "gasp",
                  "Maya showed her phone with kids trapped everywhere!",
                  props=["phone"], pause=0.14),
            _beat("school_hallway", "closeup_face", "recoil", "liam", ["scared_side_glance", "angry_furrowed"], "tense", "alarm",
                  "Liam spotted fresh chalk scribbled across boards!",
                  props=["chalkboard_quiz"], pause=0.14),
            _beat("school_hallway", "low_angle_hero", "point_up", "teacher", ["smirk", "angry_furrowed"], "reveal", "bass_drop",
                  "Down the hall, Teacher grinned beside a quiz button!",
                  props=["red_button", "chalkboard_quiz"], pause=0.14),
            _beat("school_hallway", "crash_zoom", "talk_fast", "teacher", ["angry_furrowed", "smirk"], "panic", "whoosh",
                  "'Bonus homework forever!' she laughed, slamming the door.",
                  props=["door"], pause=0.14),
            _beat("school_hallway", "chase_follow", "sprint_forward", "gw", ["angry_furrowed", "talking_open"], "chase", "footsteps",
                  "I slid past lockers toward the wall socket!",
                  props=["wall_socket_cord"], pause=0.14),
            _beat("school_hallway", "over_shoulder", "grab_plug", "gw", ["angry_furrowed", "talking_open"], "chase", "whoosh",
                  "Both hands locked tightly onto that heavy plug.",
                  props=["wall_socket_cord"], pause=0.14),
            _beat("school_hallway", "prop_insert", "pull_plug", "gw", ["angry_furrowed", "smirk"], "triumph", "unplug",
                  "And I unplugged the quiz cord from the wall!",
                  props=["wall_socket_cord"], pause=0.16),
            _beat("school_hallway", "wide_establish", "cheer", "maya", ["happy_grin", "smirk"], "triumph", "bell",
                  "CLICK! Every front door popped open cleanly!",
                  props=["door"], pause=0.14),
            _beat("kitchen", "push_in", "nod", "dad", ["happy_grin", "neutral"], "happy", "pop",
                  "Dad smiled and passed warm toast across.",
                  props=["food_plate"], pause=0.14),
            _beat("kitchen", "crash_zoom", "shrug", "gw", ["smirk", "happy_grin"], "triumph", "pop_ding",
                  "Always check where pop quizzes plug in.",
                  props=["chalkboard_quiz"], pause=0.35),
        ],
    },
    {
        "premise_id": "midnight_mirror_swap",
        "universe": "mirror_town_rule",
        "environment_type": "kitchen",
        "gag_candidate": True,
        "title": "In This Town, Mirrors Lock Your Reflection Outside After 9 PM #Shorts",
        "hook": "In this town, looking in a mirror after nine swaps you out.",
        "theme": "mirror_portal_mystery",
        "twist": "My reflection stepped out wearing my spare jacket until I pulled the plaza clock's mirror portal breaker.",
        "cast": [
            {"id": "mom", "preset": "mom", "label": "Mom"},
            {"id": "liam", "preset": "best_friend_boy", "label": "Liam"},
            {"id": "mayor", "preset": "mayor", "label": "Mayor"},
        ],
        "shots": [
            _beat("kitchen", "dutch_hook", "point_up", "gw", ["neutral", "wide_eyed_shock"], "curious", "bass_drop",
                  "In this town, mirrors after nine lock you outside.",
                  props=["alarm_clock"], pause=0.14),
            _beat("kitchen", "prop_insert", "idle_look", "mom", ["scared_side_glance", "neutral"], "tense", "clock_tick",
                  "Mom quickly blocked the kitchen mirror past nine!",
                  props=["alarm_clock", "door"], pause=0.14),
            _beat("kitchen", "closeup_face", "recoil", "gw", ["wide_eyed_shock", "panicked_scream"], "panic", "gasp",
                  "Too late—I blinked once and my double escaped!",
                  props=["door"], pause=0.14),
            _beat("town_square", "chase_follow", "sprint_forward", "gw", ["angry_furrowed", "panicked_scream"], "chase", "footsteps",
                  "My copy bolted outside onto the town square!",
                  props=["door"], pause=0.14),
            _beat("town_square", "over_shoulder", "panic_hands", "liam", ["wide_eyed_shock", "scared_side_glance"], "tense", "pop",
                  "Liam checked his phone seeing two of me!",
                  props=["phone"], pause=0.14),
            _beat("town_square", "low_angle_hero", "point_up", "mayor", ["smirk", "angry_furrowed"], "reveal", "bass_drop",
                  "The Mayor stood wiring a glowing red lever!",
                  props=["lever", "red_button"], pause=0.14),
            _beat("town_square", "prop_insert", "press_button", "gw", ["angry_furrowed", "talking_open"], "chase", "click",
                  "I slammed the button trapping shadows back inside.",
                  props=["red_button"], pause=0.14),
            _beat("town_square", "prop_insert", "pull_plug", "gw", ["angry_furrowed", "smirk"], "triumph", "unplug",
                  "And I unplugged the mirror cord from its wall!",
                  props=["wall_socket_cord"], pause=0.16),
            _beat("town_square", "wide_establish", "cheer", "liam", ["happy_grin", "smirk"], "triumph", "bell",
                  "POOF! My copy zipped back inside safe.",
                  props=["door"], pause=0.14),
            _beat("town_square", "push_in", "nod", "gw", ["happy_grin", "smirk"], "happy", "pop",
                  "Mom threw a blanket straight over every hallway mirror before bed.",
                  props=["door"], pause=0.14),
            _beat("town_square", "crash_zoom", "shrug", "gw", ["smirk", "happy_grin"], "triumph", "pop_ding",
                  "Wait—who brushed their teeth wearing backwards shoes just now?",
                  props=["food_plate"], pause=0.35),
        ],
    },
    {
        "premise_id": "shrink_school_lies",
        "universe": "shrinking_school",
        "environment_type": "shrink_school",
        "gag_candidate": False,
        "title": "In This Town, Every Lie At School Shrinks You One Inch #Shorts",
        "hook": "In this town, every lie at school shrinks you down one inch.",
        "theme": "shrinking_ruler_school",
        "twist": "The Principal shrinks troublemakers beside a giant yardstick to lock recess—until Greyish-wolf pulls the dial cord.",
        "cast": [
            {"id": "liam", "preset": "best_friend_boy", "label": "Liam"},
            {"id": "maya", "preset": "best_friend_girl", "label": "Maya"},
            {"id": "mayor", "preset": "mayor", "label": "Principal"},
        ],
        "shots": [
            _beat("shrink_school", "dutch_hook", "point_up", "gw", ["neutral", "wide_eyed_shock"], "curious", "bass_drop",
                  "In this town, school lies shrink you one inch.",
                  props=["giant_ruler"], pause=0.14),
            _beat("shrink_school", "prop_insert", "recoil", "liam", ["scared_side_glance", "panicked_scream"], "panic", "shrink",
                  "Liam lied about math—and shrank beneath his desk!",
                  props=["giant_ruler", "chalkboard_quiz"], scale_override={"liam": 0.48}, pause=0.14),
            _beat("shrink_school", "over_shoulder", "lean_in", "maya", ["wide_eyed_shock", "angry_furrowed"], "tense", "gasp",
                  "Maya whispered beside books towering like tall walls.",
                  props=["phone"], scale_override={"liam": 0.48, "maya": 0.62}, pause=0.14),
            _beat("shrink_school", "closeup_face", "talk_fast", "liam", ["panicked_scream", "crying"], "panic", "click",
                  "'Help!' Liam squeaked. 'My phone weighs a ton!'",
                  props=["phone"], scale_override={"liam": 0.48}, pause=0.14),
            _beat("shrink_school", "low_angle_hero", "point_up", "mayor", ["smirk", "angry_furrowed"], "reveal", "alarm",
                  "By the chalkboard grinned the Principal holding a lever!",
                  props=["lever", "giant_ruler"], pause=0.14),
            _beat("shrink_school", "prop_insert", "pull_lever", "mayor", ["smirk", "angry_furrowed"], "reveal", "whoosh",
                  "He rigged the ruler to trap noisy students!",
                  props=["lever", "giant_ruler"], pause=0.14),
            _beat("shrink_school", "chase_follow", "sprint_forward", "gw", ["angry_furrowed", "panicked_scream"], "chase", "footsteps",
                  "I leapt toward the socket behind his podium!",
                  props=["wall_socket_cord"], pause=0.14),
            _beat("shrink_school", "over_shoulder", "grab_plug", "gw", ["angry_furrowed", "talking_open"], "chase", "whoosh",
                  "Before he switched dials, I gripped that cable.",
                  props=["wall_socket_cord"], pause=0.14),
            _beat("shrink_school", "prop_insert", "pull_plug", "gw", ["angry_furrowed", "smirk"], "triumph", "unplug",
                  "And I unplugged his shrink cord from the wall!",
                  props=["wall_socket_cord", "lever"], pause=0.16),
            _beat("shrink_school", "wide_establish", "cheer", "liam", ["happy_grin", "smirk"], "triumph", "bell",
                  "POP! Kids shot right back to full height!",
                  props=["giant_ruler"], pause=0.14),
            _beat("shrink_school", "whip_pan", "panic_hands", "mayor", ["panicked_scream", "wide_eyed_shock"], "triumph", "click",
                  "Suddenly the Principal shrank ankle-high beside our sneakers!",
                  props=["giant_ruler"], scale_override={"mayor": 0.36}, pause=0.14),
            _beat("shrink_school", "crash_zoom", "shrug", "gw", ["smirk", "happy_grin"], "triumph", "pop_ding",
                  "Tell the truth—or pack a tiny lunch plate.",
                  props=["food_plate"], pause=0.35),
        ],
    },
]


# Endless standalone "In this town, ..." concepts for dynamic runs (100% standalone, human cast by default)
DYNAMIC_UNIVERSES = [
    ("town_square", "best_friend_boy", "Liam", "mayor", "Mayor",
     "In This Town, Whispering Costs Five Dollars At The Meter",
     "In this town, even whispering costs five coins at every streetlamp.",
     "the Mayor wired coin meters along Main Street straight into a hidden wall socket",
     ["treasure_gold", "red_button", "wall_socket_cord"], False),
    ("school_hallway", "best_friend_girl", "Maya", "teacher", "Teacher",
     "In This Town, Every Dream Plays Live On Hallway Screens",
     "In this town, last night's weird dream plays live on hallway doors.",
     "a glitched dream projector trapped kids inside endless yellow arcade rooms",
     ["door", "phone", "wall_socket_cord"], True),
    ("kitchen", "mom", "Mom", "mayor", "Mayor",
     "In This Town, Breakfast Clocks Run Backward After Noon",
     "In this town, every kitchen alarm clock spins backward past lunch.",
     "turning the town tower reverse cord back around restored normal time",
     ["alarm_clock", "food_plate", "wall_socket_cord"], False),
    ("town_square", "best_friend_boy", "Liam", "shopkeeper", "Shopkeeper",
     "In This Town, Basement Trapdoors Swap Houses Every Night",
     "In this town, opening any basement door drops into someone's weird dream.",
     "the Shopkeeper pulled a glitched cellar switch linking portals under the square",
     ["door", "lever", "wall_socket_cord"], True),
    ("school_hallway", "best_friend_girl", "Maya", "teacher", "Principal",
     "In This Town, Every Hallway Locker Rewinds Five Seconds",
     "In this town, touching hallway locks rewinds time backward five seconds.",
     "the Principal hid a loop coil behind the quiz board to stall summer break",
     ["chalkboard_quiz", "door", "wall_socket_cord"], False),
    ("haunted_park", "best_friend_boy", "Liam", "mayor", "Mayor",
     "In This Town, Mirror Mazes Never Let Two Friends Leave",
     "In this town, mirror doors open portals if both kids blink together.",
     "unplugging the glitch generator at midnight flipped the floor into yellow corridors",
     ["door", "red_button", "wall_socket_cord"], True),
    ("town_square", "neighbor", "Neighbor", "mayor", "Mayor",
     "In This Town, Red Crosswalk Lights Steal Your Sneakers",
     "In this town, yellow traffic poles launch red lights that pause traffic.",
     "the Mayor timed every button switch on his gold microphone amp",
     ["vehicle", "red_button", "wall_socket_cord"], False),
    ("kitchen", "dad", "Dad", "mayor", "Mayor",
     "In This Town, Toast Drops Upside Down Unless You Smile",
     "In this town, toast flips sideways if you frown before nine.",
     "the Mayor installed a mood coil beneath the streetlamp power cord",
     ["food_plate", "chalkboard_toast", "wall_socket_cord"], False),
    ("gravity_city", "best_friend_girl", "Maya", "mayor", "Mayor",
     "In This Town, Roof Doors Float Every Glitchy Tuesday",
     "In this town, roof doors glitch open upward every sunny afternoon.",
     "pulling the rooftop antenna cord opened a strange dream trapdoor down below",
     ["vehicle", "lever", "wall_socket_cord"], True),
    ("shrink_school", "best_friend_boy", "Liam", "teacher", "Teacher",
     "In This Town, Tall Hats Make You Three Feet Shorter",
     "In this town, wearing tall hats shrinks your backpack right away.",
     "flipping the ruler switch behind the desk popped backpacks normal size",
     ["giant_ruler", "lever", "wall_socket_cord"], False),
    ("town_square", "shopkeeper", "Shopkeeper", "mayor", "Mayor",
     "In This Town, Arcade High Scores Rain Gold Coins",
     "In this town, beating arcade scores unlocks a humming basement glitch.",
     "unplugging the rigged prize counter spilled tokens across Main Street",
     ["treasure_gold", "red_button", "wall_socket_cord"], True),
    ("kitchen", "mom", "Mom", "teacher", "Teacher",
     "In This Town, Phones Ring Before You Even Think",
     "In this town, phones ring seconds before you speak out loud.",
     "yanking the prediction antenna cord behind school restored privacy",
     ["phone", "alarm_clock", "wall_socket_cord"], False),
]


def _sync_beat_visuals(sh: dict[str, Any]):
    """Keep shot props & actions 1:1 aligned with spoken keywords and zero floating badges."""
    sh.pop("num_gw", None)
    sh.pop("num_other", None)
    sh.pop("num_color", None)

    txt = str(sh.get("text", "")).lower()
    props = [p for p in (sh.get("custom_props") or []) if not str(p).startswith("signboard_")]
    env = str(sh.get("environment_type") or sh.get("set") or "town_square")

    keyword_props: list[tuple[str, str]] = [
        (r"\b(?:unplug|unplugged|plug|cord|cable|socket|outlet)\b", "wall_socket_cord"),
        (r"\b(?:chalkboard|toast|pop quiz)\b", "chalkboard_quiz" if "quiz" in txt else "chalkboard_toast"),
        (r"\b(?:mic|microphone|beam|beams)\b", "golden_mic"),
        (r"\b(?:ruler|shrink|inch)\b", "giant_ruler"),
        (r"\b(?:lever|dial)\b", "lever"),
        (r"\b(?:button|switch)\b", "spaceship_console" if "spaceship" in env else "red_button"),
        (r"\b(?:door|doors|airlock|hatch|trapdoor|mirror)\b", "door"),
        (r"\b(?:phone|trivia|riddles)\b", "phone"),
        (r"\b(?:laser|blaster)\b", "laser_blaster"),
        (r"\b(?:alarm clock|clock)\b", "alarm_clock"),
        (r"\b(?:toast|plate|pie|pizza|breakfast|supper)\b", "food_plate"),
        (r"\b(?:car|bus|sneakers|traffic|street)\b", "vehicle"),
    ]
    for pat, pname in keyword_props:
        if re.search(pat, txt) and pname not in props:
            props.append(pname)

    if re.search(r"\b(?:unplug|unplugged|plug|cord|socket|outlet|cable)\b", txt):
        if "wall_socket_cord" in props:
            props.remove("wall_socket_cord")
            props.insert(0, "wall_socket_cord")
        if sh.get("gw_action") not in ("grab_plug", "pull_plug", "yank", "point_prop", "lean_in"):
            sh["gw_action"] = "pull_plug"
        if re.search(r"\b(?:unplug|unplugged|yank|yanked|pull|pulled)\b", txt):
            sh["gw_action"] = "pull_plug"
            sh["camera_move"] = "prop_insert"
            sh["cam"] = "prop_insert"
    sh["custom_props"] = props


def _split_long_shot(sh: dict[str, Any], alt_idx: int, min_words: int = 10) -> list[dict[str, Any]]:
    """Split a long multi-clause beat cleanly without changing spoken words."""
    words = sh.get("text", "").split()
    if len(words) < min_words:
        return [sh]
    mid = len(words) // 2
    split_idx = mid
    for off in range(0, min(4, mid - 2)):
        for sign in (1, -1):
            i = mid + off * sign
            if 3 <= i <= len(words) - 3:
                w = words[i - 1]
                if w.endswith(("!", "?", ",", "—", "-", ".")) or words[i].lower() in ("and", "while", "as", "until", "then"):
                    split_idx = i
                    break
        else:
            continue
        break

    t1 = " ".join(words[:split_idx]).strip()
    t2 = " ".join(words[split_idx:]).strip()
    if not t1 or not t2:
        return [sh]

    alt_cams = ("crash_zoom", "whip_pan", "closeup_face", "over_shoulder", "push_in")
    s1 = json.loads(json.dumps(sh))
    s2 = json.loads(json.dumps(sh))
    s1["text"] = t1
    s1["pause"] = round(min(0.14, float(sh.get("pause", 0.16))), 2)
    s2["text"] = t2
    if (s2.get("camera_move") or s2.get("cam")) == (s1.get("camera_move") or s1.get("cam")):
        new_cam = alt_cams[alt_idx % len(alt_cams)]
        if s2.get("camera_move") in ("dutch_hook", "prop_insert"):
            new_cam = "crash_zoom" if alt_idx % 2 == 0 else "closeup_face"
        s2["camera_move"] = new_cam
        s2["cam"] = new_cam
    _sync_beat_visuals(s1)
    _sync_beat_visuals(s2)
    return [s1, s2]


def _ensure_min_shot_cuts(story: dict[str, Any], min_shots: int = 16) -> dict[str, Any]:
    """Ensure brisk Gneef cut cadence by splitting long multi-clause shots only (zero canned sci-fi filler)."""
    for min_w in (12, 9):
        if len(story["shots"]) >= min_shots:
            break
        paced: list[dict[str, Any]] = []
        need = min_shots - len(story["shots"])
        alt = 0
        for sh in story["shots"]:
            if need > 0 and len(sh.get("text", "").split()) >= min_w:
                halves = _split_long_shot(sh, alt, min_words=min_w)
                if len(halves) == 2:
                    paced.extend(halves)
                    need -= 1
                    alt += 1
                    continue
            paced.append(sh)
        story["shots"] = paced
    return story


def load_learned_lessons() -> dict[str, Any]:
    """Read structured learned lessons & directives written by episode_learner.py."""
    if not LESSONS_PATH.exists():
        return {}
    try:
        raw = LESSONS_PATH.read_text(encoding="utf-8")
        m = re.search(r"<!--\s*LEARNED_RULES_JSON_START\s*(.*?)\s*LEARNED_RULES_JSON_END\s*-->", raw, re.DOTALL)
        if m:
            parsed = json.loads(m.group(1))
            if isinstance(parsed, dict):
                return parsed
    except Exception as exc:
        print(f"[story_generator] Warning: could not parse {LESSONS_PATH.name} ({exc})")
    return {}


def validate_story_coherence(story: dict[str, Any]) -> list[str]:
    """Validate strict standalone 'In this town, ...' opening, 35-50s word pacing, and zero floating badges/sequels."""
    issues: list[str] = []
    shots = story.get("shots") or []
    if len(shots) < 12:
        issues.append(f"too_few_shots:{len(shots)}")
    if not shots:
        return issues

    first_txt = str(shots[0].get("text") or "").strip()
    if not re.match(r"^\s*in\s+this\s+town\b", first_txt, re.IGNORECASE):
        issues.append("missing_in_this_town_hook")
    if len(first_txt.split()) > 16:
        issues.append(f"hook_too_long:{len(first_txt.split())}")

    full_txt = " ".join(str(s.get("text") or "") for s in shots)
    title_txt = str(story.get("title") or "")
    combined = f"{title_txt} {full_txt}"

    bad_patterns = (
        (r"\bep\s*#\d+\b", "episodic_numbering"),
        (r"\bepisode\s*#\d+\b", "episodic_numbering"),
        (r"\bpart\s+[234]\b", "multi_part_reference"),
        (r"\blast\s+episode\b", "sequel_reference"),
        (r"\buntil\s+tomorrow'?s\b", "sequel_tease"),
        (r"\bwhole\s+sector\b", "sci_fi_filler"),
        (r"\bsector\s+map\b", "sci_fi_filler"),
    )
    for pat, label in bad_patterns:
        if re.search(pat, combined, re.IGNORECASE):
            issues.append(f"incoherent_phrase:{label}")

    words = len(full_txt.split())
    if words < 85 or words > 165:
        issues.append(f"word_count_out_of_35_50s_range:{words}")

    for s in shots:
        if s.get("num_gw") or s.get("num_other"):
            issues.append(f"floating_badge_data_present:shot_{s.get('id', '?')}")
            break
        if any(str(p).startswith("signboard_") for p in (s.get("custom_props") or [])):
            issues.append(f"floating_signboard_prop:shot_{s.get('id', '?')}")
            break
    return issues


def _try_llm_story(
    ep_num: int,
    used_titles: list[str],
    used_premises: list[str],
    lessons: dict[str, Any] | None = None,
) -> dict[str, Any] | None:
    """Optional Gemini/OpenAI story director producing standalone 35-50s 'In this town, ...' scripts."""
    del ep_num
    gemini_key = os.environ.get("GEMINI_API_KEY", "").strip()
    openai_key = os.environ.get("OPENAI_API_KEY", "").strip()
    if not gemini_key and not openai_key:
        return None

    lessons = lessons or {}
    pref_envs = [e for e in (lessons.get("preferred_environments") or []) if e in VALID_ENVIRONMENTS]
    avoid_envs = lessons.get("avoid_environments") or []
    prompt = (
        "Write a 100% standalone Gneef-style 35-50 second Roblox Short for channel 'Greyish-wolf' (@dreamworldstales).\n"
        f"NEVER repeat these past titles or premises:\nTitles: {used_titles[-30:]}\nPremises: {used_premises[-30:]}\n"
        f"Preferred sets: {pref_envs[:4] or ['town_square', 'school_hallway', 'kitchen']} | Avoid: {avoid_envs[:3]}\n\n"
        "STRICT RULES:\n"
        "1. Shot 01 MUST open in the first 3 seconds with 'In this town, ...' (<= 14 words) stating ONE crystal-clear weird rule.\n"
        "2. Total spoken length across all shots: 100 to 132 words across 14 to 19 brisk beats (1.8-2.6s per cut, 35-50s total).\n"
        "3. 100% standalone story — NEVER mention 'Part 2', 'Ep #', past episodes, 'until tomorrow', or random space/sci-fi filler.\n"
        "4. Cause-and-effect arc: (1) 'In this town, ...' rule hook -> (2) concrete setup & stakes -> (3) sharp twist/action payoff -> (4) memorable ending.\n"
        "5. Human Roblox townspeople presets ONLY unless twist genuinely requires otherwise: mom, dad, best_friend_boy, best_friend_girl, teacher, mayor, neighbor, shopkeeper.\n"
        "6. Grounded props ONLY from: wall_socket_cord, red_button, lever, door, phone, food_plate, vehicle, chalkboard_toast, chalkboard_quiz, alarm_clock, golden_mic, beam_stream, giant_ruler, treasure_gold. NEVER emit floating text signboards or num_gw counters.\n"
        "7. Output STRICT JSON: {title, premise_id, hook, theme, twist, gag_candidate (bool: true ONLY for glitch/mirror/basement/arcade/dream/portal twist), environment_type, cast:[{id,preset,label}], shots:[{environment_type,camera_move,mood,sfx,focus,gw_action,gw_expr,custom_props,exact_character_action,pause,text}]}."
    )

    try:
        import urllib.request

        if gemini_key:
            url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash:generateContent?key={gemini_key}"
            body = json.dumps({
                "contents": [{"parts": [{"text": prompt}]}],
                "generationConfig": {"responseMimeType": "application/json", "temperature": 0.90},
            }).encode("utf-8")
            req = urllib.request.Request(url, data=body, headers={"Content-Type": "application/json"})
            with urllib.request.urlopen(req, timeout=45) as resp:
                data = json.loads(resp.read().decode("utf-8"))
            raw_text = data["candidates"][0]["content"]["parts"][0]["text"]
        else:
            url = "https://api.openai.com/v1/chat/completions"
            body = json.dumps({
                "model": "gpt-4o-mini",
                "response_format": {"type": "json_object"},
                "messages": [{"role": "user", "content": prompt}],
                "temperature": 0.90,
            }).encode("utf-8")
            req = urllib.request.Request(
                url,
                data=body,
                headers={"Content-Type": "application/json", "Authorization": f"Bearer {openai_key}"},
            )
            with urllib.request.urlopen(req, timeout=45) as resp:
                data = json.loads(resp.read().decode("utf-8"))
            raw_text = data["choices"][0]["message"]["content"]

        parsed = json.loads(raw_text)
        shots = parsed.get("shots", [])
        if not (13 <= len(shots) <= 24):
            return None
        words = sum(len(s.get("text", "").split()) for s in shots)
        if not (90 <= words <= 155):
            return None
        env_default = parsed.get("environment_type", "town_square")
        if env_default not in VALID_ENVIRONMENTS:
            env_default = "town_square"
        parsed["environment_type"] = env_default

        cast = []
        cast_ids = {"gw"}
        for c in parsed.get("cast", []):
            cid = re.sub(r"[^a-z0-9_]", "", str(c.get("id", "npc")).lower()) or "npc"
            preset = c.get("preset", "townsperson")
            if preset not in VALID_PRESETS:
                preset = "townsperson"
            cast.append({"id": cid, "preset": preset, "label": str(c.get("label", cid.title()))})
            cast_ids.add(cid)
        parsed["cast"] = cast

        for s in shots:
            s.pop("num_gw", None)
            s.pop("num_other", None)
            s.pop("num_color", None)
            env = s.get("environment_type") or s.get("set") or env_default
            if env not in VALID_ENVIRONMENTS:
                env = env_default
            s["environment_type"] = env
            s["set"] = env
            cm = s.get("camera_move") or s.get("cam") or "push_in"
            if cm not in VALID_CAM_MOVES:
                cm = "push_in"
            s["camera_move"] = cm
            s["cam"] = cm
            ex = s.get("gw_expr", ["neutral", "neutral"])
            if not isinstance(ex, list) or len(ex) < 2:
                ex = ["neutral", "neutral"]
            s["gw_expr"] = [e if e in VALID_EXPRS else "neutral" for e in ex[:2]]
            if s.get("focus") not in cast_ids:
                s["focus"] = "gw"
            s["custom_props"] = [p for p in (s.get("custom_props") or []) if not str(p).startswith("signboard_")]
            if not isinstance(s.get("exact_character_action"), dict):
                s["exact_character_action"] = {
                    "actor": "gw",
                    "action": s.get("gw_action", "idle_look"),
                    "target_prop": s["custom_props"][0] if s["custom_props"] else None,
                    "freeze": cm == "freeze_frame",
                    "two_handed": s.get("gw_action") in ("pull_plug", "grab_plug", "yank", "grab_prop"),
                }
            s["pause"] = float(max(0.12, min(0.55, float(s.get("pause", 0.16)))))
        if validate_story_coherence(parsed):
            return None
        return parsed
    except Exception as exc:
        print(f"[story_generator] LLM fallback to curated/town engine ({exc})")
        return None


def _build_dynamic_story(
    ep_num: int,
    used_ids: set[str],
    recent_envs: list[str] | None = None,
    lessons: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Build a crisp 100% standalone 35-50s 'In this town, ...' mystery episode."""
    rng = random.Random(ep_num * 7919 + 42)
    lessons = lessons or {}
    pref_envs = set(lessons.get("preferred_environments") or [])
    avoid_envs = set(lessons.get("avoid_environments") or [])
    recent_set = set((recent_envs or [])[-2:])

    scored = []
    for idx, item in enumerate(DYNAMIC_UNIVERSES):
        u_env = item[0]
        score = 0
        if u_env in pref_envs:
            score += 3
        if u_env in avoid_envs:
            score -= 4
        if u_env in recent_set:
            score -= 5
        scored.append((score, -((idx - ep_num) % len(DYNAMIC_UNIVERSES)), item))
    scored.sort(key=lambda t: (t[0], t[1]), reverse=True)
    env, helper_preset, helper_name, villain_preset, villain_name, title_base, hook_line, twist_desc, props, is_gag_fit = scored[0][2]

    pid = f"town_{env}_{re.sub(r'[^a-z0-9]+', '_', title_base.lower())[:24]}_s{ep_num}"
    while pid in used_ids:
        pid = f"{pid}_x"

    second_friend_preset = "best_friend_girl" if helper_preset != "best_friend_girl" else "best_friend_boy"
    second_friend_name = rng.choice(["Maya", "Chloe", "Zoe"] if second_friend_preset == "best_friend_girl" else ["Noah", "Owen", "Ethan"])
    main_prop = props[0]
    sec_prop = props[1]

    shots = [
        _beat(env, "dutch_hook", "point_up", "gw", ["neutral", "wide_eyed_shock"], "curious", "bass_drop",
              hook_line, props=[main_prop], pause=0.14),
        _beat("kitchen", "prop_insert", "nod", "gw", ["scared_side_glance", "talking_open"], "tense", "clock_tick",
              "Break that rule once, and alarms echo everywhere.",
              props=["alarm_clock"], pause=0.14),
        _beat(env, "over_shoulder", "lean_in", "helper", ["wide_eyed_shock", "scared_side_glance"], "tense", "pop",
              f"{helper_name} flashed a phone warning by breakfast!",
              props=["phone", "food_plate"], pause=0.14),
        _beat(env, "whip_pan", "panic_hands", "helper", ["panicked_scream", "wide_eyed_shock"], "panic", "gasp",
              f"'Something's wrong!' {helper_name} gasped beside the door.",
              props=["door"], pause=0.14),
        _beat(env, "chase_follow", "walk_in", "gw", ["scared_side_glance", "angry_furrowed"], "chase", "footsteps",
              f"{second_friend_name} and I dashed past cars outside!",
              props=["vehicle"], pause=0.14),
        _beat(env, "wide_establish", "point_prop", "friend2", ["wide_eyed_shock", "scared_side_glance"], "tense", "click",
              "Look! Red lights flashed toward Main Street!",
              props=[sec_prop], pause=0.14),
        _beat(env, "low_angle_hero", "point_up", "villain", ["smirk", "angry_furrowed"], "reveal", "bass_drop",
              f"Behind the pillar stood {villain_name} laughing loudly!",
              props=[sec_prop], pause=0.14),
        _beat(env, "crash_zoom", "talk_fast", "villain", ["angry_furrowed", "smirk"], "panic", "alarm",
              f"'Nobody stops this town rule!' {villain_name} yelled.",
              props=[main_prop], pause=0.14),
        _beat(env, "prop_insert", "press_button", "gw", ["angry_furrowed", "talking_open"], "chase", "click",
              "Wait—why did wires run under that outlet?",
              props=["wall_socket_cord", sec_prop], pause=0.14),
        _beat(env, "chase_follow", "sprint_forward", "gw", ["angry_furrowed", "panicked_scream"], "chase", "footsteps",
              "I slid behind the pillar toward the socket!",
              props=["wall_socket_cord"], pause=0.14),
        _beat(env, "over_shoulder", "grab_plug", "gw", ["angry_furrowed", "talking_open"], "chase", "whoosh",
              "Both hands gripped that heavy plug tight.",
              props=["wall_socket_cord"], pause=0.14),
        _beat(env, "prop_insert", "pull_plug", "gw", ["angry_furrowed", "smirk"], "triumph", "unplug",
              "And I unplugged the rigged cord from the wall!",
              props=["wall_socket_cord"], pause=0.16),
        _beat(env, "whip_pan", "panic_hands", "villain", ["panicked_scream", "wide_eyed_shock"], "triumph", "spark",
              f"ZAP! {villain_name} dropped the switch stunned!",
              props=[sec_prop], pause=0.14),
        _beat(env, "wide_establish", "cheer", "helper", ["happy_grin", "smirk"], "triumph", "bell",
              f"{helper_name} and {second_friend_name} cheered wildly!",
              props=["door"], pause=0.14),
        _beat("kitchen", "push_in", "nod", "gw", ["happy_grin", "smirk"], "happy", "pop",
              "At supper, warm toast smelled completely normal.",
              props=["food_plate"], pause=0.14),
        _beat(env, "crash_zoom", "shrug", "gw", ["smirk", "happy_grin"], "triumph", "pop_ding",
              "One hidden wire explained every crazy rule!",
              props=[main_prop], pause=0.35),
    ]

    return {
        "premise_id": pid,
        "universe": f"town_{env}",
        "environment_type": env,
        "gag_candidate": bool(is_gag_fit),
        "title": f"{title_base} #Shorts",
        "hook": hook_line,
        "theme": f"town_{env}_mystery",
        "twist": f"Turns out {twist_desc}—until Greyish-wolf unplugged it from the wall.",
        "cast": [
            {"id": "helper", "preset": helper_preset, "label": helper_name},
            {"id": "friend2", "preset": second_friend_preset, "label": second_friend_name},
            {"id": "villain", "preset": villain_preset, "label": villain_name},
        ],
        "shots": shots,
    }


def load_history() -> dict[str, Any]:
    EPISODES_DIR.mkdir(parents=True, exist_ok=True)
    if HISTORY_PATH.exists():
        try:
            data = json.loads(HISTORY_PATH.read_text(encoding="utf-8"))
            if isinstance(data, dict) and isinstance(data.get("episodes"), list):
                return data
        except Exception:
            pass
    return {"channel": "@dreamworldstales", "protagonist": "Greyish-wolf", "episodes": []}


def _load_queued_episodes() -> list[dict[str, Any]]:
    """Inspect local queue/ready/*.json so stockpiled episodes never reuse plots or numbers."""
    queued: list[dict[str, Any]] = []
    for sub in ("ready", "uploaded"):
        qdir = BASE_DIR / "queue" / sub
        if not qdir.exists():
            continue
        for jp in sorted(qdir.glob("*.json")):
            try:
                data = json.loads(jp.read_text(encoding="utf-8"))
                ep = data.get("episode_script") if isinstance(data.get("episode_script"), dict) else data
                if isinstance(ep, dict) and ("episode_number" in ep or "premise_id" in ep):
                    queued.append(ep)
            except Exception:
                continue
    return queued


def maybe_attach_end_gag(
    ep_num: int,
    story: dict[str, Any],
    gag_override: bool | None = None,
    fitting_prior_count: int = 0,
) -> dict[str, Any]:
    """Attach clean Backrooms Crab Rave gag on ~1 in 3 fitting episodes ONLY (glitch/mirror/basement/arcade/dream/portal)."""
    env = str(story.get("environment_type") or "town_square")
    shots = list(story.get("shots") or [])
    combined_txt = (
        f"{story.get('hook', '')} {story.get('twist', '')} "
        + " ".join(str(s.get("text", "")) for s in shots)
    )
    keyword_fit = bool(FITTING_GAG_REGEX.search(combined_txt))
    naturally_connected = bool(story.get("gag_candidate")) or keyword_fit

    if gag_override is False:
        story["end_gag"] = {"enabled": False, "type": None}
        return story

    if gag_override is True:
        should_enable = True
        if not naturally_connected:
            naturally_connected = True
    else:
        # ~1 in 3 fitting episodes trigger the connected Backrooms Crab Rave gag
        should_enable = naturally_connected and ((fitting_prior_count % 3) == 2)

    if not (should_enable and naturally_connected and shots):
        story["end_gag"] = {"enabled": False, "type": None}
        return story

    transitions: dict[str, tuple[str, str, str]] = {
        "haunted_park": (
            "arcade_basement_glitch",
            "Suddenly that basement arcade trapdoor popped wide open beneath my sneakers!",
            "Wait—why is buzzing yellow carpet playing loud rave music down here?!",
        ),
        "kitchen": (
            "mirror_portal_glitch",
            "Right behind the hallway mirror, one hidden cellar trapdoor swung open!",
            "Hold on—am I still dreaming or is there a whole dance rave down here?!",
        ),
        "town_square": (
            "basement_portal_glitch",
            "Resetting that broken clock opened a buzzing yellow trapdoor beneath Main Street!",
            "No way—why are yellow suits throwing a wild dance party underground?!",
        ),
        "gravity_city": (
            "reality_glitch_trapdoor",
            "One reality glitch dropped our rooftop door straight into buzzing yellow halls!",
            "Wait a second—am I dreaming or did we crash a weird basement rave?!",
        ),
        "school_hallway": (
            "dream_screen_portal",
            "That hallway dream projector opened a glowing floor portal right under my shoes!",
            "Seriously—why are neon suits having a crab rave beneath our school?!",
        ),
    }
    reason, line1, line2 = transitions.get(
        env,
        (
            "surreal_glitch_trapdoor",
            "Wait—that glitching exit door opened straight into endless buzzing yellow rooms!",
            "Am I hallucinating right now, or why is rave music blasting down the hall?!",
        ),
    )

    cut_beats = [
        _beat(
            env,
            "dutch_hook",
            "recoil",
            "gw",
            ["wide_eyed_shock", "panicked_scream"],
            "reveal",
            "whoosh",
            line1,
            props=["door"],
            pause=0.12,
        ),
        _beat(
            env,
            "crash_zoom",
            "shrug",
            "gw",
            ["scared_side_glance", "smirk"],
            "panic",
            "bass_drop",
            line2,
            props=["door"],
            pause=0.08,
        ),
    ]
    # Keep total spoken length crisp (~100-115 words) so story + 5.22s gag stays inside 35-50s
    base_shots = shots[:-2] if len(shots) >= 12 else shots[:-1]
    story["shots"] = base_shots + cut_beats
    story["end_gag"] = {
        "enabled": True,
        "type": "backrooms_crab_rave",
        "clip_path": GAG_CLIP_1080P60,
        "clip_path_720p30": GAG_CLIP_720P30,
        "duration_sec": GAG_CLIP_DURATION_SEC,
        "connection_reason": reason,
        "transition_lines": [line1, line2],
        "no_captions_on_gag": True,
    }
    return story


def generate_episode(
    out_path: Path | None = None,
    premise_override: str | None = None,
    episode_number_override: int | None = None,
    gag_override: bool | None = None,
) -> dict[str, Any]:
    history = load_history()
    past = history["episodes"]
    queued = _load_queued_episodes()
    known = past + queued
    ep_num = episode_number_override or (max((int(e.get("episode_number", 0)) for e in known), default=0) + 1)
    used_ids = {e.get("premise_id", "") for e in known}
    used_titles = [e.get("title", "") for e in known]
    recent_envs = [e.get("environment_type", "") for e in known[-3:]]
    fitting_prior_count = sum(
        1
        for e in known
        if FITTING_GAG_REGEX.search(f"{e.get('title','')} {e.get('hook','')} {e.get('twist','')}")
    )
    lessons = load_learned_lessons()

    story = None
    if premise_override:
        for s in CURATED_STORIES:
            if s["premise_id"] == premise_override:
                story = json.loads(json.dumps(s))
                break

    if story is None:
        story = _try_llm_story(ep_num, used_titles, list(used_ids), lessons=lessons)

    if story is None:
        curated = [s for s in CURATED_STORIES if s["premise_id"] not in used_ids]
        if curated:
            pref_envs = set(lessons.get("preferred_environments") or [])
            avoid_envs = set(lessons.get("avoid_environments") or [])
            curated_sorted = sorted(
                curated,
                key=lambda s: (
                    (2 if s.get("environment_type") in pref_envs else 0)
                    - (3 if s.get("environment_type") in avoid_envs else 0)
                    - (4 if s.get("environment_type") in recent_envs else 0)
                ),
                reverse=True,
            )
            story = json.loads(json.dumps(curated_sorted[0]))
        else:
            story = _build_dynamic_story(ep_num, used_ids, recent_envs=recent_envs, lessons=lessons)

    min_shots = max(12, int((lessons.get("pacing_targets") or {}).get("min_shots", 14)))
    story = _ensure_min_shot_cuts(story, min_shots=min_shots)
    story = maybe_attach_end_gag(
        ep_num,
        story,
        gag_override=gag_override,
        fitting_prior_count=fitting_prior_count,
    )
    if (lessons.get("hook_directives") or {}).get("open_on_dutch_hook", True) and story.get("shots"):
        story["shots"][0]["camera_move"] = "dutch_hook"
        story["shots"][0]["cam"] = "dutch_hook"

    for idx, sh in enumerate(story["shots"], start=1):
        sh["id"] = f"{idx:02d}"
        env = sh.get("environment_type") or sh.get("set") or story.get("environment_type", "town_square")
        sh["environment_type"] = env
        sh["set"] = env
        cm = sh.get("camera_move") or sh.get("cam") or "push_in"
        sh["camera_move"] = cm
        sh["cam"] = cm
        sh["custom_props"] = [p for p in (sh.get("custom_props") or []) if not str(p).startswith("signboard_")]
        _sync_beat_visuals(sh)
        if not isinstance(sh.get("exact_character_action"), dict):
            sh["exact_character_action"] = {
                "actor": "gw",
                "action": sh.get("gw_action", "idle_look"),
                "target_prop": sh["custom_props"][0] if sh["custom_props"] else None,
                "freeze": cm == "freeze_frame",
                "two_handed": sh.get("gw_action") in ("pull_plug", "grab_plug", "yank", "grab_prop"),
            }

    full_text = " ".join(s["text"] for s in story["shots"])
    word_count = len(full_text.split())
    digest = hashlib.sha256(full_text.encode("utf-8")).hexdigest()[:12]

    coherence_issues = validate_story_coherence(story)
    if coherence_issues:
        raise RuntimeError(f"Generated story failed standalone coherence check: {coherence_issues}")

    episode = {
        "episode_number": ep_num,
        "generated_at_ist": dt.datetime.now(IST).isoformat(),
        "channel": "@dreamworldstales",
        "protagonist": "Greyish-wolf",
        "word_count": word_count,
        "story_hash": digest,
        "learned_lessons_applied": bool(lessons),
        "applied_hook_directives": lessons.get("hook_directives", {}),
        **story,
    }

    WORK_DIR.mkdir(parents=True, exist_ok=True)
    target = out_path or (WORK_DIR / "episode_script.json")
    target.write_text(json.dumps(episode, indent=2), encoding="utf-8")
    print(
        f"Generated Episode #{ep_num} ({episode.get('environment_type')}, gag={bool((episode.get('end_gag') or {}).get('enabled'))}): "
        f"{episode['title']} ({len(episode['shots'])} shots, {word_count} words) -> {target}"
    )
    return episode


def commit_episode_to_history(script_path: Path | None = None, youtube_video_id: str | None = None, publish_at: str | None = None):
    sp = script_path or (WORK_DIR / "episode_script.json")
    ep = json.loads(sp.read_text(encoding="utf-8"))
    history = load_history()
    existing_hashes = {e.get("story_hash") for e in history["episodes"]}
    if ep["story_hash"] in existing_hashes:
        print(f"Episode #{ep['episode_number']} already logged in {HISTORY_PATH}")
        return

    qa_warnings: list[str] = []
    qa_report_p = WORK_DIR / "qa" / "qa_alignment_report.json"
    if qa_report_p.exists():
        try:
            qa_data = json.loads(qa_report_p.read_text(encoding="utf-8"))
            if qa_data.get("auto_revise_shots"):
                qa_warnings = [f"flagged_shots:{','.join(qa_data['auto_revise_shots'])}"]
        except Exception:
            pass

    entry = {
        "episode_number": ep["episode_number"],
        "date_ist": dt.datetime.now(IST).strftime("%Y-%m-%d"),
        "premise_id": ep["premise_id"],
        "environment_type": ep.get("environment_type", "town_square"),
        "title": ep["title"],
        "hook": ep["hook"],
        "theme": ep["theme"],
        "twist": ep["twist"],
        "word_count": ep["word_count"],
        "shots": len(ep["shots"]),
        "story_hash": ep["story_hash"],
        "learned_lessons_applied": bool(ep.get("learned_lessons_applied", False)),
        "qa_warnings": qa_warnings,
        "youtube_video_id": youtube_video_id,
        "publish_at_ist": publish_at,
    }
    history["episodes"].append(entry)
    tmp_hist = HISTORY_PATH.with_suffix(f".tmp.{os.getpid()}")
    tmp_hist.write_text(json.dumps(history, indent=2), encoding="utf-8")
    tmp_hist.replace(HISTORY_PATH)
    if youtube_video_id and publish_at:
        try:
            from youtube_uploader import record_slot_event
            record_slot_event(publish_at, "filled", source="commit_history", episode_number=ep["episode_number"], video_id=youtube_video_id)
        except Exception:
            pass
    print(f"Logged Episode #{entry['episode_number']} ({entry['premise_id']}) -> {HISTORY_PATH}")


def main():
    parser = argparse.ArgumentParser(description="Greyish-wolf Standalone Town Story Generator")
    parser.add_argument("--out", type=Path, default=WORK_DIR / "episode_script.json")
    parser.add_argument("--premise", type=str, default=None, help="Optional premise_id override (e.g. word_limit_100)")
    parser.add_argument("--episode-number", type=int, default=None)
    parser.add_argument("--gag", action="store_true", help="Force-enable end-of-story Backrooms gag if connected")
    parser.add_argument("--no-gag", action="store_true", help="Disable end-of-story gag")
    parser.add_argument("--commit-history", action="store_true")
    parser.add_argument("--video-id", type=str, default=None)
    parser.add_argument("--publish-at", type=str, default=None)
    args = parser.parse_args()

    gag_ov = True if args.gag else (False if args.no_gag else None)
    if args.commit_history:
        commit_episode_to_history(args.out, args.video_id, args.publish_at)
    else:
        generate_episode(args.out, premise_override=args.premise, episode_number_override=args.episode_number, gag_override=gag_ov)


if __name__ == "__main__":
    main()
