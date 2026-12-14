"""Gneef-grade 6-act standalone 'In This Town...' story generator for Greyish-wolf (@dreamworldstales)."""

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
FAILED_ATTEMPTS_PATH = WORK_DIR / "failed_attempts.json"

GAG_CLIP_1080P60 = "assets/gags/backrooms_crab_rave_clean.mp4"
GAG_CLIP_720P30 = "assets/gags/backrooms_crab_rave_clean_720p30.mp4"
GAG_CLIP_DURATION_SEC = 5.22

TARGET_MIN_SHOTS = 26
TARGET_MAX_SHOTS = 32
TARGET_MIN_WORDS = 200
TARGET_MAX_WORDS = 255

SURREAL_GAG_ENVS = {
    "haunted_park",
    "gravity_city",
    "shrink_school",
    "spaceship_bridge",
    "underwater_lab",
    "billionaire_bunker",
}
FITTING_GAG_REGEX = re.compile(
    r"\b(?:glitch|glitches|glitched|mirror|mirrors|basement|arcade|dream|dreams|dreaming|portal|trapdoor|hallucinat(?:e|ing|ion)|warp|dimension|backrooms)\b",
    re.IGNORECASE,
)

IST = dt.timezone(dt.timedelta(hours=5, minutes=30))

VALID_ENVIRONMENTS = {
    "kitchen",
    "living_room",
    "school_hallway",
    "town_square",
    "house_exterior",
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
    "lawyer",
    "classmate_a",
    "classmate_b",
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
    "happy",
    "happy_grin",
    "curious",
    "shocked",
    "wide_eyed_shock",
    "panicked_scream",
    "scared_side_glance",
    "sad",
    "sad_frown",
    "sad_tear",
    "crying",
    "angry",
    "angry_furrowed",
    "determined",
    "smirk",
    "sweating_nervous",
    "blink_closed",
    "talking_open",
    "sleeping",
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
    act: int | None = None,
    time_of_day: str = "day",
) -> dict[str, Any]:
    """Build one crisp 3D visual beat (no floating mid-air badges or text)."""
    del num_gw, num_color, num_other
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
        "time_of_day": time_of_day,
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
    if act is not None:
        b["act"] = int(act)
    if scale_override:
        b["scale_override"] = scale_override
    if actor_positions:
        b["actor_positions"] = actor_positions
    return b


CURATED_STORIES: list[dict[str, Any]] = [
    {
        "premise_id": "robocats_factory",
        "universe": "suburban_robocats_mystery",
        "environment_type": "town_square",
        "gag_candidate": False,
        "title": "In This Town, Everyone Has A Cat Until One Vanished #Shorts",
        "hook": "In this town, everyone has a cat and no one sleeps alone.",
        "theme": "robocats_underground_factory",
        "twist": "My loyal cat Lust broke free of underground factory control to save us, but the man behind the microphone was still out there.",
        "cast": [
            {"id": "max", "preset": "best_friend_boy", "label": "Max"},
            {"id": "mom", "preset": "mom", "label": "Mom"},
            {"id": "mayor", "preset": "mayor", "label": "Voice On Mic"},
            {"id": "robocat", "preset": "robot", "label": "Factory Bots"},
        ],
        "shots": [
            # Act 1 (0-10s): Cozy town rule & named cast
            _beat("kitchen", "dutch_hook", "point_up", "gw", ["neutral", "happy_grin"], "curious", "bass_drop",
                  "In this town, everyone has a loyal cat.", props=["cat_pet"], pause=0.16, act=1),
            _beat("kitchen", "wide_establish", "nod", "gw", ["happy_grin", "neutral"], "happy", "cat_meow",
                  "Every night, your cat curls warmly beside you.", props=["cat_pet"], pause=0.14, act=1),
            _beat("kitchen", "prop_insert", "idle_look", "gw", ["happy_grin", "smirk"], "happy", "pop",
                  "By dawn it leaves a wrapped Minecraft-style gift.", props=["gift_box", "cat_pet"], pause=0.14, act=1),
            _beat("town_square", "over_shoulder", "wave", "max", ["happy_grin", "neutral"], "happy", "cat_meow",
                  "My dark cat Lust hated Max's tabby, Ginger.", props=["cat_pet", "ginger_cat"], pause=0.14, act=1),
            # Act 2 (10-24s): Neighborhood life & the exact anomaly
            _beat("town_square", "wide_establish", "walk_in", "gw", ["neutral", "happy_grin"], "curious", "footsteps",
                  "Sunny afternoons, neighbors walked pets past parked cars.", props=["vehicle", "cat_pet"], pause=0.14, act=2),
            _beat("town_square", "whip_pan", "recoil", "max", ["wide_eyed_shock", "scared_side_glance"], "tense", "cat_hiss",
                  "Then near Main Street, Ginger hissed fiercely at Lust!", props=["cat_pet", "ginger_cat"], pause=0.14, act=2),
            _beat("town_square", "crash_zoom", "panic_hands", "gw", ["wide_eyed_shock", "panicked_scream"], "panic", "cat_hiss",
                  "Both cats fought wildly until we grabbed them!", props=["cat_pet", "ginger_cat"], pause=0.14, act=2),
            _beat("kitchen", "over_shoulder", "pull_lever", "max", ["scared_side_glance", "angry_furrowed"], "tense", "door_slam",
                  "Max and I carried them inside and locked doors.", props=["door", "cat_pet"], pause=0.14, act=2),
            _beat("kitchen", "closeup_face", "recoil", "gw", ["wide_eyed_shock", "sweating_nervous"], "tense", "clock_tick",
                  "Next morning beside my clock, Lust left only fur!", props=["alarm_clock", "cat_pet"], pause=0.16, act=2),
            # Act 3 (24-44s): Step-by-step tracking -> Shocking reveal
            _beat("haunted_park", "chase_follow", "walk_in", "gw", ["sweating_nervous", "angry_furrowed"], "tense", "footsteps",
                  "Heart racing, I tracked Lust's fur into dark woods.", props=["cat_pet"], pause=0.14, act=3),
            _beat("haunted_park", "prop_insert", "lean_in", "gw", ["wide_eyed_shock", "scared_side_glance"], "tense", "whoosh",
                  "Deep beneath oaks, mist leaked from an old shaft.", props=[], pause=0.14, act=3),
            _beat("haunted_park", "over_shoulder", "grab_prop", "gw", ["angry_furrowed", "scared_side_glance"], "tense", "hatch_creak",
                  "I pulled open its rusted door and climbed down.", props=["door"], pause=0.16, act=3),
            _beat("billionaire_bunker", "wide_establish", "recoil", "gw", ["wide_eyed_shock", "panicked_scream"], "reveal", "bass_drop",
                  "My light lit a roaring underground factory deep below!", props=["spaceship_console"], pause=0.18, act=3),
            _beat("billionaire_bunker", "prop_insert", "idle_look", "robocat", ["neutral", "angry_furrowed"], "reveal", "factory_hum",
                  "Conveyors pressed red sensors into cold metal robot cats!", props=["red_button", "cat_pet"], pause=0.14, act=3),
            _beat("billionaire_bunker", "closeup_face", "recoil", "gw", ["panicked_scream", "wide_eyed_shock"], "panic", "gasp",
                  "Every robocat hid tiny microphones right inside its chest!", props=["golden_mic"], pause=0.14, act=3),
            _beat("billionaire_bunker", "low_angle_hero", "point_up", "robocat", ["angry_furrowed", "wide_eyed_shock"], "panic", "factory_hum",
                  "Villains planned replacing real pets to conquer our town!", props=["golden_mic", "red_button"], pause=0.16, act=3),
            # Act 4 (44-60s): Confide in Max + Plan + Infiltration
            _beat("kitchen", "over_shoulder", "talk_fast", "max", ["wide_eyed_shock", "angry_furrowed"], "tense", "pop",
                  "Rushing home, I showed Max phone photos over breakfast.", props=["phone", "food_plate"], pause=0.14, act=4),
            _beat("kitchen", "closeup_face", "nod", "max", ["angry_furrowed", "smirk"], "tense", "click",
                  "Max nodded fast—Ginger had started acting strange too.", props=["phone", "ginger_cat"], pause=0.14, act=4),
            _beat("haunted_park", "push_in", "lean_in", "gw", ["smirk", "angry_furrowed"], "chase", "whoosh",
                  "Together we planned sneaking inside via a scrap cart.", props=["vehicle"], pause=0.14, act=4),
            _beat("billionaire_bunker", "chase_follow", "walk_in", "max", ["scared_side_glance", "angry_furrowed"], "chase", "footsteps",
                  "Hiding under tangled wires, our cart rolled quietly underground.", props=["vehicle"], pause=0.14, act=4),
            _beat("billionaire_bunker", "over_shoulder", "idle_look", "gw", ["scared_side_glance", "talking_open"], "tense", "factory_hum",
                  "We slipped through steel doors onto the main floor.", props=["door"], pause=0.16, act=4),
            # Act 5 (60-76s): Alarm + Cornered + Lust loyalty twist
            _beat("billionaire_bunker", "whip_pan", "recoil", "max", ["panicked_scream", "wide_eyed_shock"], "panic", "intercom",
                  "CLANG! One wrench dropped, blasting intercom alerts: 'Intruders detected!'", props=["golden_mic"], pause=0.16, act=5),
            _beat("billionaire_bunker", "wide_establish", "panic_hands", "robocat", ["angry_furrowed", "smirk"], "panic", "alarm",
                  "Dozens of glowing robocats whirled around and boxed us in!", props=["laser_blaster"], pause=0.14, act=5),
            _beat("billionaire_bunker", "low_angle_hero", "talk_fast", "mayor", ["angry_furrowed", "smirk"], "panic", "intercom",
                  "'Attack those kids!' ordered a voice on the speaker!", props=["golden_mic"], pause=0.14, act=5),
            _beat("billionaire_bunker", "crash_zoom", "cheer", "gw", ["wide_eyed_shock", "happy_grin"], "reveal", "cat_hiss",
                  "Suddenly real Lust broke mind control and clawed them back!", props=["cat_pet", "red_button"], pause=0.16, act=5),
            _beat("billionaire_bunker", "prop_insert", "pull_plug", "gw", ["angry_furrowed", "smirk"], "triumph", "unplug",
                  "Max jammed switches while I unplugged the master cord!", props=["red_button", "wall_socket_cord"], pause=0.20, act=5),
            # Act 6 (76-88s): Happy resolution + Chilling cliffhanger
            _beat("town_square", "wide_establish", "cheer", "max", ["happy_grin", "smirk"], "triumph", "warm_chime",
                  "Lights died, and every real cat dashed safely home.", props=["cat_pet", "ginger_cat"], pause=0.16, act=6),
            _beat("kitchen", "push_in", "shrug", "gw", ["happy_grin", "scared_side_glance"], "reveal", "pop_ding",
                  "Lust saved us, yet the man behind the mic escaped.", props=["cat_pet", "golden_mic"], pause=0.42, act=6),
        ],
    },
    {
        "premise_id": "bandaged_blue_eyes",
        "universe": "blue_eyes_prophecy_town",
        "environment_type": "school_hallway",
        "gag_candidate": False,
        "title": "In This Town, Mom Bandaged My Blue Eyes For Eight Years #Shorts",
        "hook": "In this town, a mother bandaged her son's eyes for eight years.",
        "theme": "blue_eyes_prophecy_arson",
        "twist": "Ripping off his blindfold during a school fire revealed heat-seeing blue eyes and exposed the arsonist Mayor.",
        "cast": [
            {"id": "mom", "preset": "mom", "label": "Mom"},
            {"id": "leo", "preset": "best_friend_boy", "label": "Leo"},
            {"id": "teacher", "preset": "teacher", "label": "Ms. Vance"},
            {"id": "mayor", "preset": "mayor", "label": "Mayor"},
        ],
        "shots": [
            # Act 1 (0-10s)
            _beat("kitchen", "dutch_hook", "point_up", "gw", ["sad_frown", "scared_side_glance"], "curious", "bass_drop",
                  "In this town, a mom bandaged my eyes eight years.", props=[], pause=0.16, act=1),
            _beat("kitchen", "closeup_face", "idle_look", "mom", ["sad_frown", "scared_side_glance"], "tense", "pop",
                  "I was born with our town's only blue eyes.", props=[], pause=0.14, act=1),
            _beat("town_square", "over_shoulder", "walk_in", "leo", ["scared_side_glance", "neutral"], "tense", "whoosh",
                  "Neighbors had brown eyes and feared an old legend.", props=[], pause=0.14, act=1),
            _beat("kitchen", "push_in", "nod", "mom", ["sad_frown", "neutral"], "happy", "cat_meow",
                  "Each dawn Mom wrapped bandages beside warm breakfast toast.", props=["food_plate"], pause=0.14, act=1),
            # Act 2 (10-24s)
            _beat("school_hallway", "wide_establish", "walk_in", "leo", ["happy_grin", "neutral"], "curious", "footsteps",
                  "Friend Leo guided me past green lockers daily.", props=[], pause=0.14, act=2),
            _beat("school_hallway", "over_shoulder", "talk_fast", "teacher", ["neutral", "smirk"], "curious", "click",
                  "I learned every class purely by listening closely.", props=[], pause=0.14, act=2),
            _beat("school_hallway", "prop_insert", "idle_look", "gw", ["scared_side_glance", "wide_eyed_shock"], "tense", "fire_crackle",
                  "Then at two o'clock, black smoke poured under doors!", props=["door", "smoke_plume"], pause=0.14, act=2),
            _beat("school_hallway", "whip_pan", "press_button", "leo", ["panicked_scream", "wide_eyed_shock"], "panic", "spark",
                  "Leo smashed the alarm button, yet cut wires stayed silent!", props=["red_button"], pause=0.14, act=2),
            _beat("school_hallway", "crash_zoom", "recoil", "teacher", ["panicked_scream", "crying"], "panic", "door_slam",
                  "Someone jammed the exit lever outside, trapping our class!", props=["lever"], pause=0.16, act=2),
            # Act 3 (24-44s)
            _beat("school_hallway", "closeup_face", "panic_hands", "gw", ["scared_side_glance", "panicked_scream"], "panic", "fire_crackle",
                  "Thick gray smoke filled halls while panicked classmates coughed!", props=["smoke_plume"], pause=0.14, act=3),
            _beat("school_hallway", "over_shoulder", "lean_in", "gw", ["wide_eyed_shock", "angry_furrowed"], "tense", "footsteps",
                  "Listening carefully, I heard heavy boots climb onto the roof!", props=[], pause=0.14, act=3),
            _beat("school_hallway", "push_in", "recoil", "mayor", ["smirk", "angry_furrowed"], "reveal", "intercom",
                  "A speaker crackled loudly: 'No witnesses escape this school!'", props=["golden_mic"], pause=0.16, act=3),
            _beat("school_hallway", "closeup_face", "idle_look", "gw", ["sad_frown", "angry_furrowed"], "tense", "gasp",
                  "Mom warned showing my eyes would frighten every neighbor.", props=[], pause=0.14, act=3),
            _beat("school_hallway", "prop_insert", "grab_prop", "gw", ["angry_furrowed", "wide_eyed_shock"], "reveal", "bass_drop",
                  "Still, waiting meant losing Leo—so I grabbed the knot.", props=[], pause=0.14, act=3),
            _beat("school_hallway", "crash_zoom", "recoil", "gw", ["wide_eyed_shock", "angry_furrowed"], "reveal", "whoosh",
                  "One fierce rip tore eight years of bandages completely off!", props=[], pause=0.16, act=3),
            _beat("school_hallway", "wide_establish", "point_up", "gw", ["wide_eyed_shock", "smirk"], "reveal", "spark",
                  "My blue eyes saw cool air cracks through smoke!", props=["smoke_plume"], pause=0.16, act=3),
            # Act 4 (44-60s)
            _beat("school_hallway", "over_shoulder", "talk_fast", "leo", ["wide_eyed_shock", "happy_grin"], "chase", "pop",
                  "Leo gasped at my eyes while I whispered plans.", props=[], pause=0.14, act=4),
            _beat("school_hallway", "prop_insert", "point_prop", "gw", ["angry_furrowed", "talking_open"], "chase", "click",
                  "My sight found one floor hatch behind science lockers.", props=["floor_hatch"], pause=0.14, act=4),
            _beat("school_hallway", "chase_follow", "walk_in", "gw", ["angry_furrowed", "talking_open"], "chase", "footsteps",
                  "Holding Leo, I guided twenty kids past thick haze.", props=["smoke_plume"], pause=0.14, act=4),
            _beat("school_hallway", "prop_insert", "pull_lever", "leo", ["angry_furrowed", "smirk"], "chase", "hatch_creak",
                  "Together we pried that steel hatch wide open!", props=["lever", "floor_hatch"], pause=0.14, act=4),
            _beat("house_exterior", "orbit_left", "sprint_forward", "gw", ["wide_eyed_shock", "angry_furrowed"], "chase", "whoosh",
                  "Everyone climbed safely underneath the smoking roof walkway!", props=["smoke_plume"], pause=0.16, act=4),
            # Act 5 (60-76s)
            _beat("town_square", "low_angle_hero", "point_up", "mayor", ["smirk", "angry_furrowed"], "panic", "alarm",
                  "Looking up, we saw the Mayor holding alarm cords!", props=["wall_socket_cord"], pause=0.14, act=5),
            _beat("town_square", "whip_pan", "panic_hands", "mayor", ["panicked_scream", "angry_furrowed"], "panic", "intercom",
                  "'Shut gates!' he roared smashing his courtyard switch!", props=["red_button", "iron_gate"], pause=0.14, act=5),
            _beat("town_square", "chase_follow", "sprint_forward", "leo", ["angry_furrowed", "wide_eyed_shock"], "chase", "spark",
                  "Iron doors slammed as sparks dropped beside everyone!", props=["iron_gate"], pause=0.14, act=5),
            _beat("town_square", "over_shoulder", "grab_plug", "gw", ["angry_furrowed", "smirk"], "triumph", "whoosh",
                  "My blue sight pinpointed his rigged gate cord fast.", props=["wall_socket_cord"], pause=0.14, act=5),
            _beat("town_square", "prop_insert", "pull_plug", "gw", ["angry_furrowed", "happy_grin"], "triumph", "unplug",
                  "I yanked his cord out as sirens arrived!", props=["wall_socket_cord", "vehicle"], pause=0.20, act=5),
            # Act 6 (76-88s)
            _beat("town_square", "wide_establish", "cheer", "mom", ["happy_grin", "crying"], "triumph", "warm_chime",
                  "Mom hugged me weeping while neighbors cheered proudly.", props=[], pause=0.16, act=6),
            _beat("kitchen", "push_in", "shrug", "gw", ["smirk", "scared_side_glance"], "reveal", "pop_ding",
                  "Everyone trusts my blue eyes, yet the Mayor vanished.", props=[], pause=0.42, act=6),
        ],
    },
    {
        "premise_id": "midnight_shadow_swap",
        "universe": "shadow_five_minutes_town",
        "environment_type": "town_square",
        "gag_candidate": False,
        "title": "In This Town, Your Shadow Walks Free At Midnight #Shorts",
        "hook": "In this town, shadows mimic people until midnight sets them free.",
        "theme": "shadow_swap_vault",
        "twist": "My shadow led me beneath the clocktower to rescue real citizens sealed behind mirror doors, though one rogue shadow escaped.",
        "cast": [
            {"id": "maya", "preset": "best_friend_girl", "label": "Maya"},
            {"id": "mom", "preset": "mom", "label": "Mom"},
            {"id": "mayor", "preset": "mayor", "label": "Caretaker"},
            {"id": "shadow", "preset": "ghost", "label": "My Shadow"},
        ],
        "shots": [
            # Act 1
            _beat("kitchen", "dutch_hook", "point_up", "gw", ["neutral", "wide_eyed_shock"], "curious", "bass_drop",
                  "In this town, your shadow copies you until midnight.", props=["alarm_clock"], pause=0.16, act=1),
            _beat("kitchen", "wide_establish", "nod", "mom", ["happy_grin", "neutral"], "happy", "clock_tick",
                  "For five midnight minutes, shadows walk completely free alone.", props=["alarm_clock"], pause=0.14, act=1),
            _beat("kitchen", "over_shoulder", "wave", "maya", ["happy_grin", "smirk"], "happy", "pop",
                  "Mostly they waved cheerfully at friend Maya.", props=["food_plate"], pause=0.14, act=1),
            _beat("kitchen", "prop_insert", "idle_look", "gw", ["neutral", "scared_side_glance"], "curious", "click",
                  "Mom always locked our door before eleven fifty-five.", props=["door"], pause=0.14, act=1),
            # Act 2
            _beat("town_square", "wide_establish", "walk_in", "gw", ["neutral", "scared_side_glance"], "curious", "footsteps",
                  "All week neighbors walked past strangely pale and stiff.", props=["alarm_clock"], pause=0.14, act=2),
            _beat("town_square", "over_shoulder", "talk_fast", "maya", ["scared_side_glance", "wide_eyed_shock"], "tense", "pop",
                  "Even bakers stared silently past phones without blinking!", props=["phone"], pause=0.14, act=2),
            _beat("kitchen", "closeup_face", "recoil", "gw", ["wide_eyed_shock", "scared_side_glance"], "tense", "clock_tick",
                  "Tuesday at midnight, my shadow slipped outdoors alone!", props=["alarm_clock"], pause=0.14, act=2),
            _beat("town_square", "whip_pan", "grab_prop", "shadow", ["angry_furrowed", "wide_eyed_shock"], "panic", "click",
                  "It busted one brass switch and stole keys!", props=["red_button"], pause=0.14, act=2),
            _beat("town_square", "crash_zoom", "point_prop", "shadow", ["scared_side_glance", "wide_eyed_shock"], "tense", "gasp",
                  "Then it waved urgently, begging me to follow!", props=["door"], pause=0.16, act=2),
            # Act 3
            _beat("town_square", "chase_follow", "walk_in", "gw", ["scared_side_glance", "angry_furrowed"], "tense", "footsteps",
                  "I tracked silent footsteps toward dark park bushes.", props=["door"], pause=0.14, act=3),
            _beat("haunted_park", "prop_insert", "grab_prop", "shadow", ["angry_furrowed", "talking_open"], "tense", "hatch_creak",
                  "Behind thick hedges, my shadow opened a cellar!", props=["door"], pause=0.14, act=3),
            _beat("billionaire_bunker", "wide_establish", "recoil", "gw", ["wide_eyed_shock", "panicked_scream"], "reveal", "bass_drop",
                  "Down wet steps glowed a massive mirror vault!", props=["door"], pause=0.16, act=3),
            _beat("billionaire_bunker", "over_shoulder", "panic_hands", "mom", ["sad_frown", "panicked_scream"], "reveal", "glass_break",
                  "Real citizens stood trapped behind locked glass doors!", props=["door"], pause=0.14, act=3),
            _beat("billionaire_bunker", "closeup_face", "recoil", "gw", ["panicked_scream", "wide_eyed_shock"], "panic", "gasp",
                  "Fake shadows marched upstairs replacing our entire town!", props=["door"], pause=0.14, act=3),
            _beat("billionaire_bunker", "low_angle_hero", "point_up", "mayor", ["smirk", "angry_furrowed"], "reveal", "factory_hum",
                  "One masked Caretaker turned glowing prison levers across tiles.", props=["lever"], pause=0.14, act=3),
            _beat("billionaire_bunker", "prop_insert", "idle_look", "gw", ["angry_furrowed", "scared_side_glance"], "tense", "clock_tick",
                  "At twelve-oh-four, my shadow raced home beside me.", props=["alarm_clock"], pause=0.16, act=3),
            # Act 4
            _beat("kitchen", "over_shoulder", "talk_fast", "maya", ["wide_eyed_shock", "angry_furrowed"], "tense", "pop",
                  "Next noon I showed Maya vault photos indoors.", props=["phone", "door"], pause=0.14, act=4),
            _beat("kitchen", "closeup_face", "nod", "maya", ["angry_furrowed", "smirk"], "chase", "click",
                  "Maya packed flashlights and mapped our midnight plan.", props=["alarm_clock"], pause=0.14, act=4),
            _beat("town_square", "push_in", "walk_in", "gw", ["angry_furrowed", "scared_side_glance"], "chase", "footsteps",
                  "Before twelve we hid inside a supply cart.", props=["vehicle", "door"], pause=0.14, act=4),
            _beat("billionaire_bunker", "chase_follow", "lean_in", "maya", ["scared_side_glance", "talking_open"], "chase", "hatch_creak",
                  "At midnight bells, my shadow pulled decoy levers!", props=["lever"], pause=0.14, act=4),
            _beat("billionaire_bunker", "over_shoulder", "grab_prop", "gw", ["angry_furrowed", "talking_open"], "chase", "whoosh",
                  "Maya and I sprinted toward the power cord.", props=["wall_socket_cord"], pause=0.16, act=4),
            # Act 5
            _beat("billionaire_bunker", "whip_pan", "recoil", "mayor", ["angry_furrowed", "panicked_scream"], "panic", "intercom",
                  "ALARMS screamed! 'Lock vault four!' yelled his mic!", props=["golden_mic", "alarm_clock"], pause=0.16, act=5),
            _beat("billionaire_bunker", "crash_zoom", "panic_hands", "maya", ["panicked_scream", "wide_eyed_shock"], "panic", "alarm_clock",
                  "Heavy doors dropped, blocking Maya from the cord!", props=["door", "wall_socket_cord"], pause=0.14, act=5),
            _beat("billionaire_bunker", "low_angle_hero", "talk_fast", "mayor", ["smirk", "angry_furrowed"], "panic", "bell",
                  "'Midnight ends!' he jeered pressing his red button!", props=["red_button"], pause=0.14, act=5),
            _beat("billionaire_bunker", "prop_insert", "pull_lever", "shadow", ["angry_furrowed", "wide_eyed_shock"], "reveal", "whoosh",
                  "Defying midnight, my loyal shadow tackled his knees!", props=["red_button"], pause=0.16, act=5),
            _beat("billionaire_bunker", "over_shoulder", "pull_plug", "gw", ["angry_furrowed", "smirk"], "triumph", "unplug",
                  "I gripped and unplugged every mirror cell free!", props=["wall_socket_cord"], pause=0.20, act=5),
            # Act 6
            _beat("town_square", "wide_establish", "cheer", "mom", ["happy_grin", "crying"], "triumph", "warm_chime",
                  "Families burst outdoors hugging tightly beneath town clocks.", props=["alarm_clock"], pause=0.16, act=6),
            _beat("town_square", "push_in", "shrug", "gw", ["smirk", "scared_side_glance"], "reveal", "pop_ding",
                  "My shadow cheered, yet one rogue escaped Main Street.", props=["door"], pause=0.42, act=6),
        ],
    },
    {
        "premise_id": "borrowed_voices_jar",
        "universe": "bottled_voices_town",
        "environment_type": "town_square",
        "gag_candidate": False,
        "title": "In This Town, Speaking Past Sunset Costs A Glass Jar #Shorts",
        "hook": "In this town, speaking after sunset requires buying bottled voices.",
        "theme": "apothecary_voice_titan",
        "twist": "The Apothecary stole real human voices into glowing jars until we shattered the cellar pipe before feeding the sleeping titan.",
        "cast": [
            {"id": "maya", "preset": "best_friend_girl", "label": "Maya"},
            {"id": "lily", "preset": "best_friend_girl", "label": "Lily"},
            {"id": "shopkeeper", "preset": "shopkeeper", "label": "Apothecary"},
        ],
        "shots": [
            # Act 1
            _beat("town_square", "dutch_hook", "point_up", "gw", ["neutral", "wide_eyed_shock"], "curious", "bass_drop",
                  "In this town, nobody speaks past sunset without jars.", props=["door"], pause=0.16, act=1),
            _beat("town_square", "wide_establish", "walk_in", "shopkeeper", ["smirk", "neutral"], "curious", "coin_clink",
                  "Families bought glowing voice jars from our corner Shopkeeper.", props=["treasure_gold"], pause=0.14, act=1),
            _beat("kitchen", "over_shoulder", "nod", "lily", ["happy_grin", "neutral"], "happy", "pop",
                  "Opening one beside supper let warm friendly words float.", props=["food_plate"], pause=0.14, act=1),
            _beat("kitchen", "closeup_face", "wave", "maya", ["happy_grin", "smirk"], "happy", "clock_tick",
                  "Little sister Lily laughed loudly while Maya visited home.", props=["alarm_clock"], pause=0.14, act=1),
            # Act 2
            _beat("town_square", "wide_establish", "walk_in", "gw", ["neutral", "scared_side_glance"], "curious", "footsteps",
                  "Past six bells, streets stayed silent behind shut doors.", props=["alarm_clock", "door"], pause=0.14, act=2),
            _beat("town_square", "whip_pan", "recoil", "lily", ["wide_eyed_shock", "crying"], "panic", "glass_break",
                  "Walking home, Lily tripped and shattered her voice jar!", props=["treasure_gold"], pause=0.16, act=2),
            _beat("kitchen", "closeup_face", "crying", "lily", ["crying", "sad_frown"], "panic", "gasp",
                  "Lily cried desperately, yet zero sound left her throat!", props=["food_plate"], pause=0.14, act=2),
            _beat("town_square", "over_shoulder", "talk_fast", "shopkeeper", ["angry_furrowed", "smirk"], "tense", "door_slam",
                  "The Shopkeeper coldly slammed his door and turned away.", props=["door"], pause=0.14, act=2),
            _beat("town_square", "prop_insert", "idle_look", "gw", ["angry_furrowed", "scared_side_glance"], "tense", "whoosh",
                  "Strangely, glowing dust drifted from shards down his alley!", props=["door"], pause=0.16, act=2),
            # Act 3
            _beat("haunted_park", "chase_follow", "walk_in", "gw", ["scared_side_glance", "angry_furrowed"], "tense", "footsteps",
                  "Following muddy tracks past crates, I reached a cellar.", props=["door"], pause=0.14, act=3),
            _beat("haunted_park", "prop_insert", "lean_in", "gw", ["wide_eyed_shock", "scared_side_glance"], "tense", "hatch_creak",
                  "Picking its lock quietly, I crept down dark stairs.", props=["door"], pause=0.14, act=3),
            _beat("billionaire_bunker", "wide_establish", "recoil", "gw", ["wide_eyed_shock", "panicked_scream"], "reveal", "bass_drop",
                  "Below glowed thousands of voices trapped inside pulsing beams!", props=["beam_stream"], pause=0.16, act=3),
            _beat("billionaire_bunker", "prop_insert", "idle_look", "gw", ["panicked_scream", "wide_eyed_shock"], "reveal", "factory_hum",
                  "Heavy cables drained stolen words straight under our hill!", props=["wall_socket_cord"], pause=0.14, act=3),
            _beat("billionaire_bunker", "low_angle_hero", "point_up", "shopkeeper", ["smirk", "angry_furrowed"], "reveal", "intercom",
                  "He turned brass levers feeding an ancient sleeping titan!", props=["lever", "golden_mic"], pause=0.14, act=3),
            _beat("billionaire_bunker", "closeup_face", "recoil", "gw", ["scared_side_glance", "panicked_scream"], "panic", "alarm",
                  "If midnight passed silent, Lily's voice would vanish forever!", props=["alarm_clock"], pause=0.16, act=3),
            # Act 4
            _beat("kitchen", "over_shoulder", "talk_fast", "maya", ["wide_eyed_shock", "angry_furrowed"], "tense", "pop",
                  "Next day I showed Maya cellar maps on my phone.", props=["phone"], pause=0.14, act=4),
            _beat("kitchen", "closeup_face", "nod", "maya", ["angry_furrowed", "smirk"], "chase", "click",
                  "Maya packed padded boxes to rescue Lily's stolen jar.", props=["treasure_gold"], pause=0.14, act=4),
            _beat("town_square", "push_in", "walk_in", "gw", ["scared_side_glance", "angry_furrowed"], "chase", "footsteps",
                  "At dusk we slipped silently inside his delivery wagon.", props=["vehicle"], pause=0.14, act=4),
            _beat("billionaire_bunker", "chase_follow", "lean_in", "maya", ["scared_side_glance", "talking_open"], "chase", "whoosh",
                  "Maya tossed shiny gold coins, pulling him off watch.", props=["treasure_gold"], pause=0.14, act=4),
            _beat("billionaire_bunker", "over_shoulder", "grab_prop", "gw", ["angry_furrowed", "talking_open"], "chase", "hatch_creak",
                  "I reached the glass lever and grabbed Lily's voice!", props=["treasure_gold", "lever"], pause=0.16, act=4),
            # Act 5
            _beat("billionaire_bunker", "whip_pan", "recoil", "shopkeeper", ["angry_furrowed", "panicked_scream"], "panic", "intercom",
                  "Bells chimed! 'Stop those kids!' screamed his microphone!", props=["golden_mic", "bell"], pause=0.16, act=5),
            _beat("billionaire_bunker", "crash_zoom", "pull_lever", "shopkeeper", ["angry_furrowed", "smirk"], "panic", "alarm",
                  "Doors bolted shut while waking titan steps shook stone walls!", props=["door", "lever"], pause=0.14, act=5),
            _beat("billionaire_bunker", "over_shoulder", "panic_hands", "maya", ["panicked_scream", "wide_eyed_shock"], "panic", "factory_hum",
                  "Clamps caught Maya while the villain raised his switch!", props=["red_button"], pause=0.14, act=5),
            _beat("billionaire_bunker", "low_angle_hero", "point_up", "gw", ["angry_furrowed", "wide_eyed_shock"], "reveal", "glass_break",
                  "I hurled iron levers smashing his glass siphon!", props=["lever"], pause=0.16, act=5),
            _beat("billionaire_bunker", "prop_insert", "pull_plug", "gw", ["angry_furrowed", "smirk"], "triumph", "unplug",
                  "Then I unplugged his pump, freeing every voice!", props=["wall_socket_cord"], pause=0.20, act=5),
            # Act 6
            _beat("town_square", "wide_establish", "cheer", "lily", ["happy_grin", "smirk"], "triumph", "warm_chime",
                  "Lily laughed loudly while everyone cheered under stars!", props=["alarm_clock"], pause=0.16, act=6),
            _beat("kitchen", "push_in", "nod", "maya", ["happy_grin", "neutral"], "happy", "pop",
                  "Families speak freely beside warm supper plates nightly.", props=["food_plate"], pause=0.14, act=6),
            _beat("billionaire_bunker", "closeup_face", "idle_look", "gw", ["scared_side_glance", "smirk"], "reveal", "pop_ding",
                  "Yet behind cellar rubble, one purple jar whispered softly.", props=["door"], pause=0.42, act=6),
        ],
    },
    {
        "premise_id": "memory_pawnshop",
        "universe": "pawn_memories_gold",
        "environment_type": "town_square",
        "gag_candidate": False,
        "title": "In This Town, You Can Pawn Bad Memories For Gold #Shorts",
        "hook": "In this town, you can pawn bad memories for shiny gold coins.",
        "theme": "memory_pawnshop_deeds",
        "twist": "The Shopkeeper rewrote stolen memories into property deeds until we unplugged his vault machine, yet his ledger printed my name.",
        "cast": [
            {"id": "sam", "preset": "best_friend_boy", "label": "Sam"},
            {"id": "mom", "preset": "mom", "label": "Sam's Mom"},
            {"id": "shopkeeper", "preset": "shopkeeper", "label": "Shopkeeper"},
        ],
        "shots": [
            # Act 1
            _beat("town_square", "dutch_hook", "point_up", "gw", ["neutral", "wide_eyed_shock"], "curious", "bass_drop",
                  "In this town, people pawn bad memories for gold.", props=["treasure_gold"], pause=0.16, act=1),
            _beat("town_square", "wide_establish", "nod", "shopkeeper", ["smirk", "neutral"], "curious", "coin_clink",
                  "One glowing shop counter erases painful moments within seconds.", props=["treasure_gold"], pause=0.14, act=1),
            _beat("town_square", "over_shoulder", "talk_fast", "sam", ["happy_grin", "neutral"], "happy", "pop",
                  "One strict door rule forbids buying pawned memories back.", props=["door"], pause=0.14, act=1),
            _beat("kitchen", "prop_insert", "idle_look", "sam", ["happy_grin", "smirk"], "happy", "coin_clink",
                  "Best friend Sam stacked shiny coins beside breakfast toast.", props=["treasure_gold", "food_plate"], pause=0.14, act=1),
            # Act 2
            _beat("school_hallway", "wide_establish", "walk_in", "sam", ["happy_grin", "neutral"], "curious", "footsteps",
                  "On Monday, Sam traded his failed test for gold.", props=["treasure_gold"], pause=0.14, act=2),
            _beat("town_square", "over_shoulder", "idle_look", "mom", ["sad_frown", "wide_eyed_shock"], "tense", "pop",
                  "By Wednesday, Sam walked past Mom without knowing her!", props=["door"], pause=0.14, act=2),
            _beat("town_square", "closeup_face", "recoil", "gw", ["wide_eyed_shock", "scared_side_glance"], "tense", "gasp",
                  "When I asked home addresses, Sam stared blankly at phones.", props=["phone"], pause=0.14, act=2),
            _beat("town_square", "whip_pan", "point_prop", "shopkeeper", ["smirk", "angry_furrowed"], "tense", "clock_tick",
                  "Meanwhile the Shopkeeper locked sold signs onto neighbor doors!", props=["door"], pause=0.16, act=2),
            # Act 3
            _beat("town_square", "chase_follow", "walk_in", "gw", ["scared_side_glance", "angry_furrowed"], "tense", "footsteps",
                  "After closing, I crouched beside trash bins outside shutters.", props=["door"], pause=0.14, act=3),
            _beat("town_square", "prop_insert", "lean_in", "gw", ["wide_eyed_shock", "scared_side_glance"], "tense", "hatch_creak",
                  "Through dusty glass, he unlocked a heavy back vault!", props=["door"], pause=0.14, act=3),
            _beat("billionaire_bunker", "wide_establish", "recoil", "gw", ["wide_eyed_shock", "panicked_scream"], "reveal", "bass_drop",
                  "Sneaking downstairs, I gasped at his humming vault console!", props=["spaceship_console"], pause=0.16, act=3),
            _beat("billionaire_bunker", "prop_insert", "idle_look", "shopkeeper", ["smirk", "angry_furrowed"], "reveal", "factory_hum",
                  "Stolen family beams spun tubes printing forged house deeds!", props=["beam_stream"], pause=0.14, act=3),
            _beat("billionaire_bunker", "closeup_face", "recoil", "gw", ["panicked_scream", "wide_eyed_shock"], "panic", "coin_clink",
                  "Every gold trade erased families so he owned Main Street!", props=["treasure_gold"], pause=0.14, act=3),
            _beat("billionaire_bunker", "over_shoulder", "panic_hands", "sam", ["sad_frown", "scared_side_glance"], "panic", "clock_tick",
                  "Worse yet—Sam's childhood binder sat waiting near shredders!", props=["alarm_clock"], pause=0.16, act=3),
            # Act 4
            _beat("kitchen", "over_shoulder", "talk_fast", "sam", ["wide_eyed_shock", "sad_frown"], "tense", "pop",
                  "Next dawn I played Sam old family phone clips.", props=["phone"], pause=0.14, act=4),
            _beat("kitchen", "closeup_face", "nod", "sam", ["angry_furrowed", "wide_eyed_shock"], "chase", "click",
                  "Tears fell—together we planned our midday vault heist.", props=["food_plate"], pause=0.14, act=4),
            _beat("town_square", "push_in", "walk_in", "gw", ["angry_furrowed", "scared_side_glance"], "chase", "footsteps",
                  "At noon Sam rang his front counter bell boldly.", props=["bell"], pause=0.14, act=4),
            _beat("town_square", "over_shoulder", "talk_fast", "sam", ["smirk", "scared_side_glance"], "chase", "coin_clink",
                  "While Sam stalled him counting bright coins up front...", props=["treasure_gold"], pause=0.14, act=4),
            _beat("billionaire_bunker", "chase_follow", "lean_in", "gw", ["angry_furrowed", "talking_open"], "chase", "hatch_creak",
                  "I slipped behind clocks straight into the cellar vault!", props=["door", "alarm_clock"], pause=0.16, act=4),
            # Act 5
            _beat("billionaire_bunker", "whip_pan", "recoil", "shopkeeper", ["angry_furrowed", "panicked_scream"], "panic", "intercom",
                  "BEEP! Motion alarms blared: 'Vault intruder spotted below stairs!'", props=["golden_mic", "alarm_clock"], pause=0.16, act=5),
            _beat("billionaire_bunker", "low_angle_hero", "pull_lever", "shopkeeper", ["angry_furrowed", "smirk"], "panic", "alarm_clock",
                  "He dropped steel doors and jammed his shredder lever!", props=["door", "lever"], pause=0.14, act=5),
            _beat("billionaire_bunker", "crash_zoom", "panic_hands", "gw", ["panicked_scream", "wide_eyed_shock"], "panic", "spark",
                  "Spinning gears lunged inches from erasing Sam's childhood forever!", props=["lever"], pause=0.14, act=5),
            _beat("billionaire_bunker", "over_shoulder", "recoil", "sam", ["angry_furrowed", "talking_open"], "reveal", "whoosh",
                  "Seeing Mom's photo, Sam remembered everything and tossed keys!", props=["treasure_gold"], pause=0.14, act=5),
            _beat("billionaire_bunker", "prop_insert", "pull_plug", "gw", ["angry_furrowed", "smirk"], "triumph", "unplug",
                  "I caught keys, unlocked grates, and unplugged the vault cord!", props=["wall_socket_cord"], pause=0.20, act=5),
            # Act 6
            _beat("town_square", "wide_establish", "cheer", "sam", ["happy_grin", "crying"], "triumph", "warm_chime",
                  "Bright memory beams flew home as Sam hugged Mom tightly!", props=["beam_stream"], pause=0.16, act=6),
            _beat("kitchen", "over_shoulder", "nod", "mom", ["happy_grin", "neutral"], "happy", "pop",
                  "Families tore forged deeds over warm supper plates tonight.", props=["food_plate"], pause=0.14, act=6),
            _beat("billionaire_bunker", "push_in", "idle_look", "gw", ["scared_side_glance", "smirk"], "reveal", "pop_ding",
                  "Yet back inside his dark vault, screens printed my name.", props=["phone"], pause=0.42, act=6),
        ],
    },
    {
        "premise_id": "umbrella_rain_upwards",
        "universe": "upward_rain_sky_city",
        "environment_type": "gravity_city",
        "gag_candidate": False,
        "title": "In This Town, Raindrops Fall Upward Into The Clouds #Shorts",
        "hook": "In this town, raindrops fall straight upward into storm clouds.",
        "theme": "upward_rain_sky_pirates",
        "twist": "Following my floating dog above the storm revealed sky pirates hoarding lost items until we popped their anchor switch.",
        "cast": [
            {"id": "max", "preset": "best_friend_boy", "label": "Max"},
            {"id": "mom", "preset": "mom", "label": "Mom"},
            {"id": "mayor", "preset": "mayor", "label": "Sky Captain"},
        ],
        "shots": [
            # Act 1
            _beat("town_square", "dutch_hook", "point_up", "gw", ["neutral", "wide_eyed_shock"], "curious", "bass_drop",
                  "In this town, every raindrop falls upward into clouds.", props=[], pause=0.16, act=1),
            _beat("town_square", "wide_establish", "idle_look", "gw", ["wide_eyed_shock", "neutral"], "curious", "thunder_wind",
                  "During storms, anything left untied floats straight off cobblestone streets.", props=["vehicle"], pause=0.14, act=1),
            _beat("house_exterior", "over_shoulder", "nod", "mom", ["happy_grin", "neutral"], "happy", "door_slam",
                  "Mom chained our bikes beside porches and bolted doors tight.", props=["door"], pause=0.14, act=1),
            _beat("kitchen", "closeup_face", "wave", "max", ["happy_grin", "smirk"], "happy", "pop",
                  "Best friend Max teased me holding toast beside our table.", props=["food_plate"], pause=0.14, act=1),
            # Act 2
            _beat("town_square", "wide_establish", "walk_in", "gw", ["neutral", "scared_side_glance"], "tense", "thunder_wind",
                  "One afternoon, storm clouds rolled faster than morning clocks.", props=["alarm_clock"], pause=0.14, act=2),
            _beat("house_exterior", "whip_pan", "recoil", "gw", ["wide_eyed_shock", "panicked_scream"], "panic", "gasp",
                  "Puddles drifted skyward, lifting puppy Milo off front grass!", props=["dog_pet"], pause=0.14, act=2),
            _beat("gravity_city", "crash_zoom", "jump_float", "gw", ["panicked_scream", "wide_eyed_shock"], "panic", "whoosh",
                  "Spinning in silver mist, Milo vanished above dark clouds!", props=["dog_pet"], pause=0.14, act=2),
            _beat("town_square", "over_shoulder", "panic_hands", "mom", ["crying", "sad_frown"], "tense", "thunder_wind",
                  "Mom wept beside cars that disappeared into clouds yearly.", props=["vehicle"], pause=0.16, act=2),
            # Act 3
            _beat("house_exterior", "chase_follow", "grab_prop", "gw", ["angry_furrowed", "talking_open"], "chase", "footsteps",
                  "Refusing defeat, I grabbed heavy cord and chased raindrops.", props=["wall_socket_cord"], pause=0.14, act=3),
            _beat("gravity_city", "push_in", "jump_float", "gw", ["wide_eyed_shock", "scared_side_glance"], "tense", "thunder_wind",
                  "Holding onto a rising cart, I sailed straight skyward!", props=["vehicle"], pause=0.14, act=3),
            _beat("gravity_city", "wide_establish", "recoil", "gw", ["wide_eyed_shock", "panicked_scream"], "reveal", "bass_drop",
                  "Above dense clouds floated an entire hidden wooden sky city!", props=["ladder"], pause=0.16, act=3),
            _beat("gravity_city", "low_angle_hero", "point_up", "mayor", ["smirk", "angry_furrowed"], "reveal", "factory_hum",
                  "Sky pirates aimed giant storm magnets collecting treasure below!", props=["treasure_gold", "lever"], pause=0.14, act=3),
            _beat("gravity_city", "prop_insert", "idle_look", "gw", ["angry_furrowed", "wide_eyed_shock"], "panic", "click",
                  "Inside shiny cages sat stolen gold, bikes, and shivering Milo!", props=["treasure_gold", "dog_pet"], pause=0.14, act=3),
            _beat("gravity_city", "over_shoulder", "recoil", "gw", ["scared_side_glance", "angry_furrowed"], "tense", "whoosh",
                  "Snapping phone photos fast, I slid down safely home.", props=["phone"], pause=0.16, act=3),
            # Act 4
            _beat("kitchen", "over_shoulder", "talk_fast", "max", ["wide_eyed_shock", "angry_furrowed"], "tense", "pop",
                  "Next morning I opened our door and showed Max photos.", props=["phone", "door"], pause=0.14, act=4),
            _beat("kitchen", "closeup_face", "nod", "max", ["angry_furrowed", "smirk"], "chase", "click",
                  "Max strapped heavy packs on beside our kitchen table.", props=["alarm_clock"], pause=0.14, act=4),
            _beat("gravity_city", "push_in", "jump_float", "max", ["scared_side_glance", "angry_furrowed"], "chase", "thunder_wind",
                  "Wait—at drizzle time we rode a supply cart up!", props=["vehicle"], pause=0.14, act=4),
            _beat("gravity_city", "chase_follow", "walk_in", "gw", ["angry_furrowed", "talking_open"], "chase", "footsteps",
                  "Hiding behind wooden crates, we crept toward cage doors.", props=["door"], pause=0.14, act=4),
            _beat("gravity_city", "prop_insert", "grab_prop", "max", ["smirk", "angry_furrowed"], "chase", "whoosh",
                  "Max tossed a ringing clock past guards as bait!", props=["alarm_clock", "door"], pause=0.16, act=4),
            # Act 5
            _beat("gravity_city", "whip_pan", "recoil", "mayor", ["angry_furrowed", "panicked_scream"], "panic", "intercom",
                  "Too late—speakers yelled: 'Kids detected near pet cages!'", props=["golden_mic"], pause=0.16, act=5),
            _beat("gravity_city", "crash_zoom", "talk_fast", "mayor", ["angry_furrowed", "smirk"], "panic", "alarm_clock",
                  "'Drop their weights!' shouted the Captain smashing his button!", props=["red_button"], pause=0.14, act=5),
            _beat("gravity_city", "over_shoulder", "panic_hands", "max", ["panicked_scream", "wide_eyed_shock"], "panic", "thunder_wind",
                  "Max dangled over sky clutching one thin frayed cord!", props=["wall_socket_cord"], pause=0.14, act=5),
            _beat("gravity_city", "low_angle_hero", "cheer", "gw", ["wide_eyed_shock", "happy_grin"], "reveal", "spark",
                  "Suddenly Milo broke free, tackled guards, and saved Max!", props=["dog_pet"], pause=0.16, act=5),
            _beat("gravity_city", "prop_insert", "pull_plug", "gw", ["angry_furrowed", "smirk"], "triumph", "unplug",
                  "Then I gripped and unplugged the cloud magnet cord!", props=["wall_socket_cord"], pause=0.20, act=5),
            # Act 6
            _beat("town_square", "wide_establish", "cheer", "mom", ["happy_grin", "crying"], "triumph", "warm_chime",
                  "Lost pets and bikes floated safely onto Main Street!", props=["vehicle"], pause=0.16, act=6),
            _beat("kitchen", "push_in", "nod", "max", ["happy_grin", "neutral"], "happy", "pop",
                  "Milo napped happily beside warm supper toast plates.", props=["food_plate"], pause=0.14, act=6),
            _beat("town_square", "closeup_face", "idle_look", "gw", ["scared_side_glance", "smirk"], "reveal", "pop_ding",
                  "Yet high above clouds, one captain still watched clocks.", props=["alarm_clock"], pause=0.42, act=6),
        ],
    },
    {
        "premise_id": "arcade_neon_level10",
        "universe": "arcade_level_ten_basement",
        "environment_type": "haunted_park",
        "gag_candidate": True,
        "title": "In This Town, Nobody Beats Level 10 At The Arcade #Shorts",
        "hook": "In this town, nobody dares beat Level 10 on the arcade.",
        "theme": "arcade_basement_rave_glitch",
        "twist": "Beating Level 10 opens an underground glitch basement trapping lost players until a sneaky trapdoor drop triggers the Backrooms.",
        "cast": [
            {"id": "max", "preset": "best_friend_boy", "label": "Max"},
            {"id": "maya", "preset": "best_friend_girl", "label": "Maya"},
            {"id": "shopkeeper", "preset": "shopkeeper", "label": "Attendant"},
            {"id": "mayor", "preset": "mayor", "label": "Boss On Mic"},
        ],
        "shots": [
            # Act 1
            _beat("haunted_park", "dutch_hook", "point_up", "gw", ["neutral", "wide_eyed_shock"], "curious", "bass_drop",
                  "In this town, nobody beats Level 10 arcade.", props=["red_button"], pause=0.16, act=1),
            _beat("haunted_park", "wide_establish", "idle_look", "gw", ["wide_eyed_shock", "scared_side_glance"], "curious", "click",
                  "Rumors warned every Stage 9 champion vanished by midnight.", props=["alarm_clock"], pause=0.14, act=1),
            _beat("kitchen", "over_shoulder", "nod", "max", ["happy_grin", "smirk"], "happy", "coin_clink",
                  "Best friend Max trained daily beside Maya over toast.", props=["treasure_gold", "food_plate"], pause=0.14, act=1),
            _beat("haunted_park", "closeup_face", "talk_fast", "shopkeeper", ["angry_furrowed", "smirk"], "tense", "door_slam",
                  "Every closing bell, the Attendant bolted one scarred back door.", props=["door"], pause=0.14, act=1),
            # Act 2
            _beat("haunted_park", "over_shoulder", "press_button", "max", ["happy_grin", "wide_eyed_shock"], "curious", "pop",
                  "Friday night, Max stacked gold coins beside arcade buttons.", props=["treasure_gold", "red_button"], pause=0.14, act=2),
            _beat("haunted_park", "whip_pan", "recoil", "maya", ["wide_eyed_shock", "panicked_scream"], "tense", "spark",
                  "At nine-ninety, rear wires sparked and shook heavy doors!", props=["wall_socket_cord", "door"], pause=0.14, act=2),
            _beat("haunted_park", "crash_zoom", "press_button", "gw", ["smirk", "wide_eyed_shock"], "tense", "click",
                  "Nobody watched—so Max beat Level 10 at midnight bells!", props=["red_button", "alarm_clock"], pause=0.14, act=2),
            _beat("haunted_park", "prop_insert", "idle_look", "gw", ["wide_eyed_shock", "panicked_scream"], "reveal", "hatch_creak",
                  "CLICK! Our machine slid aside, opening stairs deep underground!", props=["door"], pause=0.16, act=2),
            # Act 3
            _beat("haunted_park", "chase_follow", "walk_in", "gw", ["scared_side_glance", "angry_furrowed"], "tense", "footsteps",
                  "Heart thumping, we followed neon trails past locked gates.", props=["door"], pause=0.14, act=3),
            _beat("billionaire_bunker", "wide_establish", "recoil", "gw", ["wide_eyed_shock", "panicked_scream"], "reveal", "bass_drop",
                  "Below glowed a basement console trapping missing neighborhood kids!", props=["spaceship_console"], pause=0.16, act=3),
            _beat("billionaire_bunker", "prop_insert", "idle_look", "maya", ["panicked_scream", "wide_eyed_shock"], "reveal", "factory_hum",
                  "Every trapped player stood wired under humming mind-control switches!", props=["red_button"], pause=0.14, act=3),
            _beat("billionaire_bunker", "low_angle_hero", "point_up", "mayor", ["smirk", "angry_furrowed"], "reveal", "intercom",
                  "Above on balconies, the Mayor scooped endless tournament gold!", props=["treasure_gold", "golden_mic"], pause=0.14, act=3),
            _beat("billionaire_bunker", "closeup_face", "recoil", "max", ["scared_side_glance", "angry_furrowed"], "panic", "gasp",
                  "Recording quick phone video, Max pulled us safely upstairs.", props=["phone"], pause=0.16, act=3),
            # Act 4
            _beat("kitchen", "over_shoulder", "talk_fast", "maya", ["wide_eyed_shock", "angry_furrowed"], "tense", "pop",
                  "Next afternoon we studied phone maps planning our rescue.", props=["phone"], pause=0.14, act=4),
            _beat("kitchen", "closeup_face", "nod", "max", ["angry_furrowed", "smirk"], "chase", "click",
                  "Max spotted prize trucks rolling beside the rear door.", props=["vehicle", "door"], pause=0.14, act=4),
            _beat("haunted_park", "push_in", "lean_in", "gw", ["scared_side_glance", "angry_furrowed"], "chase", "footsteps",
                  "Hiding inside prize barrels, we rode underground past doors!", props=["door"], pause=0.14, act=4),
            _beat("billionaire_bunker", "chase_follow", "walk_in", "gw", ["angry_furrowed", "talking_open"], "chase", "whoosh",
                  "Maya crept past bright consoles toward the power cord.", props=["spaceship_console", "wall_socket_cord"], pause=0.14, act=4),
            _beat("billionaire_bunker", "over_shoulder", "grab_prop", "max", ["angry_furrowed", "smirk"], "chase", "click",
                  "Max jammed brass coins inside their alarm button lock.", props=["treasure_gold", "red_button"], pause=0.16, act=4),
            # Act 5
            _beat("billionaire_bunker", "whip_pan", "recoil", "mayor", ["angry_furrowed", "panicked_scream"], "panic", "intercom",
                  "Suddenly intercom alarms yelled: 'Basement intruders! Grab them!'", props=["golden_mic"], pause=0.16, act=5),
            _beat("billionaire_bunker", "crash_zoom", "talk_fast", "shopkeeper", ["angry_furrowed", "smirk"], "panic", "alarm_clock",
                  "Guard lights flashed as Attendants yanked exit levers shut!", props=["lever", "door"], pause=0.14, act=5),
            _beat("billionaire_bunker", "over_shoulder", "panic_hands", "maya", ["panicked_scream", "wide_eyed_shock"], "panic", "factory_hum",
                  "Controlled kids trapped Maya—until Max smashed the reset button!", props=["red_button"], pause=0.14, act=5),
            _beat("billionaire_bunker", "low_angle_hero", "cheer", "gw", ["wide_eyed_shock", "happy_grin"], "reveal", "spark",
                  "Consoles flickered, and freed kids tackled guards for us!", props=["spaceship_console"], pause=0.16, act=5),
            _beat("billionaire_bunker", "prop_insert", "pull_plug", "gw", ["angry_furrowed", "smirk"], "triumph", "unplug",
                  "I grabbed and unplugged their glitch cord from the wall!", props=["wall_socket_cord"], pause=0.20, act=5),
            # Act 6
            _beat("haunted_park", "wide_establish", "cheer", "max", ["happy_grin", "smirk"], "triumph", "warm_chime",
                  "Every kid cheered climbing up sunlit steps to freedom.", props=["door"], pause=0.16, act=6),
            _beat("haunted_park", "over_shoulder", "nod", "maya", ["happy_grin", "neutral"], "happy", "pop",
                  "We celebrated high-score gold while Maya laughed beside us.", props=["treasure_gold"], pause=0.14, act=6),
            _beat("haunted_park", "push_in", "shrug", "gw", ["smirk", "scared_side_glance"], "reveal", "pop_ding",
                  "Yet nobody found who controlled Level 10 via intercom mic.", props=["golden_mic"], pause=0.42, act=6),
        ],
    },
    {
        "premise_id": "twin_reflection_mirror",
        "universe": "velvet_mirror_dimension",
        "environment_type": "kitchen",
        "gag_candidate": True,
        "title": "In This Town, One Mirror Stays Covered Every Night #Shorts",
        "hook": "In this town, every house hides one mirror under black velvet.",
        "theme": "mirror_dimension_twin",
        "twist": "My reflection pulled me through glass into a mirror town until my twin helped unplug the tower switch—dropping into a yellow glitch hall.",
        "cast": [
            {"id": "mom", "preset": "mom", "label": "Mom"},
            {"id": "max", "preset": "best_friend_boy", "label": "Max"},
            {"id": "mayor", "preset": "mayor", "label": "Mirror Warden"},
        ],
        "shots": [
            # Act 1
            _beat("kitchen", "dutch_hook", "point_up", "gw", ["neutral", "wide_eyed_shock"], "curious", "bass_drop",
                  "In this town, every home covers one mirror.", props=["door"], pause=0.16, act=1),
            _beat("kitchen", "wide_establish", "nod", "mom", ["sad_frown", "scared_side_glance"], "tense", "clock_tick",
                  "Mom warned lifting velvet past midnight meant vanishing forever.", props=["alarm_clock", "door"], pause=0.14, act=1),
            _beat("kitchen", "over_shoulder", "talk_fast", "max", ["happy_grin", "smirk"], "happy", "pop",
                  "Best friend Max joked nobody knew why over toast.", props=["food_plate"], pause=0.14, act=1),
            _beat("kitchen", "prop_insert", "idle_look", "gw", ["neutral", "smirk"], "curious", "click",
                  "Every night locks clicked tight before sleeping bells rang.", props=["food_plate", "door"], pause=0.14, act=1),
            # Act 2
            _beat("kitchen", "closeup_face", "recoil", "gw", ["wide_eyed_shock", "scared_side_glance"], "tense", "clock_tick",
                  "At three AM, soft knocking tapped behind that velvet!", props=["door", "alarm_clock"], pause=0.14, act=2),
            _beat("kitchen", "whip_pan", "grab_prop", "gw", ["wide_eyed_shock", "panicked_scream"], "panic", "gasp",
                  "Peeking underneath, I froze seeing my crying mirror twin!", props=["door"], pause=0.14, act=2),
            _beat("kitchen", "over_shoulder", "talk_fast", "gw", ["panicked_scream", "sad_frown"], "panic", "glass_break",
                  "'Swap places!' my double whispered, reaching through cold glass!", props=["door"], pause=0.14, act=2),
            _beat("kitchen", "crash_zoom", "recoil", "gw", ["panicked_scream", "wide_eyed_shock"], "panic", "whoosh",
                  "Mom's door creaked—I stumbled, and hands pulled me through!", props=["door"], pause=0.16, act=2),
            # Act 3
            _beat("haunted_park", "wide_establish", "recoil", "gw", ["wide_eyed_shock", "scared_side_glance"], "reveal", "bass_drop",
                  "I tumbled onto purple grass inside a mirror town!", props=["door"], pause=0.16, act=3),
            _beat("haunted_park", "chase_follow", "walk_in", "gw", ["scared_side_glance", "angry_furrowed"], "tense", "footsteps",
                  "Backwards signs loomed above terrified kids behind dark doors.", props=["door"], pause=0.14, act=3),
            _beat("haunted_park", "prop_insert", "lean_in", "max", ["wide_eyed_shock", "scared_side_glance"], "tense", "pop",
                  "Hiding outside, I spotted Max's trapped twin checking phones!", props=["phone"], pause=0.14, act=3),
            _beat("billionaire_bunker", "over_shoulder", "idle_look", "gw", ["angry_furrowed", "wide_eyed_shock"], "reveal", "factory_hum",
                  "Humming cables led beneath stairs into a hidden bunker!", props=["wall_socket_cord", "door"], pause=0.14, act=3),
            _beat("billionaire_bunker", "low_angle_hero", "point_up", "mayor", ["smirk", "angry_furrowed"], "reveal", "intercom",
                  "The Mirror Warden swapped families with obedient robot doubles!", props=["golden_mic", "lever"], pause=0.16, act=3),
            # Act 4
            _beat("haunted_park", "over_shoulder", "talk_fast", "max", ["angry_furrowed", "wide_eyed_shock"], "tense", "pop",
                  "Back outside, Max's twin and I planned via phone.", props=["phone"], pause=0.14, act=4),
            _beat("haunted_park", "closeup_face", "nod", "max", ["angry_furrowed", "smirk"], "chase", "click",
                  "Breaking his switch would send every swapped kid home!", props=["red_button"], pause=0.14, act=4),
            _beat("billionaire_bunker", "push_in", "walk_in", "gw", ["scared_side_glance", "angry_furrowed"], "chase", "footsteps",
                  "Pushing a glass cart, we rolled cleanly past guards.", props=["vehicle", "door"], pause=0.14, act=4),
            _beat("billionaire_bunker", "chase_follow", "lean_in", "max", ["angry_furrowed", "talking_open"], "chase", "hatch_creak",
                  "We crept quietly behind the Warden's main console.", props=["spaceship_console"], pause=0.14, act=4),
            _beat("billionaire_bunker", "over_shoulder", "grab_prop", "gw", ["angry_furrowed", "smirk"], "chase", "whoosh",
                  "Inches from the cord, Max raised shards toward locks!", props=["wall_socket_cord"], pause=0.16, act=4),
            # Act 5
            _beat("billionaire_bunker", "whip_pan", "recoil", "mayor", ["angry_furrowed", "panicked_scream"], "panic", "intercom",
                  "CRASH! Speakers screamed: 'Real kid inside—seal mirror doors!'", props=["golden_mic", "door"], pause=0.16, act=5),
            _beat("billionaire_bunker", "crash_zoom", "pull_lever", "mayor", ["angry_furrowed", "smirk"], "panic", "alarm_clock",
                  "The Warden slammed Max aside and gripped his lever!", props=["red_button", "lever"], pause=0.14, act=5),
            _beat("billionaire_bunker", "over_shoulder", "panic_hands", "max", ["panicked_scream", "wide_eyed_shock"], "panic", "glass_break",
                  "Blinding mirror beams fired straight at our return door!", props=["beam_stream", "door"], pause=0.14, act=5),
            _beat("billionaire_bunker", "low_angle_hero", "recoil", "max", ["angry_furrowed", "happy_grin"], "reveal", "whoosh",
                  "Suddenly my loyal mirror twin tackled his knees down!", props=["lever"], pause=0.16, act=5),
            _beat("billionaire_bunker", "prop_insert", "pull_plug", "gw", ["angry_furrowed", "smirk"], "triumph", "unplug",
                  "Before lasers hit, I unplugged his cord from the wall!", props=["wall_socket_cord", "laser_blaster"], pause=0.20, act=5),
            # Act 6
            _beat("kitchen", "wide_establish", "cheer", "mom", ["happy_grin", "crying"], "triumph", "warm_chime",
                  "POOF! I flew home through glass as Mom cheered!", props=["door"], pause=0.16, act=6),
            _beat("kitchen", "over_shoulder", "nod", "max", ["happy_grin", "neutral"], "happy", "pop",
                  "Max ran laughing beside toast while mirrors stayed covered.", props=["food_plate"], pause=0.14, act=6),
            _beat("kitchen", "push_in", "shrug", "gw", ["smirk", "scared_side_glance"], "reveal", "pop_ding",
                  "Still, before bedtime, my mirror blinked before I did.", props=["alarm_clock", "door"], pause=0.42, act=6),
        ],
    },
    {
        "premise_id": "clocktower_extra_hour",
        "universe": "thirteenth_hour_town",
        "environment_type": "town_square",
        "gag_candidate": False,
        "title": "In This Town, The Clock Strikes Thirteen Every Friday #Shorts",
        "hook": "In this town, the clocktower strikes thirteen every Friday night.",
        "theme": "caretaker_memory_erase_lab",
        "twist": "Hooded caretakers erased clues during the hidden thirteenth hour until we pulled the tower gear cord, leaving one watchmaker free.",
        "cast": [
            {"id": "maya", "preset": "best_friend_girl", "label": "Maya"},
            {"id": "dad", "preset": "dad", "label": "Dad"},
            {"id": "mayor", "preset": "mayor", "label": "Watchmaker"},
        ],
        "shots": [
            # Act 1
            _beat("town_square", "dutch_hook", "point_up", "gw", ["neutral", "wide_eyed_shock"], "curious", "bass_drop",
                  "In this town, the clock strikes thirteen Friday nights.", props=["alarm_clock"], pause=0.16, act=1),
            _beat("town_square", "wide_establish", "idle_look", "gw", ["neutral", "smirk"], "curious", "bell",
                  "That hidden extra hour vanished completely from memory daily.", props=["alarm_clock"], pause=0.14, act=1),
            _beat("kitchen", "over_shoulder", "nod", "dad", ["happy_grin", "neutral"], "happy", "pop",
                  "Dad laughed over toast saying our town slept soundly.", props=["food_plate"], pause=0.14, act=1),
            _beat("kitchen", "closeup_face", "talk_fast", "maya", ["smirk", "neutral"], "happy", "clock_tick",
                  "Best friend Maya swore lost hours felt eerily cold.", props=["alarm_clock"], pause=0.14, act=1),
            # Act 2
            _beat("town_square", "wide_establish", "walk_in", "gw", ["neutral", "scared_side_glance"], "curious", "footsteps",
                  "Friday dawn, fresh paint covered old Main Street cracks.", props=["vehicle"], pause=0.14, act=2),
            _beat("school_hallway", "over_shoulder", "idle_look", "maya", ["wide_eyed_shock", "scared_side_glance"], "tense", "pop",
                  "Even Maya's scratched locker door vanished smooth overnight!", props=["door"], pause=0.14, act=2),
            _beat("kitchen", "prop_insert", "press_button", "gw", ["smirk", "angry_furrowed"], "tense", "click",
                  "So I set my loud clock button under pillows.", props=["alarm_clock", "red_button"], pause=0.14, act=2),
            _beat("kitchen", "whip_pan", "recoil", "gw", ["wide_eyed_shock", "panicked_scream"], "panic", "bell",
                  "BONG! Thirteen clock bells jolted me wide awake!", props=["alarm_clock"], pause=0.16, act=2),
            # Act 3
            _beat("town_square", "chase_follow", "lean_in", "gw", ["scared_side_glance", "angry_furrowed"], "tense", "footsteps",
                  "Sneaking outside doors, I saw hooded guards repainting roads!", props=["door"], pause=0.14, act=3),
            _beat("town_square", "prop_insert", "idle_look", "mayor", ["smirk", "angry_furrowed"], "tense", "whoosh",
                  "They hid fallen notes down a dark park shaft!", props=["door"], pause=0.14, act=3),
            _beat("haunted_park", "over_shoulder", "grab_prop", "gw", ["scared_side_glance", "wide_eyed_shock"], "tense", "hatch_creak",
                  "Once guards turned, I opened their iron hatch door.", props=["door"], pause=0.14, act=3),
            _beat("billionaire_bunker", "wide_establish", "recoil", "gw", ["wide_eyed_shock", "panicked_scream"], "reveal", "bass_drop",
                  "Below roared a secret gear labyrinth beneath Main Street!", props=["spaceship_console"], pause=0.16, act=3),
            _beat("billionaire_bunker", "low_angle_hero", "point_up", "mayor", ["smirk", "angry_furrowed"], "reveal", "factory_hum",
                  "The Watchmaker used hour thirteen hiding crimes while we slept!", props=["alarm_clock", "lever"], pause=0.14, act=3),
            _beat("billionaire_bunker", "closeup_face", "recoil", "gw", ["panicked_scream", "scared_side_glance"], "panic", "clock_tick",
                  "With seconds left, I snapped phone photos and climbed.", props=["phone"], pause=0.16, act=3),
            # Act 4
            _beat("kitchen", "over_shoulder", "talk_fast", "maya", ["wide_eyed_shock", "angry_furrowed"], "tense", "pop",
                  "Next morning Maya stared at phone proof over toast.", props=["phone", "food_plate"], pause=0.14, act=4),
            _beat("kitchen", "closeup_face", "nod", "maya", ["angry_furrowed", "smirk"], "chase", "click",
                  "We set two pocket clocks planning our Friday raid.", props=["alarm_clock"], pause=0.14, act=4),
            _beat("town_square", "push_in", "walk_in", "gw", ["scared_side_glance", "angry_furrowed"], "chase", "footsteps",
                  "When thirteen chimed, we hid inside a supply cart.", props=["vehicle"], pause=0.14, act=4),
            _beat("billionaire_bunker", "chase_follow", "lean_in", "maya", ["angry_furrowed", "talking_open"], "chase", "hatch_creak",
                  "Slipping past stone doors, we reached spinning clock gears.", props=["door", "alarm_clock"], pause=0.14, act=4),
            _beat("billionaire_bunker", "over_shoulder", "grab_prop", "gw", ["angry_furrowed", "talking_open"], "chase", "factory_hum",
                  "Maya braced her clock switch beside their breaker wall!", props=["red_button", "alarm_clock"], pause=0.16, act=4),
            # Act 5
            _beat("billionaire_bunker", "whip_pan", "recoil", "mayor", ["angry_furrowed", "panicked_scream"], "panic", "intercom",
                  "ALARMS! An intercom roared: 'Awake kids inside—stop them!'", props=["golden_mic"], pause=0.16, act=5),
            _beat("billionaire_bunker", "crash_zoom", "talk_fast", "mayor", ["angry_furrowed", "smirk"], "panic", "alarm_clock",
                  "Guards locked steel doors while the Watchmaker hit erase!", props=["door", "red_button"], pause=0.14, act=5),
            _beat("billionaire_bunker", "over_shoulder", "panic_hands", "maya", ["panicked_scream", "wide_eyed_shock"], "panic", "spark",
                  "Memory-wipe beams swept fast toward trapped Maya ahead!", props=["beam_stream"], pause=0.14, act=5),
            _beat("billionaire_bunker", "low_angle_hero", "recoil", "maya", ["angry_furrowed", "happy_grin"], "reveal", "bell",
                  "Maya slammed her ringing clock onto speakers, waking guards!", props=["alarm_clock", "golden_mic"], pause=0.16, act=5),
            _beat("billionaire_bunker", "prop_insert", "pull_plug", "gw", ["angry_furrowed", "smirk"], "triumph", "unplug",
                  "Freed caretakers stepped back as I unplugged hour thirteen!", props=["wall_socket_cord"], pause=0.20, act=5),
            # Act 6
            _beat("town_square", "wide_establish", "cheer", "dad", ["happy_grin", "smirk"], "triumph", "warm_chime",
                  "Twelve bells rang cleanly while Dad hugged us outside.", props=["alarm_clock"], pause=0.16, act=6),
            _beat("kitchen", "over_shoulder", "nod", "maya", ["happy_grin", "neutral"], "happy", "pop",
                  "Friday memories stayed clear beside warm family supper plates.", props=["food_plate"], pause=0.14, act=6),
            _beat("town_square", "push_in", "shrug", "gw", ["smirk", "scared_side_glance"], "reveal", "pop_ding",
                  "Blueprints came home safe, yet that Watchmaker escaped outdoors.", props=["door"], pause=0.42, act=6),
        ],
    },
    {
        "premise_id": "whispering_trees_orchard",
        "universe": "truth_silver_trees_town",
        "environment_type": "town_square",
        "gag_candidate": False,
        "title": "In This Town, Silver Trees Grow Only When You Tell Truth #Shorts",
        "hook": "In this town, every child plants a silver truth tree at birth.",
        "theme": "stolen_orchard_pipes",
        "twist": "Bully Vance pumped stolen sap from honest kids' trees until Max and I unplugged his greenhouse siphon, yet Vance fled with one silver seed.",
        "cast": [
            {"id": "max", "preset": "best_friend_boy", "label": "Max"},
            {"id": "mom", "preset": "mom", "label": "Mom"},
            {"id": "mayor", "preset": "mayor", "label": "Vance"},
        ],
        "shots": [
            # Act 1
            _beat("town_square", "dutch_hook", "point_up", "gw", ["neutral", "wide_eyed_shock"], "curious", "bass_drop",
                  "In this town, kids plant silver trees at birth.", props=["door"], pause=0.16, act=1),
            _beat("town_square", "wide_establish", "idle_look", "gw", ["happy_grin", "neutral"], "happy", "warm_chime",
                  "Telling the honest truth makes your silver leaves grow!", props=["alarm_clock"], pause=0.14, act=1),
            _beat("kitchen", "over_shoulder", "nod", "mom", ["happy_grin", "neutral"], "happy", "pop",
                  "Mom praised my honest tree over breakfast toast.", props=["food_plate"], pause=0.14, act=1),
            _beat("town_square", "over_shoulder", "wave", "max", ["happy_grin", "smirk"], "happy", "pop",
                  "Best friend Max checked our tall branches every afternoon.", props=["alarm_clock"], pause=0.14, act=1),
            # Act 2
            _beat("town_square", "wide_establish", "walk_in", "gw", ["neutral", "scared_side_glance"], "curious", "footsteps",
                  "Meanwhile bully Vance lied constantly about homework and bikes.", props=["vehicle"], pause=0.14, act=2),
            _beat("town_square", "whip_pan", "recoil", "max", ["wide_eyed_shock", "angry_furrowed"], "tense", "whoosh",
                  "Yet overnight, Vance's silver tree towered taller than roofs!", props=["giant_ruler"], pause=0.14, act=2),
            _beat("kitchen", "closeup_face", "sad_frown", "gw", ["sad_frown", "scared_side_glance"], "tense", "clock_tick",
                  "Strangely my honest branches drooped beside pale kitchen windows!", props=["door"], pause=0.14, act=2),
            _beat("town_square", "prop_insert", "idle_look", "gw", ["angry_furrowed", "wide_eyed_shock"], "tense", "gasp",
                  "Wait—glowing sap leaked sideways straight under Vance's fence!", props=["door"], pause=0.16, act=2),
            # Act 3
            _beat("haunted_park", "chase_follow", "walk_in", "gw", ["scared_side_glance", "angry_furrowed"], "tense", "footsteps",
                  "At midnight I pressed one ear against damp grass.", props=["door"], pause=0.14, act=3),
            _beat("haunted_park", "prop_insert", "lean_in", "gw", ["wide_eyed_shock", "angry_furrowed"], "tense", "factory_hum",
                  "Heavy pump cables hummed violently underneath Vance's silver roots!", props=["wall_socket_cord"], pause=0.14, act=3),
            _beat("haunted_park", "over_shoulder", "grab_prop", "gw", ["angry_furrowed", "wide_eyed_shock"], "tense", "hatch_creak",
                  "Digging beneath hedges uncovered iron hatches linking every yard!", props=["door"], pause=0.14, act=3),
            _beat("billionaire_bunker", "wide_establish", "recoil", "gw", ["wide_eyed_shock", "panicked_scream"], "reveal", "bass_drop",
                  "Through cellar doors, I froze seeing glowing vats inside!", props=["door"], pause=0.16, act=3),
            _beat("billionaire_bunker", "low_angle_hero", "point_up", "mayor", ["smirk", "angry_furrowed"], "reveal", "intercom",
                  "Vance used siphon levers pumping stolen sap upward nonstop!", props=["beam_stream", "lever"], pause=0.14, act=3),
            _beat("billionaire_bunker", "closeup_face", "recoil", "gw", ["angry_furrowed", "scared_side_glance"], "panic", "click",
                  "Snapping clear phone evidence, I slipped silently back home.", props=["phone"], pause=0.16, act=3),
            # Act 4
            _beat("kitchen", "over_shoulder", "talk_fast", "max", ["wide_eyed_shock", "angry_furrowed"], "tense", "pop",
                  "At dawn I showed Max photos beside toast plates.", props=["phone", "food_plate"], pause=0.14, act=4),
            _beat("kitchen", "closeup_face", "nod", "max", ["angry_furrowed", "smirk"], "chase", "click",
                  "Max packed steel pliers and planned our shed infiltration.", props=["alarm_clock"], pause=0.14, act=4),
            _beat("haunted_park", "push_in", "walk_in", "gw", ["scared_side_glance", "angry_furrowed"], "chase", "footsteps",
                  "While Vance boasted downtown, we unlocked his shed door.", props=["door"], pause=0.14, act=4),
            _beat("billionaire_bunker", "chase_follow", "lean_in", "max", ["angry_furrowed", "talking_open"], "chase", "hatch_creak",
                  "Climbing down ladders, Max reached the booming pressure lever!", props=["lever"], pause=0.14, act=4),
            _beat("billionaire_bunker", "over_shoulder", "grab_prop", "gw", ["angry_furrowed", "talking_open"], "chase", "factory_hum",
                  "Beside vats, I spotted Vance's thick master siphon cord.", props=["wall_socket_cord"], pause=0.16, act=4),
            # Act 5
            _beat("billionaire_bunker", "whip_pan", "recoil", "mayor", ["angry_furrowed", "panicked_scream"], "panic", "intercom",
                  "ALARM bells! Vance shouted through intercoms: 'Lock them inside!'", props=["golden_mic", "alarm_clock"], pause=0.16, act=5),
            _beat("billionaire_bunker", "crash_zoom", "talk_fast", "mayor", ["angry_furrowed", "smirk"], "panic", "laser",
                  "Red laser beams locked exits, trapping Max near glass!", props=["laser_blaster", "door"], pause=0.14, act=5),
            _beat("billionaire_bunker", "over_shoulder", "panic_hands", "max", ["panicked_scream", "wide_eyed_shock"], "panic", "factory_hum",
                  "Vance lunged toward his pressure button to drain everything!", props=["red_button"], pause=0.14, act=5),
            _beat("billionaire_bunker", "low_angle_hero", "recoil", "max", ["angry_furrowed", "happy_grin"], "reveal", "whoosh",
                  "Max hurled steel pliers cleanly across gears, jamming levers!", props=["lever"], pause=0.16, act=5),
            _beat("billionaire_bunker", "prop_insert", "pull_plug", "gw", ["angry_furrowed", "smirk"], "triumph", "unplug",
                  "Then I gripped and unplugged his cord from the wall!", props=["wall_socket_cord"], pause=0.20, act=5),
            # Act 6
            _beat("town_square", "wide_establish", "cheer", "mom", ["happy_grin", "crying"], "triumph", "warm_chime",
                  "Honest sap rushed back, blooming bright trees past clocks!", props=["alarm_clock"], pause=0.16, act=6),
            _beat("kitchen", "over_shoulder", "nod", "max", ["happy_grin", "neutral"], "happy", "pop",
                  "Mom hugged Max proudly beside supper plates and doors.", props=["food_plate", "door"], pause=0.14, act=6),
            _beat("town_square", "push_in", "shrug", "gw", ["smirk", "scared_side_glance"], "reveal", "pop_ding",
                  "Our trees thrived again, yet Vance stole one gold seed.", props=["treasure_gold"], pause=0.42, act=6),
        ],
    },
    {
        "premise_id": "house_number_limit",
        "universe": "suburban_house_quota_mystery",
        "environment_type": "town_square",
        "gag_candidate": False,
        "title": "In This Town, Your House Number Decides Who Stays #Shorts",
        "hook": "In this town, the number on your house is strictly how many people can live inside.",
        "theme": "house_number_limit_secret",
        "twist": "The greedy Mayor rigged the town ledger to shrink our plaque from 4 to 3—until we swapped his hidden brass dial onto Town Hall.",
        "cast": [
            {"id": "mom", "preset": "mom", "label": "Mom"},
            {"id": "dad", "preset": "dad", "label": "Dad"},
            {"id": "max", "preset": "best_friend_boy", "label": "Max"},
            {"id": "maya", "preset": "best_friend_girl", "label": "Maya"},
            {"id": "mayor", "preset": "mayor", "label": "Mayor Vance"},
        ],
        "shots": [
            # Act 1 (0-10s): Cozy sunlit town rule & family of four
            _beat("town_square", "dutch_hook", "point_up", "gw", ["neutral", "happy_grin"], "curious", "bass_drop",
                  "In this town, your house number decides who stays inside.", props=["house_plaque"], pause=0.16, act=1),
            _beat("town_square", "wide_establish", "wave", "mom", ["happy_grin", "neutral"], "happy", "whoosh",
                  "Mom, Dad, Max, and I stood on our bright front porch.", props=["house_plaque"], pause=0.14, act=1),
            _beat("living_room", "over_shoulder", "nod", "dad", ["happy_grin", "neutral"], "happy", "pop",
                  "Our sofa stayed cozy because our plaque read number four.", props=["house_plaque", "coffee_cup"], pause=0.14, act=1),
            _beat("town_square", "push_in", "point_up", "maya", ["smirk", "happy_grin"], "curious", "pop",
                  "Across the square, Maya showed off her giant mansion number.", props=["house_plaque"], pause=0.14, act=1),
            # Act 2 (10-24s): Daily peace shattered by a shocking rule change
            _beat("kitchen", "wide_establish", "talk_fast", "mom", ["happy_grin", "neutral"], "happy", "bell",
                  "Next morning Mom poured warm cups around our breakfast table.", props=["coffee_cup", "food_plate"], pause=0.14, act=2),
            _beat("town_square", "whip_pan", "recoil", "mayor", ["smirk", "angry_furrowed"], "tense", "door_slam",
                  "Then Mayor Vance climbed a tall wooden ladder beside our door!", props=["ladder", "door"], pause=0.14, act=2),
            _beat("town_square", "crash_zoom", "panic_hands", "gw", ["wide_eyed_shock", "panicked_scream"], "panic", "bass_drop",
                  "Suddenly, our golden porch plaque dropped down from four to three!", props=["house_plaque", "counter_display"], pause=0.16, act=2),
            _beat("town_square", "closeup_face", "recoil", "mom", ["sad_tear", "crying"], "sad", "clock_tick",
                  "My packed blue suitcase sat waiting outside on front grass!", props=["suitcase"], pause=0.14, act=2),
            _beat("living_room", "over_shoulder", "talk_fast", "dad", ["angry_furrowed", "determined"], "tense", "click",
                  "Dad whispered softly: 'Notice how Mayor Vance's counter keeps rising?'", props=["counter_display", "book"], pause=0.16, act=2),
            # Act 3 (24-44s): Midnight stakeout & underground reveal
            _beat("town_square", "chase_follow", "walk_in", "gw", ["determined", "scared_side_glance"], "tense", "footsteps",
                  "Under starry midnight skies, Max and I crept past streetlamps.", props=["house_plaque"], pause=0.14, act=3, time_of_day="night"),
            _beat("town_square", "over_shoulder", "grab_prop", "max", ["scared_side_glance", "wide_eyed_shock"], "tense", "whoosh",
                  "Max steadied the tall ladder beside Vance's glowing window.", props=["ladder", "door"], pause=0.14, act=3, time_of_day="night"),
            _beat("living_room", "prop_insert", "lean_in", "gw", ["wide_eyed_shock", "angry_furrowed"], "reveal", "bass_drop",
                  "Inside his cellar book, we gasped seeing stolen family numbers!", props=["book", "folder"], pause=0.16, act=3, time_of_day="night"),
            _beat("town_square", "closeup_face", "recoil", "gw", ["wide_eyed_shock", "sweating_nervous"], "panic", "factory_hum",
                  "Thick electric wires ran straight from Vance's master counter box!", props=["wall_socket_cord", "counter_display"], pause=0.14, act=3, time_of_day="night"),
            _beat("living_room", "over_shoulder", "grab_prop", "max", ["determined", "smirk"], "tense", "click",
                  "Max snapped clear phone proof of the rigged brass ledger.", props=["phone", "book"], pause=0.16, act=3, time_of_day="night"),
            # Act 4 (44-60s): Morning confrontation plan & infiltration
            _beat("kitchen", "wide_establish", "talk_fast", "maya", ["determined", "angry_furrowed"], "chase", "pop",
                  "At sunrise Maya and Mom helped us plan our porch swap.", props=["coffee_cup", "folder"], pause=0.14, act=4),
            _beat("town_square", "chase_follow", "walk_in", "gw", ["determined", "smirk"], "chase", "footsteps",
                  "Carrying my heavy suitcase as bait, we walked toward Town Hall.", props=["suitcase", "counter_display"], pause=0.14, act=4),
            _beat("town_square", "prop_insert", "pull_lever", "max", ["angry_furrowed", "determined"], "chase", "hatch_creak",
                  "Max pulled back his brass cellar door behind the fountain.", props=["door", "lever"], pause=0.14, act=4),
            _beat("billionaire_bunker", "over_shoulder", "grab_prop", "gw", ["determined", "scared_side_glance"], "chase", "factory_hum",
                  "Inside we spotted the glowing master counter feeding Vance's mansion!", props=["counter_display", "wall_socket_cord"], pause=0.16, act=4),
            # Act 5 (60-76s): Caught by Mayor Vance & Hero Reversal
            _beat("billionaire_bunker", "whip_pan", "recoil", "mayor", ["angry_furrowed", "panicked_scream"], "panic", "intercom",
                  "Mayor Vance slammed red alarms shouting: 'Drop my ledger book!'", props=["red_button", "book"], pause=0.16, act=5),
            _beat("billionaire_bunker", "crash_zoom", "panic_hands", "max", ["panicked_scream", "wide_eyed_shock"], "panic", "door_slam",
                  "Steel gates slammed shut while guards raced down stone stairs!", props=["door"], pause=0.14, act=5),
            _beat("billionaire_bunker", "low_angle_hero", "point_up", "maya", ["determined", "angry_furrowed"], "reveal", "whoosh",
                  "Maya tossed our ladder straight through the closing gate!", props=["ladder", "door"], pause=0.14, act=5),
            _beat("billionaire_bunker", "prop_insert", "pull_plug", "gw", ["determined", "smirk"], "triumph", "unplug",
                  "Then I gripped Vance's master cord and unplugged his rig!", props=["wall_socket_cord", "counter_display"], pause=0.20, act=5),
            # Act 6 (76-88s): Warm Homecoming + Chilling Final Twist
            _beat("town_square", "wide_establish", "cheer", "mom", ["happy_grin", "sad_tear"], "triumph", "warm_chime",
                  "Instantly our porch plaque flashed back to warm number four!", props=["house_plaque", "counter_display"], pause=0.16, act=6),
            _beat("living_room", "over_shoulder", "cheer", "dad", ["happy_grin", "neutral"], "happy", "pop",
                  "We rolled my suitcase inside onto the warm rug.", props=["suitcase", "coffee_cup"], pause=0.14, act=6),
            _beat("town_square", "push_in", "shrug", "gw", ["smirk", "wide_eyed_shock"], "reveal", "pop_ding",
                  "Now Vance's palace reads zero, yet his clock just started ticking.", props=["house_plaque", "alarm_clock"], pause=0.40, act=6, time_of_day="night"),
        ],
    },
    {
        "premise_id": "mayor_lawyer_house_rule",
        "universe": "suburban_lawyer_eviction_mystery",
        "environment_type": "house_exterior",
        "gag_candidate": False,
        "title": "In This Town, The Mayor Can Evict You At Two O'Clock #Shorts",
        "hook": "In this town, the Mayor's lawyer can seize your home if you are one second late.",
        "theme": "mayor_lawyer_deed_mystery",
        "twist": "Cutting cleanly from town hall onto our front lawn proved the Mayor forged every kitchen clock ten minutes fast—until we plugged in the real city clock.",
        "cast": [
            {"id": "mom", "preset": "mom", "label": "Mom"},
            {"id": "max", "preset": "best_friend_boy", "label": "Max"},
            {"id": "lawyer", "preset": "lawyer", "label": "Lawyer Sterling"},
            {"id": "mayor", "preset": "mayor", "label": "Mayor Vance"},
        ],
        "shots": [
            # Act 1: Cozy sunlit house exterior & full breakfast dining routine
            _beat("house_exterior", "dutch_hook", "point_up", "gw", ["neutral", "happy_grin"], "curious", "bass_drop",
                  "In this town, late rent means losing your home forever.", props=["house_plaque"], pause=0.16, act=1),
            _beat("kitchen", "wide_establish", "nod", "mom", ["happy_grin", "neutral"], "happy", "pop",
                  "At breakfast, Mom set buttered toast on our dining table.", props=["food_plate", "coffee_cup"], pause=0.14, act=1),
            _beat("kitchen", "over_shoulder", "talk_fast", "mom", ["smirk", "neutral"], "happy", "clock_tick",
                  "Every family kept gold coins ready before two o'clock daily.", props=["treasure_gold"], pause=0.14, act=1),
            _beat("house_exterior", "push_in", "wave", "max", ["happy_grin", "smirk"], "happy", "whoosh",
                  "Best friend Max walked up our porch steps past flower planters.", props=["house_plaque"], pause=0.14, act=1),
            # Act 2: Mayor & Lawyer walk in cleanly on the new lawn entrance setup!
            _beat("town_square", "wide_establish", "point_up", "mayor", ["smirk", "angry_furrowed"], "tense", "footsteps",
                  "Downtown at one-fifty, Mayor Vance grinned at his gold ledger.", props=["book"], pause=0.14, act=2),
            _beat("house_exterior", "chase_follow", "walk_in", "lawyer", ["smirk", "talking_open"], "tense", "footsteps",
                  "Promptly, Lawyer Sterling marched cleanly up our front stone walkway!", props=["folder"], pause=0.16, act=2),
            _beat("house_exterior", "over_shoulder", "talk_fast", "mayor", ["angry_furrowed", "smirk"], "panic", "door_slam",
                  "Beside our porch door, Vance barked: 'Two o'clock—sign over keys!'", props=["door", "folder"], pause=0.16, act=2),
            _beat("living_room", "closeup_face", "recoil", "mom", ["sad_tear", "wide_eyed_shock"], "panic", "clock_tick",
                  "Inside, our wall clock read two while suitcases sat ready!", props=["suitcase", "alarm_clock"], pause=0.14, act=2),
            _beat("living_room", "over_shoulder", "idle_look", "gw", ["curious", "angry_furrowed"], "tense", "pop",
                  "Wait—Max's digital phone clock still showed one fifty-one!", props=["phone", "alarm_clock"], pause=0.16, act=2),
            # Act 3: Midnight investigation at Town Hall
            _beat("town_square", "chase_follow", "walk_in", "gw", ["determined", "scared_side_glance"], "tense", "footsteps",
                  "Under starry midnight skies, Max and I crept past lamp posts.", props=["alarm_clock"], pause=0.14, act=3, time_of_day="night"),
            _beat("house_exterior", "prop_insert", "grab_prop", "max", ["scared_side_glance", "wide_eyed_shock"], "tense", "hatch_creak",
                  "Behind Mayor Vance's mansion lawn, we opened his cellar floor hatch!", props=["floor_hatch"], pause=0.16, act=3, time_of_day="night"),
            _beat("billionaire_bunker", "wide_establish", "recoil", "gw", ["wide_eyed_shock", "panicked_scream"], "reveal", "bass_drop",
                  "Smoke drifted beside humming cabinets rewiring every clock ten minutes fast!", props=["smoke_plume", "wall_socket_cord"], pause=0.16, act=3, time_of_day="night"),
            _beat("billionaire_bunker", "over_shoulder", "lean_in", "max", ["angry_furrowed", "wide_eyed_shock"], "reveal", "click",
                  "Inside brass books, Vance and Sterling listed twelve stolen houses!", props=["book", "folder"], pause=0.14, act=3, time_of_day="night"),
            # Act 4: Counter-plan & Return at Dawn
            _beat("kitchen", "wide_establish", "talk_fast", "mom", ["determined", "happy_grin"], "chase", "pop",
                  "Next morning beside warm mugs, Mom, Max, and I planned.", props=["coffee_cup", "phone"], pause=0.14, act=4),
            _beat("house_exterior", "over_shoulder", "walk_in", "lawyer", ["smirk", "neutral"], "tense", "footsteps",
                  "At one fifty-two, Lawyer Sterling strode onto our lawn again.", props=["folder", "door"], pause=0.14, act=4),
            _beat("house_exterior", "push_in", "talk_fast", "gw", ["determined", "smirk"], "chase", "whoosh",
                  "Opening our front door calmly, I invited Max beside our gate!", props=["door"], pause=0.14, act=4),
            _beat("billionaire_bunker", "chase_follow", "sprint_forward", "max", ["determined", "angry_furrowed"], "chase", "footsteps",
                  "Meanwhile Max raced into the cellar straight toward Vance's breaker!", props=["wall_socket_cord"], pause=0.16, act=4),
            # Act 5: Confrontation & Master Cord Pull
            _beat("billionaire_bunker", "whip_pan", "panic_hands", "mayor", ["angry_furrowed", "panicked_scream"], "panic", "intercom",
                  "'Lock those cellar gates!' shouted Mayor Vance hitting emergency switches!", props=["red_button", "iron_gate"], pause=0.16, act=5),
            _beat("billionaire_bunker", "crash_zoom", "recoil", "lawyer", ["panicked_scream", "sweating_nervous"], "panic", "spark",
                  "Iron gates clanged spitting bright sparks across Sterling's briefcase!", props=["iron_gate", "folder"], pause=0.14, act=5),
            _beat("billionaire_bunker", "low_angle_hero", "point_up", "max", ["determined", "happy_grin"], "reveal", "whoosh",
                  "Max wedged our tall wooden ladder blocking iron bars open!", props=["ladder", "iron_gate"], pause=0.14, act=5),
            _beat("billionaire_bunker", "prop_insert", "pull_plug", "gw", ["determined", "smirk"], "triumph", "unplug",
                  "Then I gripped Vance's rigged master clock cord and unplugged it!", props=["wall_socket_cord", "alarm_clock"], pause=0.20, act=5),
            # Act 6: Triumph & Clean Twist
            _beat("house_exterior", "wide_establish", "cheer", "mom", ["happy_grin", "sad_tear"], "triumph", "warm_chime",
                  "Every neighbor cheered outside our lawn as sirens hauled Vance away!", props=["house_plaque"], pause=0.16, act=6),
            _beat("kitchen", "over_shoulder", "cheer", "max", ["happy_grin", "neutral"], "happy", "pop",
                  "Mom poured warm cocoa while breakfast plates filled our table!", props=["coffee_cup", "food_plate"], pause=0.14, act=6),
            _beat("house_exterior", "push_in", "shrug", "gw", ["smirk", "wide_eyed_shock"], "reveal", "pop_ding",
                  "Now our clock reads true, though Lawyer Sterling kept one spare key.", props=["alarm_clock", "house_plaque"], pause=0.40, act=6, time_of_day="night"),
        ],
    },
]


# Dynamic 6-act universe templates used cleanly beyond CURATED_STORIES (0 scifi/space filler!)
DYNAMIC_UNIVERSES = [
    ("town_square", "best_friend_boy", "Max", "mayor", "Mayor",
     "In This Town, Whispering After Sunset Costs Gold Coins",
     "In this town, whispering past sunset costs five gold coins each word.",
     "the Mayor rigged streetlamp mics to harvest voices into a hidden bunker",
     ["treasure_gold", "golden_mic", "wall_socket_cord"], False),
    ("school_hallway", "best_friend_girl", "Maya", "teacher", "Ms. Vance",
     "In This Town, Hallway Lockers Rewind Five Minutes Back",
     "In this town, touching brass lockers rewinds your morning five minutes.",
     "a glitched locker coil dropped players straight into yellow basement halls",
     ["door", "alarm_clock", "wall_socket_cord"], True),
    ("kitchen", "mom", "Mom", "mayor", "Watchmaker",
     "In This Town, Kitchen Clocks Spin Backward Past Noon",
     "In this town, kitchen clocks run backward every afternoon past noon.",
     "the Watchmaker hoarded lost town hours inside an underground gear room",
     ["alarm_clock", "food_plate", "wall_socket_cord"], False),
    ("haunted_park", "best_friend_boy", "Max", "shopkeeper", "Attendant",
     "In This Town, Basement Trapdoors Swap Bedrooms At Midnight",
     "In this town, opening basement trapdoors swaps houses across town.",
     "a glitched cellar switch linked portals beneath Main Street",
     ["door", "lever", "wall_socket_cord"], True),
    ("town_square", "neighbor", "Neighbor", "mayor", "Mayor",
     "In This Town, Red Crosswalks Freeze Everyone's Sneakers Solid",
     "In this town, one step off crosswalks freezes sneakers onto asphalt.",
     "the Mayor hid giant street coils wired beside the clocktower button",
     ["vehicle", "red_button", "wall_socket_cord"], False),
    ("shrink_school", "best_friend_boy", "Leo", "teacher", "Principal",
     "In This Town, Lying At School Shrinks You One Inch",
     "In this town, telling lies at school shrinks you one inch.",
     "the Principal rigged an oversized yardstick dial to silence noisy kids",
     ["giant_ruler", "lever", "wall_socket_cord"], False),
    ("gravity_city", "best_friend_girl", "Maya", "mayor", "Sky Captain",
     "In This Town, Roof Doors Float Skyward Every Tuesday",
     "In this town, unlocked roof doors float upward into gray clouds.",
     "an anti-gravity rooftop cord opened a bizarre yellow trapdoor",
     ["door", "lever", "wall_socket_cord"], True),
    ("town_square", "best_friend_girl", "Maya", "shopkeeper", "Shopkeeper",
     "In This Town, Corner Phones Ring Before You Speak",
     "In this town, town phones ring seconds before you think out loud.",
     "a hidden cellar server recorded thoughts straight into gold records",
     ["phone", "alarm_clock", "wall_socket_cord"], False),
]


def _sync_beat_visuals(sh: dict[str, Any]):
    """Keep shot props & actions 1:1 aligned with spoken keywords, no dummy doors, zero floating badges."""
    sh.pop("num_gw", None)
    sh.pop("num_other", None)
    sh.pop("num_color", None)

    txt = str(sh.get("text", "")).lower()
    props = [p for p in (sh.get("custom_props") or []) if not str(p).startswith("signboard_")]
    env = str(sh.get("environment_type") or sh.get("set") or "town_square")

    # Strip unrelated dummy 'door' props when the shot narration never mentions doors/hatches/mirrors/gates
    if "door" in props and not re.search(
        r"\b(?:door|doors|airlock|mirror|mirrors|gate|gates|locked|cellar)\b", txt
    ):
        props = [p for p in props if p != "door"]

    # Map spoken keywords strictly to safe built-in grounded props matching review_frames ALIGNMENT_RULES
    keyword_props: list[tuple[str, str]] = [
        (r"\b(?:unplug|unplugged|plug|cord|cords|cable|cables|socket|outlet)\b", "wall_socket_cord"),
        (r"\b(?:smoke|fumes|haze|smoldering)\b", "smoke_plume"),
        (r"\b(?:hatch|hatches|trapdoor|trapdoors)\b", "floor_hatch"),
        (r"\b(?:iron doors|iron gates|courtyard gates|steel gates|shut gates)\b", "iron_gate"),
        (r"\b(?:puppy|dog|dogs|milo)\b", "dog_pet"),
        (r"\b(?:chalkboard|eat your toast|pop quiz)\b", "chalkboard_quiz" if "quiz" in txt else "chalkboard_toast"),
        (r"\b(?:suitcase|suitcases|luggage)\b", "suitcase"),
        (r"\b(?:ladder|ladders)\b", "ladder"),
        (r"\b(?:book|books|ledger|rulebook|diary|journal)\b", "book"),
        (r"\b(?:counter|scoreboard|number\s+board|headcount|countdown)\b", "counter_display"),
        (r"\b(?:plaque|house number|house numbers|porch sign|number on your|our house says)\b", "house_plaque"),
        (r"\b(?:cat|cats|tabby|lust|ginger)\b", "cat_pet"),
        (r"\b(?:ginger|tabby|both cats)\b", "ginger_cat"),
        (r"\b(?:gift|gifts|present|presents)\b", "gift_box"),
        (r"\b(?:laptop|computer|monitor)\b", "laptop"),
        (r"\b(?:folder|folders|document|documents|evidence|blueprint|blueprints)\b", "folder"),
        (r"\b(?:coffee|cup|cups|mug|mugs|cocoa)\b", "coffee_cup"),
        (r"\b(?:bell|bells)\b", "bell"),
        (r"\b(?:mic|microphone|intercom|speaker|beam|beams)\b", "golden_mic"),
        (r"\b(?:ruler|shrink|inch)\b", "giant_ruler"),
        (r"\b(?:lever|dial)\b", "lever"),
        (r"\b(?:button|switch|switches)\b", "spaceship_console" if "spaceship" in env else "red_button"),
        (r"\b(?:door|doors|airlock|mirror|mirrors|gate|gates)\b", "door"),
        (r"\b(?:phone|trivia|riddles)\b", "phone"),
        (r"\b(?:laser|blaster)\b", "laser_blaster"),
        (r"\b(?:alarm clock|(?<!o')clock|clocks)\b", "alarm_clock"),
        (r"\b(?:toast|plate|plates|pie|pizza|breakfast|supper)\b", "food_plate"),
        (r"\b(?:car|cars|bus|truck|van|cart)\b", "vehicle"),
    ]
    matched_props: list[str] = []
    for pat, pname in keyword_props:
        if re.search(pat, txt) and pname not in matched_props:
            matched_props.append(pname)
    for pname in matched_props:
        if pname not in props:
            props.append(pname)
    # Prioritize explicitly spoken/synced props if > 3 props accumulated
    if len(props) > 3:
        extras = [p for p in props if p not in matched_props]
        props = (matched_props + extras)[:3]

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


def _ensure_min_shot_cuts(story: dict[str, Any], min_shots: int = TARGET_MIN_SHOTS) -> dict[str, Any]:
    """Ensure brisk Gneef cut cadence across 26-32 shots without inflating word counts."""
    min_target = max(TARGET_MIN_SHOTS, min(TARGET_MAX_SHOTS, int(min_shots)))
    for min_w in (13, 10, 8):
        if len(story["shots"]) >= min_target:
            break
        paced: list[dict[str, Any]] = []
        need = min_target - len(story["shots"])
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
    """Validate 6-act 68-88s pacing (26-32 shots, 200-255 words), 'In this town' hook, cast, grammar & prop alignment."""
    issues: list[str] = []
    shots = story.get("shots") or []
    if len(shots) < TARGET_MIN_SHOTS:
        issues.append(f"too_few_shots:{len(shots)}")
    elif len(shots) > TARGET_MAX_SHOTS:
        issues.append(f"too_many_shots:{len(shots)}")
    if not shots:
        return issues

    first_txt = str(shots[0].get("text") or "").strip()
    if not re.match(r"^\s*in\s+this\s+town\b", first_txt, re.IGNORECASE):
        issues.append("missing_in_this_town_hook")
    if len(first_txt.split()) > 16:
        issues.append(f"hook_too_long:{len(first_txt.split())}")

    cast = story.get("cast") or []
    if len(cast) < 2 or not any(str(c.get("label") or "").strip() for c in cast):
        issues.append("missing_named_characters")

    full_txt = " ".join(str(s.get("text") or "") for s in shots)
    title_txt = str(story.get("title") or "")
    combined = f"{title_txt} {full_txt}"

    if not re.search(r"\b(?:I|my|me|we|us|our)\b", full_txt, re.IGNORECASE):
        issues.append("missing_first_person_narration")

    bad_patterns = (
        (r"\bep\s*#\d+\b", "episodic_numbering"),
        (r"\bepisode\s*#?\d+\b", "episodic_numbering"),
        (r"\bpart\s+[234]\b", "multi_part_reference"),
        (r"\blast\s+episode\b", "sequel_reference"),
        (r"\bnext\s+episode\b", "sequel_reference"),
        (r"\buntil\s+tomorrow'?s\b", "sequel_tease"),
        (r"\bwhole\s+sector\b", "sci_fi_filler"),
        (r"\bsector\s+map\b", "sci_fi_filler"),
        (r"\bwarp\s+core\b", "sci_fi_filler"),
        (r"\bstarship\s+bridge\b", "sci_fi_filler"),
        (r"\b([a-z]{2,})\s+\1\b", "duplicate_adjacent_word"),
    )
    for pat, label in bad_patterns:
        if re.search(pat, combined, re.IGNORECASE):
            issues.append(f"incoherent_phrase:{label}")

    words = len(full_txt.split())
    if words < TARGET_MIN_WORDS or words > TARGET_MAX_WORDS:
        issues.append(f"word_count_out_of_68_88s_range:{words}")

    prop_rules = (
        (r"\b(?:unplug|unplugged|plug|cord|cords|socket|outlet|cable|cables)\b", ("wall_socket_cord",)),
        (r"\b(?:smoke|fumes|haze|smoldering)\b", ("smoke_plume",)),
        (r"\b(?:hatch|hatches|trapdoor|trapdoors)\b", ("floor_hatch", "door")),
        (r"\b(?:iron doors|iron gates|courtyard gates|steel gates|shut gates)\b", ("iron_gate", "door")),
        (r"\b(?:puppy|dog|dogs|milo)\b", ("dog_pet",)),
        (r"\b(?:suitcase|suitcases|luggage)\b", ("suitcase",)),
        (r"\b(?:ladder|ladders)\b", ("ladder",)),
        (r"\b(?:book|books|ledger|rulebook|diary|journal)\b", ("book",)),
        (r"\b(?:counter|scoreboard|number\s+board|headcount|countdown)\b", ("counter_display",)),
        (r"\b(?:plaque|house number|house numbers|porch sign)\b", ("house_plaque",)),
        (r"\b(?:cat|cats|tabby|lust|ginger)\b", ("cat_pet", "ginger_cat")),
        (r"\b(?:gift|gifts|present|presents)\b", ("gift_box",)),
        (r"\b(?:laptop|computer|monitor)\b", ("laptop",)),
        (r"\b(?:folder|folders|document|documents|evidence|blueprint|blueprints)\b", ("folder",)),
        (r"\b(?:coffee|cup|cups|mug|mugs|cocoa)\b", ("coffee_cup",)),
        (r"\b(?:bell|bells)\b", ("bell",)),
        (r"\b(?:button|switch|switches)\b", ("red_button", "spaceship_console")),
        (r"\b(?:lever|dial)\b", ("lever",)),
        (r"\b(?:door|doors|airlock|mirror)\b", ("door", "iron_gate")),
        (r"\b(?:mic|microphone|intercom|beam|beams)\b", ("golden_mic", "beam_stream")),
        (r"\b(?:toast|plate|plates|pie|pizza|breakfast|supper)\b", ("food_plate",)),
        (r"\b(?:phone|trivia|riddles)\b", ("phone",)),
        (r"\b(?:alarm clock|(?<!o')clock|clocks)\b", ("alarm_clock",)),
        (r"\b(?:laser|blaster)\b", ("laser_blaster",)),
        (r"\b(?:ruler|shrink|inch)\b", ("giant_ruler",)),
    )

    for s in shots:
        stxt = str(s.get("text") or "").strip()
        if not stxt:
            issues.append(f"empty_shot_text:shot_{s.get('id', '?')}")
            break
        if s.get("num_gw") or s.get("num_other"):
            issues.append(f"floating_badge_data_present:shot_{s.get('id', '?')}")
            break
        cprops = set(str(p) for p in (s.get("custom_props") or []))
        if any(p.startswith("signboard_") for p in cprops):
            issues.append(f"floating_signboard_prop:shot_{s.get('id', '?')}")
            break
        low = stxt.lower()
        for pat, req in prop_rules:
            if re.search(pat, low) and not any(r in cprops for r in req):
                issues.append(f"missing_prop:{'/'.join(req)}:shot_{s.get('id', '?')}")
                break
    return issues


def _format_fewshot_robocats() -> str:
    """Serialize Flagship #1 (robocats_factory) as a compact 6-act JSON few-shot template for LLMs."""
    rc = CURATED_STORIES[0]
    compact = {
        "premise_id": rc["premise_id"],
        "environment_type": rc["environment_type"],
        "gag_candidate": rc["gag_candidate"],
        "title": rc["title"],
        "hook": rc["hook"],
        "theme": rc["theme"],
        "twist": rc["twist"],
        "cast": rc["cast"],
        "shots": [
            {
                "act": s.get("act"),
                "environment_type": s["environment_type"],
                "camera_move": s["camera_move"],
                "mood": s["mood"],
                "sfx": s["sfx"],
                "focus": s["focus"],
                "gw_action": s["gw_action"],
                "gw_expr": s["gw_expr"],
                "custom_props": s["custom_props"],
                "pause": s["pause"],
                "text": s["text"],
            }
            for s in rc["shots"]
        ],
    }
    return json.dumps(compact, ensure_ascii=False)


def _try_llm_story(
    ep_num: int,
    used_titles: list[str],
    used_premises: list[str],
    lessons: dict[str, Any] | None = None,
) -> dict[str, Any] | None:
    """Optional Gemini/OpenAI story director using robocats_factory as a 6-act Gneef few-shot template."""
    del ep_num
    gemini_key = os.environ.get("GEMINI_API_KEY", "").strip()
    openai_key = os.environ.get("OPENAI_API_KEY", "").strip()
    if not gemini_key and not openai_key:
        return None

    lessons = lessons or {}
    pref_envs = [e for e in (lessons.get("preferred_environments") or []) if e in VALID_ENVIRONMENTS]
    avoid_envs = lessons.get("avoid_environments") or []
    fewshot_json = _format_fewshot_robocats()

    system_msg = (
        "You are a viral Roblox 3D Gneef-style Short screenwriter for 'Greyish-wolf' (@dreamworldstales). "
        "Return strict JSON matching the schema and storytelling craft of the example."
    )
    prompt = (
        "Write ONE 100% standalone 6-act first-person Roblox Short (68-88 seconds total, 200-255 spoken words, 26-30 shots).\n"
        f"NEVER repeat these past titles or premises:\nTitles: {used_titles[-30:]}\nPremises: {used_premises[-30:]}\n"
        f"Preferred sets: {pref_envs[:4] or ['town_square', 'school_hallway', 'kitchen']} | Avoid: {avoid_envs[:3]}\n\n"
        "MANDATORY 6-ACT BLUEPRINT:\n"
        "- Act 1 (Shots 1-4, 0-10s): Shot 01 opens with 'In this town, ...' (<=15 words) stating ONE vivid daily ritual + named protagonist/companion.\n"
        "- Act 2 (Shots 5-9, 10-24s): Show normal neighborhood routine, relationships/rivalries, and the exact eerie crack/anomaly.\n"
        "- Act 3 (Shots 10-16, 24-44s): Show step-by-step physical clue tracking (tracks/shafts/stairs) leading to a jaw-dropping secret.\n"
        "- Act 4 (Shots 17-21, 44-60s): Confide in best friend next day, form a concrete clever plan, and execute a tense infiltration.\n"
        "- Act 5 (Shots 22-26, 60-76s): Alarm/intercom exposes them, villain orders attack, emotional loyalty/power twist flips the trap.\n"
        "- Act 6 (Shots 27-30, 76-88s): Warm happy payoff + chilling cliffhanger proving the mastermind is still out there.\n\n"
        "HARD CONSTRAINTS:\n"
        "- Total words across shots MUST be strictly 200-255 words across 26-30 shots. Clean natural English; zero 'Part 2'/'Ep #', zero sci-fi filler.\n"
        "- Valid environment_type: kitchen, school_hallway, town_square, haunted_park, billionaire_bunker, gravity_city, shrink_school.\n"
        "- Valid SFX: pop, whoosh, click, footsteps, clock_tick, door_slam, hatch_creak, factory_hum, intercom, alarm, gasp, unplug, spark, bell, bass_drop, fire_crackle, glass_break, coin_clink, thunder_wind, warm_chime, cat_meow, cat_hiss.\n"
        "- Valid custom_props: wall_socket_cord, red_button, lever, door, phone, food_plate, vehicle, alarm_clock, golden_mic, beam_stream, giant_ruler, treasure_gold, laser_blaster. NEVER emit floating text signboards or 'chalkboard'.\n\n"
        f"FEW-SHOT FLAGSHIP EXAMPLE (match this causal depth, pacing, and emotional payoff):\n{fewshot_json}\n"
    )

    try:
        import urllib.request

        if gemini_key:
            url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash:generateContent?key={gemini_key}"
            body = json.dumps({
                "systemInstruction": {"parts": [{"text": system_msg}]},
                "contents": [{"parts": [{"text": prompt}]}],
                "generationConfig": {"responseMimeType": "application/json", "temperature": 0.88},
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
                "messages": [
                    {"role": "system", "content": system_msg},
                    {"role": "user", "content": prompt},
                ],
                "temperature": 0.88,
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
        if not (TARGET_MIN_SHOTS <= len(shots) <= TARGET_MAX_SHOTS):
            return None
        words = sum(len(s.get("text", "").split()) for s in shots)
        if not (TARGET_MIN_WORDS <= words <= TARGET_MAX_WORDS):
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

        for idx, s in enumerate(shots):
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
            s["act"] = s.get("act") or min(6, 1 + (idx * 6) // max(1, len(shots)))
            s["pause"] = float(max(0.12, min(0.48, float(s.get("pause", 0.14)))))
            _sync_beat_visuals(s)
            if not isinstance(s.get("exact_character_action"), dict):
                s["exact_character_action"] = {
                    "actor": "gw",
                    "action": s.get("gw_action", "idle_look"),
                    "target_prop": s["custom_props"][0] if s["custom_props"] else None,
                    "freeze": cm == "freeze_frame",
                    "two_handed": s.get("gw_action") in ("pull_plug", "grab_plug", "yank", "grab_prop"),
                }
        if validate_story_coherence(parsed):
            return None
        return parsed
    except Exception as exc:
        print(f"[story_generator] LLM fallback to 6-act curated/dynamic engine ({exc})")
        return None


def _build_dynamic_story(
    ep_num: int,
    used_ids: set[str],
    recent_envs: list[str] | None = None,
    lessons: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Build a 100% standalone 6-act (68-88s, 200-255w, 28 shots) 'In this town, ...' mystery episode."""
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
        # Act 1 (0-10s, Shots 1-4): Cozy rule + characters
        _beat(env, "dutch_hook", "point_up", "gw", ["neutral", "wide_eyed_shock"], "curious", "bass_drop",
              hook_line, props=[main_prop], pause=0.16, act=1),
        _beat("kitchen", "wide_establish", "nod", "helper", ["happy_grin", "neutral"], "happy", "pop",
              f"Every morning {helper_name} met me outside our door.",
              props=["door"], pause=0.14, act=1),
        _beat("kitchen", "over_shoulder", "idle_look", "gw", ["happy_grin", "smirk"], "happy", "clock_tick",
              "Beside breakfast toast, everyone obeyed that rule before clocks.",
              props=["food_plate", "alarm_clock"], pause=0.14, act=1),
        _beat(env, "prop_insert", "wave", "friend2", ["happy_grin", "neutral"], "happy", "pop",
              f"Even {second_friend_name} checked that ritual daily walking outside.",
              props=[main_prop], pause=0.14, act=1),
        # Act 2 (10-24s, Shots 5-9): Normal life & sudden anomaly
        _beat(env, "wide_establish", "walk_in", "gw", ["neutral", "scared_side_glance"], "curious", "footsteps",
              "Most afternoons, kids biked smoothly past parked neighborhood cars.",
              props=["vehicle"], pause=0.14, act=2),
        _beat(env, "whip_pan", "recoil", "helper", ["wide_eyed_shock", "scared_side_glance"], "tense", "gasp",
              f"Then one night, {helper_name} froze beside flashing street clocks!",
              props=["alarm_clock"], pause=0.14, act=2),
        _beat(env, "closeup_face", "talk_fast", "helper", ["panicked_scream", "wide_eyed_shock"], "panic", "click",
              f"'{helper_name}!' I gasped as locked doors trapped families!",
              props=["door"], pause=0.14, act=2),
        _beat("kitchen", "over_shoulder", "idle_look", "gw", ["sad_frown", "scared_side_glance"], "tense", "clock_tick",
              "By dawn muddy tracks led straight across front grass.",
              props=["door"], pause=0.14, act=2),
        _beat(env, "prop_insert", "lean_in", "gw", ["wide_eyed_shock", "angry_furrowed"], "tense", "whoosh",
              "Worse yet—buried cables pulsed right toward dark woods!",
              props=["wall_socket_cord"], pause=0.16, act=2),
        # Act 3 (24-44s, Shots 10-16): Step-by-step investigation & shocking discovery
        _beat("haunted_park", "chase_follow", "walk_in", "gw", ["scared_side_glance", "angry_furrowed"], "tense", "footsteps",
              "Heart pounding, I tracked those cords between oak trees.",
              props=["wall_socket_cord"], pause=0.14, act=3),
        _beat("haunted_park", "prop_insert", "grab_prop", "gw", ["wide_eyed_shock", "angry_furrowed"], "tense", "hatch_creak",
              "Behind thick hedges sat one rusty cellar shaft door!",
              props=["door"], pause=0.14, act=3),
        _beat("billionaire_bunker", "wide_establish", "recoil", "gw", ["wide_eyed_shock", "panicked_scream"], "reveal", "bass_drop",
              "Climbing down revealed an impossible humming machine vault!",
              props=["spaceship_console"], pause=0.16, act=3),
        _beat("billionaire_bunker", "prop_insert", "idle_look", "gw", ["panicked_scream", "wide_eyed_shock"], "reveal", "factory_hum",
              f"Inside, {twist_desc} below our street.",
              props=[sec_prop], pause=0.14, act=3),
        _beat("billionaire_bunker", "low_angle_hero", "point_up", "villain", ["smirk", "angry_furrowed"], "reveal", "intercom",
              f"Up on balconies grinned {villain_name} holding brass microphones!",
              props=["golden_mic", sec_prop], pause=0.14, act=3),
        _beat("billionaire_bunker", "closeup_face", "recoil", "gw", ["scared_side_glance", "angry_furrowed"], "panic", "click",
              "Snapping quick phone proof, I crept silently back upstairs.",
              props=["phone"], pause=0.16, act=3),
        # Act 4 (44-60s, Shots 17-21): Confide in friend, plan & infiltration
        _beat("kitchen", "over_shoulder", "talk_fast", "helper", ["wide_eyed_shock", "angry_furrowed"], "tense", "pop",
              f"At dawn I showed {helper_name} phone photos over toast.",
              props=["phone", "food_plate"], pause=0.14, act=4),
        _beat("kitchen", "closeup_face", "nod", "helper", ["angry_furrowed", "smirk"], "chase", "click",
              f"{helper_name} nodded fast—we must unplug their cellar cord.",
              props=["wall_socket_cord"], pause=0.14, act=4),
        _beat("haunted_park", "push_in", "lean_in", "gw", ["scared_side_glance", "angry_furrowed"], "chase", "whoosh",
              "Later we hid inside a supply cart outside doors.",
              props=["vehicle", "door"], pause=0.14, act=4),
        _beat("billionaire_bunker", "chase_follow", "walk_in", "helper", ["scared_side_glance", "talking_open"], "chase", "footsteps",
              "Rolling down dark tunnels, our cart stopped behind crates.",
              props=["vehicle"], pause=0.14, act=4),
        _beat("billionaire_bunker", "over_shoulder", "idle_look", "gw", ["angry_furrowed", "talking_open"], "tense", "factory_hum",
              "Across tiles sat their glowing master wall power plug.",
              props=["wall_socket_cord"], pause=0.16, act=4),
        # Act 5 (60-76s, Shots 22-26): Intercom exposure, cornered & loyalty twist
        _beat("billionaire_bunker", "whip_pan", "recoil", "helper", ["panicked_scream", "wide_eyed_shock"], "panic", "intercom",
              "CLANG! A wrench fell, blasting intercoms: 'Intruders inside!'",
              props=["golden_mic"], pause=0.16, act=5),
        _beat("billionaire_bunker", "crash_zoom", "talk_fast", "villain", ["angry_furrowed", "smirk"], "panic", "alarm_clock",
              f"'{villain_name} orders lockdown!' screamed alarms as heavy doors shut!",
              props=["door", main_prop], pause=0.14, act=5),
        _beat("billionaire_bunker", "over_shoulder", "panic_hands", "friend2", ["panicked_scream", "wide_eyed_shock"], "panic", "spark",
              f"Laser traps cornered {second_friend_name} beside glowing red buttons!",
              props=["red_button", "laser_blaster"], pause=0.14, act=5),
        _beat("billionaire_bunker", "low_angle_hero", "cheer", "helper", ["angry_furrowed", "happy_grin"], "reveal", "whoosh",
              f"Out of fierce loyalty, {helper_name} jammed their master button!",
              props=["red_button"], pause=0.16, act=5),
        _beat("billionaire_bunker", "prop_insert", "pull_plug", "gw", ["angry_furrowed", "smirk"], "triumph", "unplug",
              "I lunged fast and unplugged the master wall cord!",
              props=["wall_socket_cord"], pause=0.20, act=5),
        # Act 6 (76-88s, Shots 27-28): Resolution + cliffhanger
        _beat(env, "wide_establish", "cheer", "helper", ["happy_grin", "smirk"], "triumph", "warm_chime",
              f"Every weird lock snapped open as {helper_name} cheered!",
              props=["door"], pause=0.16, act=6),
        _beat(env, "push_in", "shrug", "gw", ["happy_grin", "scared_side_glance"], "reveal", "pop_ding",
              f"Our peaceful town healed—yet {villain_name} escaped through one door.",
              props=["door"], pause=0.42, act=6),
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
    """Attach clean Backrooms Crab Rave gag on ~1 in 4 qualifying surreal/glitch/basement episodes."""
    del ep_num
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
        naturally_connected = True
    else:
        # ~1 in 4 qualifying episodes trigger the connected Backrooms Crab Rave twist
        should_enable = naturally_connected and ((fitting_prior_count % 4) == 3)

    if not (should_enable and naturally_connected and shots):
        story["end_gag"] = {"enabled": False, "type": None}
        return story

    transitions: dict[str, tuple[str, str, str]] = {
        "haunted_park": (
            "arcade_basement_glitch",
            "Suddenly that basement arcade trapdoor popped open beneath us!",
            "Wait—why is yellow carpet blasting loud crab rave down here?!",
        ),
        "kitchen": (
            "mirror_portal_glitch",
            "Behind our hallway mirror, one secret trapdoor swung open!",
            "Hold on—did we fall straight inside a Backrooms rave?!",
        ),
        "town_square": (
            "basement_portal_glitch",
            "Resetting that broken clock opened a yellow trapdoor underground!",
            "No way—why are yellow suits dancing crab rave downstairs?!",
        ),
        "gravity_city": (
            "reality_glitch_trapdoor",
            "One reality glitch dropped roof doors into yellow halls!",
            "Wait—am I dreaming or crashing a weird basement rave?!",
        ),
        "school_hallway": (
            "dream_screen_portal",
            "That hallway locker coil opened a basement trapdoor below!",
            "Seriously—why are neon suits raving beneath our school?!",
        ),
    }
    reason, line1, line2 = transitions.get(
        env,
        (
            "surreal_glitch_trapdoor",
            "Wait—that glitching exit door opened straight into endless buzzing yellow rooms!",
            "Am I dreaming right now, or why is crab rave blasting down the hall?!",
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
            act=6,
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
            act=6,
        ),
    ]
    # Replace the last 2 Act 6 shots cleanly so 26-32 shots and 200-255 words remain intact!
    base_shots = shots[:-2] if len(shots) >= 26 else shots[:-1]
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


def load_quarantined_premises(max_age_hours: float = 24.0, fail_threshold: int = 2) -> set[str]:
    """Return premise_ids that failed >= fail_threshold times within max_age_hours."""
    if not FAILED_ATTEMPTS_PATH.exists():
        return set()
    try:
        data = json.loads(FAILED_ATTEMPTS_PATH.read_text(encoding="utf-8"))
    except Exception:
        return set()
    cutoff = dt.datetime.now(dt.timezone.utc) - dt.timedelta(hours=max_age_hours)
    quarantined: set[str] = set()
    for pid, rec in (data.items() if isinstance(data, dict) else ()):
        if not isinstance(rec, dict):
            continue
        recent = []
        for ts_str in rec.get("failures") or []:
            try:
                t = dt.datetime.fromisoformat(str(ts_str).replace("Z", "+00:00"))
                if t >= cutoff:
                    recent.append(ts_str)
            except Exception:
                pass
        if len(recent) >= fail_threshold:
            quarantined.add(str(pid))
    return quarantined


def record_failed_premise(premise_id: str, error_msg: str, max_age_hours: float = 24.0) -> int:
    """Log a render/QA failure timestamp for premise_id cleanly into work/failed_attempts.json."""
    WORK_DIR.mkdir(parents=True, exist_ok=True)
    data: dict[str, dict] = {}
    if FAILED_ATTEMPTS_PATH.exists():
        try:
            loaded = json.loads(FAILED_ATTEMPTS_PATH.read_text(encoding="utf-8"))
            if isinstance(loaded, dict):
                data = loaded
        except Exception:
            data = {}
    now = dt.datetime.now(dt.timezone.utc)
    cutoff = now - dt.timedelta(hours=max_age_hours)
    rec = data.get(premise_id) if isinstance(data.get(premise_id), dict) else {}
    recent: list[str] = []
    for ts_str in rec.get("failures") or []:
        try:
            t = dt.datetime.fromisoformat(str(ts_str).replace("Z", "+00:00"))
            if t >= cutoff:
                recent.append(ts_str)
        except Exception:
            pass
    recent.append(now.isoformat())
    data[premise_id] = {
        "failures": recent[-10:],
        "last_error": str(error_msg)[:400],
        "updated_at": now.isoformat(),
    }
    tmp_p = FAILED_ATTEMPTS_PATH.with_suffix(f".tmp.{os.getpid()}")
    tmp_p.write_text(json.dumps(data, indent=2), encoding="utf-8")
    tmp_p.replace(FAILED_ATTEMPTS_PATH)
    return len(recent)


def generate_episode(
    out_path: Path | None = None,
    premise_override: str | None = None,
    episode_number_override: int | None = None,
    gag_override: bool | None = None,
    exclude_premises: set[str] | list[str] | None = None,
) -> dict[str, Any]:
    history = load_history()
    past = history["episodes"]
    queued = _load_queued_episodes()
    known = past + queued
    ep_num = episode_number_override or (max((int(e.get("episode_number", 0)) for e in known), default=0) + 1)
    used_ids = {e.get("premise_id", "") for e in known}
    if not premise_override:
        used_ids |= load_quarantined_premises()
    if exclude_premises:
        used_ids |= {str(p) for p in exclude_premises}
    used_titles = [e.get("title", "") for e in known]
    recent_envs = [e.get("environment_type", "") for e in known[-3:]]
    fitting_prior_count = sum(
        1
        for e in known
        if e.get("gag_candidate") or FITTING_GAG_REGEX.search(f"{e.get('title','')} {e.get('hook','')} {e.get('twist','')}")
    )
    lessons = load_learned_lessons()

    story = None
    if premise_override:
        for s in CURATED_STORIES:
            if s["premise_id"] == premise_override:
                story = json.loads(json.dumps(s))
                break

    if story is None and not premise_override:
        story = _try_llm_story(ep_num, used_titles, list(used_ids), lessons=lessons)

    if story is None:
        curated = [s for s in CURATED_STORIES if s["premise_id"] not in used_ids]
        if curated:
            # Prefer new flagship stories (mayor_lawyer_house_rule, house_number_limit) and core flagships first when unused
            pref_envs = set(lessons.get("preferred_environments") or [])
            avoid_envs = set(lessons.get("avoid_environments") or [])
            flagship_order = {s["premise_id"]: idx for idx, s in enumerate(CURATED_STORIES)}
            priority_pids = {
                "mayor_lawyer_house_rule": 3,
                "house_number_limit": 2,
                "robocats_factory": 1,
                "bandaged_blue_eyes": 1,
            }
            curated_sorted = sorted(
                curated,
                key=lambda s: (
                    priority_pids.get(s["premise_id"], 0),
                    (2 if s.get("environment_type") in pref_envs else 0)
                    - (3 if s.get("environment_type") in avoid_envs else 0)
                    - (4 if s.get("environment_type") in recent_envs else 0),
                    -flagship_order.get(s["premise_id"], 99),
                ),
                reverse=True,
            )
            story = json.loads(json.dumps(curated_sorted[0]))
        else:
            story = _build_dynamic_story(ep_num, used_ids, recent_envs=recent_envs, lessons=lessons)

    min_shots = max(TARGET_MIN_SHOTS, int((lessons.get("pacing_targets") or {}).get("min_shots", TARGET_MIN_SHOTS)))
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
        sh["act"] = sh.get("act") or min(6, 1 + ((idx - 1) * 6) // max(1, len(story["shots"])))
        if str(sh.get("time_of_day", "")).lower() not in ("day", "night"):
            sh["time_of_day"] = "day"
        if sh["time_of_day"] != "night":
            low_txt = str(sh.get("text") or "").lower()
            if re.search(r"\b(?:midnight|night|nighttime|starry|moon|starlight|3:00 am|sunset|asleep|bedroom|sleeping)\b", low_txt):
                sh["time_of_day"] = "night"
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
    parser = argparse.ArgumentParser(description="Greyish-wolf 6-Act Standalone Town Story Generator")
    parser.add_argument("--out", type=Path, default=WORK_DIR / "episode_script.json")
    parser.add_argument("--premise", type=str, default=None, help="Optional premise_id override (e.g. robocats_factory)")
    parser.add_argument("--exclude-premises", type=str, default="", help="Comma-separated premise_ids to skip")
    parser.add_argument("--episode-number", type=int, default=None)
    parser.add_argument("--gag", action="store_true", help="Force-enable end-of-story Backrooms gag if connected")
    parser.add_argument("--no-gag", action="store_true", help="Disable end-of-story gag")
    parser.add_argument("--commit-history", action="store_true")
    parser.add_argument("--video-id", type=str, default=None)
    parser.add_argument("--publish-at", type=str, default=None)
    args = parser.parse_args()

    excl = {t.strip() for t in (args.exclude_premises or "").split(",") if t.strip()}
    gag_ov = True if args.gag else (False if args.no_gag else None)
    if args.commit_history:
        commit_episode_to_history(args.out, args.video_id, args.publish_at)
    else:
        generate_episode(args.out, premise_override=args.premise, episode_number_override=args.episode_number, gag_override=gag_ov, exclude_premises=excl)


if __name__ == "__main__":
    main()
