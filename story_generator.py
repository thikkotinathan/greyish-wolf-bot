"""Gneef-grade non-repeating story universe generator for Greyish-wolf (@dreamworldstales)."""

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
SURREAL_GAG_ENVS = {
    "underwater_lab",
    "haunted_park",
    "gravity_city",
    "shrink_school",
    "spaceship_bridge",
    "billionaire_bunker",
}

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
    pause: float = 0.24,
    scale_override: dict[str, float] | None = None,
    actor_positions: dict[str, list[float]] | None = None,
) -> dict[str, Any]:
    """Build one Gneef-paced 1:1 visual beat with structured action/prop/camera schema."""
    b: dict[str, Any] = {
        "environment_type": env,
        "set": env,
        "camera_move": cam,
        "cam": cam,
        "mood": mood,
        "sfx": sfx,
        "pause": pause,
        "focus": focus,
        "gw_action": action,
        "gw_expr": expr,
        "custom_props": props or [],
        "exact_character_action": {
            "actor": focus if action in ("hold_board", "beam_steal") else "gw",
            "action": action,
            "target_prop": (props[0] if props else None),
            "freeze": cam == "freeze_frame" or action == "freeze_pose",
            "two_handed": action in ("pull_plug", "grab_plug", "yank", "grab_prop", "hold_board", "press_button", "pull_lever"),
        },
        "text": text,
    }
    if num_gw is not None:
        b["num_gw"] = num_gw
        b["num_color"] = num_color
    if num_other:
        b["num_other"] = num_other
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
        "title": "In This Town, Everyone Gets 100 Words A Day #Shorts",
        "hook": "In this town, a glowing counter floats over your head and gives you only one hundred words a day.",
        "theme": "word_counter_mystery",
        "twist": "The Mayor rigged a hidden power cord from his Clock Tower mic to steal every muted citizen's words—until Greyish-wolf unplugged it from the wall.",
        "cast": [
            {"id": "mom", "preset": "mom", "label": "Mom"},
            {"id": "dad", "preset": "dad", "label": "Dad"},
            {"id": "liam", "preset": "best_friend_boy", "label": "Liam"},
            {"id": "maya", "preset": "best_friend_girl", "label": "Maya"},
            {"id": "teacher", "preset": "teacher", "label": "Teacher"},
            {"id": "mayor", "preset": "mayor", "label": "Mayor"},
            {"id": "neighbor", "preset": "neighbor", "label": "Neighbor"},
        ],
        "shots": [
            _beat("kitchen", "dutch_hook", "point_up", "gw", ["neutral", "wide_eyed_shock"], "curious", "bass_drop",
                  "In this town, a glowing counter floats right above your hair.",
                  props=["signboard_100"], num_gw="100", num_color="cyan", pause=0.14),
            _beat("kitchen", "push_in", "talk_fast", "gw", ["talking_open", "smirk"], "curious", "pop",
                  "You get one hundred words per day—and not one extra.",
                  props=["alarm_clock"], num_gw="98", num_color="green", pause=0.14),
            _beat("kitchen", "prop_insert", "panic_hands", "gw", ["wide_eyed_shock", "panicked_scream"], "panic", "click",
                  "Hit zero, CLICK! Your jaw locks mute until midnight.",
                  props=["signboard_0", "lock_jaw_chip"], num_gw="0", num_color="red", pause=0.16),
            _beat("kitchen", "over_shoulder", "lean_in", "mom", ["happy_grin", "neutral"], "happy", "whoosh",
                  "At breakfast, Mom whispered softly beside my toast,",
                  props=["food_plate"], num_gw="96", num_other={"mom": "88"}, pause=0.14),
            _beat("kitchen", "closeup_face", "nod", "mom", ["happy_grin", "neutral"], "happy", "pop",
                  "'Greyish-wolf, save every word you can before school!'",
                  props=["food_plate", "alarm_clock"], num_gw="96", num_other={"mom": "81"}, pause=0.16),
            _beat("kitchen", "whip_pan", "wave", "dad", ["smirk", "happy_grin"], "happy", "whoosh",
                  "Dad wouldn't even risk wasting breath on good morning!",
                  props=["chalkboard_toast"], num_gw="96", num_other={"dad": "100"}, pause=0.14),
            _beat("kitchen", "prop_insert", "hold_board", "dad", ["smirk", "neutral"], "curious", "click",
                  "He slammed down a chalkboard reading, EAT YOUR TOAST.",
                  props=["chalkboard_toast", "food_plate"], num_gw="96", num_other={"dad": "100"}, pause=0.20),
            _beat("school_hallway", "wide_establish", "walk_in", "gw", ["neutral", "scared_side_glance"], "tense", "door_slam",
                  "I burst through the doors into the noisy school hallway!",
                  props=["door"], num_gw="84", num_other={"liam": "6"}, pause=0.14),
            _beat("school_hallway", "chase_follow", "run_stop", "liam", ["wide_eyed_shock", "scared_side_glance"], "tense", "footsteps",
                  "Liam bolted across the tiles and grabbed my varsity sleeve.",
                  props=["phone"], num_gw="84", num_other={"liam": "6"}, pause=0.14),
            _beat("school_hallway", "dutch_hook", "recoil", "liam", ["wide_eyed_shock", "panicked_scream"], "panic", "alarm",
                  "His glowing red number blinked SIX! He looked terrified!",
                  props=["signboard_6"], num_gw="84", num_other={"liam": "6"}, pause=0.16),
            _beat("school_hallway", "closeup_face", "panic_hands", "liam", ["scared_side_glance", "panicked_scream"], "panic", "gasp",
                  "'Nobody who hits zero today wakes up tomorrow!' Liam hissed!",
                  props=["phone"], num_gw="84", num_other={"liam": "2"}, pause=0.18),
            _beat("school_hallway", "whip_pan", "recoil", "teacher", ["wide_eyed_shock", "angry_furrowed"], "panic", "bell",
                  "CLANG! Teacher slammed her clipboard and locked the classroom door!",
                  props=["door", "chalkboard_quiz"], num_gw="71", num_other={"teacher": "94"}, pause=0.16),
            _beat("school_hallway", "crash_zoom", "panic_hands", "teacher", ["panicked_scream", "angry_furrowed"], "panic", "bass_drop",
                  "'Pop oral quiz! Greyish-wolf, read every chapter aloud NOW!'",
                  props=["chalkboard_quiz"], num_gw="71", num_other={"teacher": "86"}, pause=0.18),
            _beat("school_hallway", "closeup_face", "talk_fast", "gw", ["talking_open", "panicked_scream"], "panic", "clock_tick",
                  "Wait—NO! My words bled away faster with every panicked answer!",
                  props=["chalkboard_quiz"], num_gw="52", num_color="orange", pause=0.15),
            _beat("school_hallway", "crash_zoom", "panic_hands", "gw", ["panicked_scream", "wide_eyed_shock"], "panic", "clock_tick",
                  "Seventy! Fifty! Twenty-nine! Kids chased me yelling trick riddles!",
                  props=["phone"], num_gw="29", num_color="orange", pause=0.16),
            _beat("school_hallway", "over_shoulder", "point_up", "maya", ["angry_furrowed", "scared_side_glance"], "chase", "whoosh",
                  "Maya flung open the exit! 'Run outside! Look at the plaza!'",
                  props=["door"], num_gw="14", num_color="red", num_other={"maya": "77"}, pause=0.16),
            _beat("town_square", "pull_out", "run_stop", "gw", ["scared_side_glance", "wide_eyed_shock"], "tense", "whoosh",
                  "I sprinted onto the square with FIVE words left—and froze.",
                  props=["signboard_0"], num_gw="5", num_color="red", pause=0.18),
            _beat("town_square", "wide_establish", "freeze_pose", "neighbor", ["wide_eyed_shock", "blink_closed"], "tense", "gasp",
                  "Every neighbor stood frozen and mute beneath the clock tower.",
                  props=["signboard_0"], num_gw="5", num_other={"neighbor": "0"}, pause=0.16),
            _beat("town_square", "low_angle_hero", "point_up", "mayor", ["wide_eyed_shock", "angry_furrowed"], "reveal", "bass_drop",
                  "Up on stage stood the Mayor clutching a gleaming golden mic!",
                  props=["golden_mic"], num_gw="5", num_other={"mayor": "4,892"}, pause=0.18),
            _beat("town_square", "dutch_hook", "lean_in", "mayor", ["angry_furrowed", "smirk"], "reveal", "alarm",
                  "Four thousand words floated over his top hat?! How?!",
                  props=["golden_mic"], num_gw="4", num_other={"mayor": "4,940"}, pause=0.16),
            _beat("town_square", "prop_insert", "beam_steal", "mayor", ["smirk", "happy_grin"], "reveal", "spark",
                  "LOOK! Glowing blue beams drained citizens' words straight into his mic!",
                  props=["golden_mic", "beam_stream"], num_gw="4", num_other={"mayor": "4,999"}, pause=0.18),
            _beat("town_square", "crash_zoom", "talk_fast", "mayor", ["smirk", "angry_furrowed"], "panic", "whoosh",
                  "'Keep talking, fools! Soon I'll steal every voice in town!' he laughed.",
                  props=["golden_mic"], num_gw="4", num_other={"mayor": "5,000"}, pause=0.18),
            _beat("town_square", "chase_follow", "sprint_forward", "gw", ["angry_furrowed", "panicked_scream"], "chase", "footsteps",
                  "Not on my watch! I vaulted the fence and raced up the steps!",
                  props=["wall_socket_cord"], num_gw="4", num_color="red", pause=0.16),
            _beat("town_square", "push_in", "lean_in", "gw", ["angry_furrowed", "wide_eyed_shock"], "chase", "gasp",
                  "Behind the clock tower pillar, I spotted a thick black power cord!",
                  props=["wall_socket_cord", "golden_mic"], num_gw="3", num_color="red", pause=0.16),
            _beat("town_square", "prop_insert", "point_prop", "gw", ["wide_eyed_shock", "angry_furrowed"], "reveal", "click",
                  "His stolen mic rig ran off one plug inside the wall socket!",
                  props=["wall_socket_cord", "golden_mic"], num_gw="3", num_color="red", pause=0.16),
            _beat("town_square", "over_shoulder", "grab_plug", "gw", ["angry_furrowed", "talking_open"], "chase", "whoosh",
                  "With TWO words left, I grabbed the heavy plastic plug!",
                  props=["wall_socket_cord"], num_gw="2", num_color="red", pause=0.16),
            _beat("town_square", "prop_insert", "pull_plug", "gw", ["angry_furrowed", "smirk"], "triumph", "unplug",
                  "And I unplugged the cord from the wall with all my strength!",
                  props=["wall_socket_cord"], num_gw="1", num_color="orange", pause=0.22),
            _beat("town_square", "crash_zoom", "yank", "gw", ["smirk", "happy_grin"], "triumph", "spark",
                  "SNAP! Electric sparks blasted out as the cable dropped dead!",
                  props=["wall_socket_cord"], num_gw="1", num_color="orange", pause=0.18),
            _beat("town_square", "whip_pan", "panic_hands", "mayor", ["panicked_scream", "wide_eyed_shock"], "triumph", "bass_drop",
                  "ZAP! The Mayor's stolen counter crashed straight back to ZERO!",
                  props=["golden_mic"], num_gw="1", num_other={"mayor": "0"}, pause=0.18),
            _beat("town_square", "wide_establish", "cheer", "liam", ["happy_grin", "smirk"], "triumph", "bell",
                  "Bells rang as everybody's stolen one hundred words snapped back!",
                  props=["signboard_100"], num_gw="1", num_other={"liam": "100"}, pause=0.18),
            _beat("town_square", "orbit_left", "wave", "liam", ["happy_grin", "neutral"], "triumph", "pop",
                  "Liam cheered while the mute Mayor dropped his broken mic.",
                  props=["golden_mic"], num_gw="1", num_other={"mayor": "0", "liam": "100"}, pause=0.18),
            _beat("kitchen", "push_in", "nod", "mom", ["happy_grin", "neutral"], "happy", "whoosh",
                  "Back at dinner, Mom set warm pie beside my plate.",
                  props=["food_plate", "alarm_clock"], num_gw="1", num_other={"mom": "92"}, pause=0.16),
            _beat("kitchen", "over_shoulder", "idle_look", "mom", ["happy_grin", "scared_side_glance"], "curious", "clock_tick",
                  "'Sweetie,' she smiled, 'did you finish your math homework today?'",
                  props=["food_plate"], num_gw="1", num_other={"mom": "83"}, pause=0.18),
            _beat("kitchen", "freeze_frame", "point_up", "gw", ["smirk", "happy_grin"], "triumph", "click",
                  "I pointed straight up at my ONE remaining glowing word...",
                  props=["signboard_1"], num_gw="1", num_color="cyan", pause=0.18),
            _beat("kitchen", "crash_zoom", "shrug", "gw", ["smirk", "happy_grin"], "triumph", "pop_ding",
                  "Grinned, spent it loud: 'Nope!' And locked my mouth shut!",
                  props=["lock_jaw_chip", "signboard_0"], num_gw="0", num_color="cyan", pause=0.70),
        ],
    },
    {
        "premise_id": "spaceship_alien_friend",
        "universe": "sci_fi_spaceship",
        "environment_type": "spaceship_bridge",
        "title": "Trapped On A Broken Spaceship With An Alien Best Friend #Shorts",
        "hook": "Five kids woke up trapped on a drifting spaceship—and my new best friend had green antennae.",
        "theme": "alien_spaceship_escape",
        "twist": "The ship's autopilot wasn't rescuing us—an evil robot captain locked the bridge until Zorp unplugged its core cord.",
        "cast": [
            {"id": "zorp", "preset": "alien", "label": "Zorp"},
            {"id": "liam", "preset": "best_friend_boy", "label": "Liam"},
            {"id": "maya", "preset": "best_friend_girl", "label": "Maya"},
            {"id": "captain_bot", "preset": "robot", "label": "Auto-Captain"},
        ],
        "shots": [
            _beat("spaceship_bridge", "dutch_hook", "wide_eyed", "gw", ["neutral", "wide_eyed_shock"], "tense", "alarm",
                  "Five kids woke up locked inside a spinning spaceship light-years from Earth.",
                  props=["spaceship_console"], num_gw="O2: 4%", num_color="red", pause=0.22),
            _beat("spaceship_bridge", "whip_pan", "wave", "zorp", ["happy_grin", "wide_eyed_shock"], "curious", "pop",
                  "Worse? Seat four held Zorp—an alien kid with glowing green antennae!",
                  props=["spaceship_console"], num_gw="O2: 4%", num_other={"zorp": "ALIEN"}, pause=0.24),
            _beat("spaceship_bridge", "prop_insert", "press_button", "gw", ["scared_side_glance", "panicked_scream"], "panic", "click",
                  "SLAM! Red warning lights flashed while I hammered the console button!",
                  props=["red_button", "spaceship_console"], pause=0.24),
            _beat("spaceship_bridge", "low_angle_hero", "point_up", "captain_bot", ["angry_furrowed", "smirk"], "reveal", "bass_drop",
                  "A giant armored Robot Captain blocked the airlock with a humming laser blaster!",
                  props=["laser_blaster", "door"], num_other={"captain_bot": "LOCKED"}, pause=0.25),
            _beat("spaceship_bridge", "over_shoulder", "lean_in", "zorp", ["talking_open", "smirk"], "curious", "whoosh",
                  "'Don't press the button!' Zorp hissed, pointing under the radar desk.",
                  props=["wall_socket_cord", "spaceship_console"], pause=0.22),
            _beat("spaceship_bridge", "prop_insert", "pull_plug", "gw", ["angry_furrowed", "happy_grin"], "chase", "unplug",
                  "We lunged under the panel and unplugged the autopilot core cord straight out!",
                  props=["wall_socket_cord"], pause=0.26),
            _beat("spaceship_bridge", "crash_zoom", "pull_lever", "zorp", ["happy_grin", "smirk"], "triumph", "laser",
                  "Zorp slammed the hyperdrive lever forward—and the Robot Captain folded shut!",
                  props=["lever", "door"], pause=0.25),
            _beat("spaceship_bridge", "wide_establish", "cheer", "gw", ["happy_grin", "smirk"], "triumph", "bell",
                  "The cockpit stars streaked bright blue as all five kids cheered toward Earth!",
                  props=["spaceship_console"], pause=0.26),
            _beat("spaceship_bridge", "crash_zoom", "shrug", "gw", ["smirk", "happy_grin"], "triumph", "pop_ding",
                  "Best part? Zorp still rides my school bus wearing sunglasses to hide his eyes.",
                  props=["red_button"], pause=0.95),
        ],
    },
    {
        "premise_id": "shrink_school_lies",
        "universe": "shrinking_school",
        "environment_type": "shrink_school",
        "title": "Every Lie In This School Shrinks You 1 Inch #Shorts",
        "hook": "At this weird middle school, every single lie you tell shrinks your body down by one full inch.",
        "theme": "shrinking_ruler_school",
        "twist": "The Principal shrinks troublemakers tiny so they fall through the floor vent—until Greyish-wolf reverses the dial.",
        "cast": [
            {"id": "liam", "preset": "best_friend_boy", "label": "Liam"},
            {"id": "maya", "preset": "best_friend_girl", "label": "Maya"},
            {"id": "teacher", "preset": "teacher", "label": "Teacher"},
            {"id": "mayor", "preset": "mayor", "label": "Principal"},
        ],
        "shots": [
            _beat("shrink_school", "dutch_hook", "point_up", "gw", ["neutral", "wide_eyed_shock"], "curious", "bass_drop",
                  "In this school, every lie you tell shrinks you down one whole inch.",
                  props=["giant_ruler"], num_gw="5'4\"", num_color="cyan", pause=0.22),
            _beat("shrink_school", "prop_insert", "recoil", "liam", ["scared_side_glance", "panicked_scream"], "panic", "shrink",
                  "Liam lied about finishing his math sheet—and POOF! He dropped knee-high!",
                  props=["giant_ruler", "chalkboard_quiz"], scale_override={"liam": 0.48}, num_other={"liam": "2'1\""}, pause=0.26),
            _beat("shrink_school", "over_shoulder", "lean_in", "maya", ["wide_eyed_shock", "angry_furrowed"], "tense", "gasp",
                  "Every book looked ten feet tall while tiny Maya pointed at the stage!",
                  props=["phone"], scale_override={"liam": 0.48, "maya": 0.65}, pause=0.24),
            _beat("shrink_school", "low_angle_hero", "point_up", "mayor", ["smirk", "angry_furrowed"], "reveal", "alarm",
                  "The Principal stood by a glowing giant lever resetting kids' heights back to normal!",
                  props=["lever", "giant_ruler"], pause=0.26),
            _beat("shrink_school", "chase_follow", "sprint_forward", "gw", ["angry_furrowed", "panicked_scream"], "chase", "footsteps",
                  "I scaled the chalk ledge, sprinted past his desk, and leaped at the lever!",
                  props=["lever"], pause=0.24),
            _beat("shrink_school", "prop_insert", "pull_lever", "gw", ["angry_furrowed", "happy_grin"], "triumph", "unplug",
                  "CLICK! I yanked the size dial back to FULL—and unplugged his shrink beacon!",
                  props=["lever", "wall_socket_cord"], pause=0.28),
            _beat("shrink_school", "wide_establish", "cheer", "liam", ["happy_grin", "smirk"], "triumph", "bell",
                  "POP! Liam shot right back to full height while the Principal shrunk to ant-size!",
                  props=["giant_ruler"], scale_override={"mayor": 0.35}, num_other={"liam": "5'5\""}, pause=0.26),
            _beat("shrink_school", "crash_zoom", "shrug", "gw", ["smirk", "happy_grin"], "triumph", "pop_ding",
                  "Guess nobody's sneaking lies past my ruler anytime soon.",
                  props=["giant_ruler"], num_gw="5'6\"", num_color="green", pause=0.95),
        ],
    },
    {
        "premise_id": "underwater_lab_whisper",
        "universe": "deep_sea_lab",
        "environment_type": "underwater_lab",
        "title": "If Anyone Whispers Here, The Ocean Door Opens #Shorts",
        "hook": "Five hundred feet under the ocean, the lab airlock cracks open the second someone makes a sound.",
        "theme": "underwater_silence",
        "twist": "A rogue sonar bot was pinging echoes on purpose until Greyish-wolf yanked its sonar cable.",
        "cast": [
            {"id": "maya", "preset": "best_friend_girl", "label": "Maya"},
            {"id": "liam", "preset": "best_friend_boy", "label": "Liam"},
            {"id": "sonar_bot", "preset": "robot", "label": "Sonar-Bot"},
        ],
        "shots": [
            _beat("underwater_lab", "dutch_hook", "idle_look", "gw", ["scared_side_glance", "wide_eyed_shock"], "tense", "bass_drop",
                  "Down inside the deep sea lab, one single whisper unlocks the glass airlock!",
                  props=["door", "spaceship_console"], num_gw="500m", num_color="cyan", pause=0.24),
            _beat("underwater_lab", "prop_insert", "press_button", "sonar_bot", ["angry_furrowed", "smirk"], "panic", "alarm",
                  "Suddenly Sonar-Bot beamed bright red echoes right at the pressure hatch!",
                  props=["red_button", "door"], num_other={"sonar_bot": "PING"}, pause=0.24),
            _beat("underwater_lab", "prop_insert", "pull_plug", "gw", ["angry_furrowed", "happy_grin"], "triumph", "unplug",
                  "I lunged across the wet deck and unplugged its glowing power cord out of the console!",
                  props=["wall_socket_cord"], pause=0.28),
            _beat("underwater_lab", "wide_establish", "cheer", "maya", ["happy_grin", "smirk"], "triumph", "bell",
                  "The steel hatch sealed shut tight and bright blue fish swam peacefully past the glass!",
                  props=["door"], pause=0.25),
            _beat("underwater_lab", "crash_zoom", "shrug", "gw", ["smirk", "happy_grin"], "triumph", "pop_ding",
                  "Turns out silent teamwork beats loud robots five hundred meters down.",
                  props=["food_plate"], pause=0.95),
        ],
    },
    {
        "premise_id": "haunted_theme_park",
        "universe": "haunted_carnival",
        "environment_type": "haunted_park",
        "title": "Locked Inside A Haunted Roblox Theme Park After Midnight #Shorts",
        "hook": "After midnight, every rollercoaster puppet in this haunted park wakes up and locks the exit gate.",
        "theme": "haunted_park_escape",
        "twist": "The ticket phantom ran the ride loop off a wall generator behind the booth.",
        "cast": [
            {"id": "phantom", "preset": "ghost", "label": "Ticket Phantom"},
            {"id": "liam", "preset": "best_friend_boy", "label": "Liam"},
            {"id": "maya", "preset": "best_friend_girl", "label": "Maya"},
        ],
        "shots": [
            _beat("haunted_park", "dutch_hook", "recoil", "gw", ["wide_eyed_shock", "scared_side_glance"], "tense", "bass_drop",
                  "At midnight, the haunted carnival gate locked behind us—and the Ferris wheel spun backwards!",
                  props=["signboard_100", "vehicle"], pause=0.24),
            _beat("haunted_park", "whip_pan", "panic_hands", "phantom", ["angry_furrowed", "panicked_scream"], "panic", "gasp",
                  "A glowing Ticket Phantom floated out of the booth guarding the coaster brake lever!",
                  props=["lever", "door"], pause=0.24),
            _beat("haunted_park", "prop_insert", "pull_plug", "gw", ["angry_furrowed", "smirk"], "triumph", "unplug",
                  "I ducked behind the bumper cars and yanked the carnival neon plug out of the wall!",
                  props=["wall_socket_cord"], pause=0.28),
            _beat("haunted_park", "wide_establish", "cheer", "liam", ["happy_grin", "smirk"], "triumph", "bell",
                  "The exit gate clicked open cleanly as morning light flooded the carnival!",
                  props=["door"], pause=0.25),
            _beat("haunted_park", "crash_zoom", "shrug", "gw", ["smirk", "happy_grin"], "triumph", "pop_ding",
                  "Note to self: ride rollercoasters before noon next weekend.",
                  props=["vehicle"], pause=0.95),
        ],
    },
    {
        "premise_id": "gravity_flipped_city",
        "universe": "sideways_gravity_city",
        "environment_type": "gravity_city",
        "title": "Gravity Flips Sideways Every 10 Seconds Here #Shorts",
        "hook": "In Skyblock City, an alarm bell rings every ten seconds—and gravity flips everything sideways.",
        "theme": "gravity_flip_city",
        "twist": "A rooftop drone antenna caused the flips so hover-cars floated up.",
        "cast": [
            {"id": "liam", "preset": "best_friend_boy", "label": "Liam"},
            {"id": "maya", "preset": "best_friend_girl", "label": "Maya"},
            {"id": "mech_bot", "preset": "robot", "label": "Drone-Boss"},
        ],
        "shots": [
            _beat("gravity_city", "dutch_hook", "jump_float", "gw", ["wide_eyed_shock", "panicked_scream"], "panic", "bass_drop",
                  "Every ten seconds in this floating city, gravity tilts sideways and lifts cars off the road!",
                  props=["vehicle"], pause=0.24),
            _beat("gravity_city", "prop_insert", "press_button", "mech_bot", ["smirk", "angry_furrowed"], "reveal", "alarm",
                  "High on the neon tower, Drone-Boss punched a glowing gravity inversion switch!",
                  props=["red_button", "laser_blaster"], pause=0.24),
            _beat("gravity_city", "prop_insert", "pull_plug", "gw", ["angry_furrowed", "happy_grin"], "triumph", "unplug",
                  "I leaped off the hover-car hood and pulled the antenna plug clean out of its socket!",
                  props=["wall_socket_cord", "vehicle"], pause=0.28),
            _beat("gravity_city", "crash_zoom", "shrug", "gw", ["smirk", "happy_grin"], "triumph", "pop_ding",
                  "Every car landed safely—and I caught my falling pizza mid-air!",
                  props=["food_plate"], pause=0.95),
        ],
    },
    {
        "premise_id": "billionaire_bunker",
        "universe": "laser_vault_bunker",
        "environment_type": "billionaire_bunker",
        "title": "Locked In A Billionaire Bunker With 100 Laser Traps #Shorts",
        "hook": "We got locked inside a billionaire's underground gold vault guarded by laser bots.",
        "theme": "vault_escape_heist",
        "twist": "Every laser grid powers down when you pull the main vault breaker plug.",
        "cast": [
            {"id": "liam", "preset": "best_friend_boy", "label": "Liam"},
            {"id": "guard_bot", "preset": "robot", "label": "Vault-Bot"},
        ],
        "shots": [
            _beat("billionaire_bunker", "dutch_hook", "recoil", "gw", ["wide_eyed_shock", "scared_side_glance"], "tense", "laser",
                  "Steel vault doors slammed behind us—trapped in a bunker packed with gold and red lasers!",
                  props=["door", "treasure_gold"], pause=0.24),
            _beat("billionaire_bunker", "whip_pan", "panic_hands", "guard_bot", ["angry_furrowed", "smirk"], "panic", "alarm",
                  "Vault-Bot spun around aiming a bright blaster straight toward Liam!",
                  props=["laser_blaster"], pause=0.24),
            _beat("billionaire_bunker", "prop_insert", "pull_plug", "gw", ["angry_furrowed", "happy_grin"], "triumph", "unplug",
                  "I dove beneath the beams and yanked the bunker breaker cord straight out of the wall!",
                  props=["wall_socket_cord", "beam_stream", "treasure_gold"], pause=0.28),
            _beat("billionaire_bunker", "crash_zoom", "shrug", "gw", ["smirk", "happy_grin"], "triumph", "pop_ding",
                  "Lasers shut off instantly—and yes, I grabbed one gold donut for the bus ride.",
                  props=["food_plate", "door"], pause=0.95),
        ],
    },
]

# Dynamic universe combinations so Episode 8+ generates endless wild universes!
DYNAMIC_UNIVERSES = [
    ("spaceship_bridge", "alien", "Zorp", "Zero-Gravity Food Fight In Orbit",
     "zero gravity turns floating pizza slices into high-speed comets inside the cockpit",
     ["spaceship_console", "food_plate", "red_button", "wall_socket_cord", "door"]),
    ("shrink_school", "monster", "Chompy", "Microscopic Locker Maze",
     "touching any overdue library book shrinks students to the size of a paperclip",
     ["giant_ruler", "door", "lever", "phone", "wall_socket_cord"]),
    ("underwater_lab", "robot", "Bubble-Bot", "Deep-Sea Bubble Shield",
     "the oxygen dome only stays inflated when everybody tells the truth underwater",
     ["door", "red_button", "lever", "wall_socket_cord", "spaceship_console"]),
    ("haunted_park", "ghost", "Spooky-Sam", "Midnight Rollercoaster Loop",
     "the carnival rollercoaster won't brake until you beat the phantom's arcade button",
     ["vehicle", "red_button", "lever", "wall_socket_cord", "door"]),
    ("gravity_city", "alien", "Nova", "Upside-Down Rooftop Race",
     "your sneakers stick to clouds and cars hover above crosswalks across downtown",
     ["vehicle", "laser_blaster", "red_button", "wall_socket_cord", "food_plate"]),
    ("billionaire_bunker", "robot", "Gold-Bot", "Diamond Laser Puzzle Vault",
     "every vault keypad swaps digits until you pull the hidden breaker cord",
     ["treasure_gold", "laser_blaster", "door", "wall_socket_cord", "red_button"]),
]


def _sync_beat_visuals(sh: dict[str, Any]):
    """Ensure split shot props & actions stay aligned 1:1 with spoken keywords for strict QA."""
    txt = str(sh.get("text", "")).lower()
    props = list(sh.get("custom_props") or [])
    env = str(sh.get("environment_type") or sh.get("set") or "")

    keyword_props: list[tuple[str, str]] = [
        (r"\b(?:unplug|unplugged|plug|cord|socket|outlet|cable)\b", "wall_socket_cord"),
        (r"\b(?:mic|microphone|beam|beams)\b", "beam_stream"),
        (r"\b(?:ruler|shrink|inch)\b", "giant_ruler"),
        (r"\b(?:lever|dial)\b", "lever"),
        (r"\b(?:button|switch)\b", "spaceship_console" if "spaceship" in env else "red_button"),
        (r"\b(?:door|doors|airlock|hatch)\b", "door"),
        (r"\b(?:phone|trivia|riddles)\b", "phone"),
        (r"\b(?:laser|blaster)\b", "laser_blaster"),
        (r"\b(?:alarm clock)\b", "alarm_clock"),
        (r"\b(?:toast|plate|pie|pizza|breakfast)\b", "food_plate"),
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
    """Split a long multi-clause beat into two rapid Gneef-paced camera cuts without adding words."""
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
    s1["pause"] = round(min(0.14, float(sh.get("pause", 0.20))), 2)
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


def _expand_short_story_if_needed(story: dict[str, Any], min_shots: int = 32) -> dict[str, Any]:
    """Ensure every story has brisk 1.5-2.5s pacing & 95-110s word volume (~240-310 words)."""
    # Expand compact non-ep1 stories by enriching beats cleanly if under 210 words
    words = sum(len(s["text"].split()) for s in story["shots"])
    if words < 210:
        env = story.get("environment_type", "town_square")
        cast_ids = [c["id"] for c in story.get("cast", [])]
        helper = next((cid for cid in cast_ids if cid != "gw"), "liam")
        boss = cast_ids[-1] if cast_ids else helper

        pre_beats = [
            _beat(env, "wide_establish", "walk_in", helper, ["wide_eyed_shock", "scared_side_glance"], "tense", "whoosh",
                  f"At first nobody believed the warning alarm echoing across the whole sector.",
                  props=story["shots"][0].get("custom_props", [])[:1], pause=0.20),
            _beat(env, "push_in", "point_up", "gw", ["scared_side_glance", "talking_open"], "curious", "clock_tick",
                  f"Look! I pointed up at the glowing countdown timer ticking down fast.",
                  props=["signboard_sec60"], num_gw="60", num_color="orange", pause=0.20),
            _beat(env, "over_shoulder", "recoil", helper, ["panicked_scream", "scared_side_glance"], "panic", "gasp",
                  f"{helper.title()} pulled out a buzzing phone showing the entire sector map turning red!",
                  props=["phone"], pause=0.22),
            _beat(env, "prop_insert", "idle_look", boss, ["angry_furrowed", "smirk"], "tense", "click",
                  f"Every metal hatch bolted shut one by one as metallic locks clicked into place.",
                  props=["door"], pause=0.22),
        ]
        mid_beats = [
            _beat(env, "whip_pan", "talk_fast", "gw", ["angry_furrowed", "panicked_scream"], "chase", "footsteps",
                  f"Wait! There had to be an emergency override hidden right below the main panel!",
                  props=["spaceship_console" if "spaceship" in env else "lever"], pause=0.20),
            _beat(env, "chase_follow", "sprint_forward", "gw", ["angry_furrowed", "talking_open"], "chase", "footsteps",
                  f"I vaulted past {helper.title()} and skidded across the floor straight toward the breaker wall!",
                  props=["wall_socket_cord"], pause=0.20),
            _beat(env, "over_shoulder", "grab_prop", boss, ["wide_eyed_shock", "angry_furrowed"], "panic", "laser",
                  f"{boss.replace('_', ' ').title()} spun around trying to block my path at the very last second!",
                  props=["laser_blaster" if "bunker" in env or "space" in env else "red_button"], pause=0.20),
            _beat(env, "dutch_hook", "recoil", "gw", ["wide_eyed_shock", "smirk"], "reveal", "whoosh",
                  f"Ducking right underneath, my hand locked onto the chunky lever handle and jammed socket!",
                  props=["lever", "wall_socket_cord"], pause=0.22),
        ]
        out_beats = [
            _beat(env, "orbit_left", "wave", helper, ["happy_grin", "neutral"], "triumph", "pop",
                  f"High-fives erupted across the room as alarms faded back to normal calm.",
                  props=["food_plate"], pause=0.22),
            _beat(env, "push_in", "nod", "gw", ["happy_grin", "smirk"], "happy", "pop",
                  f"Honestly, my goggles barely stayed on my head through that crazy rescue.",
                  props=["signboard_safe"], num_gw="SAFE", num_color="green", pause=0.22),
        ]
        base = story["shots"]
        combined = base[:2] + pre_beats + base[2:max(3, len(base) - 2)] + mid_beats + base[max(3, len(base) - 2):max(4, len(base) - 1)] + out_beats + base[-1:]
        story["shots"] = combined

    # Enforce Gneef >=min_shots cut pacing by splitting multi-clause shots cleanly when needed
    for min_w in (10, 8):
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


def _try_llm_story(
    ep_num: int,
    used_titles: list[str],
    used_premises: list[str],
    lessons: dict[str, Any] | None = None,
) -> dict[str, Any] | None:
    """Optional Gemini/OpenAI story director outputting structured Gneef-level scene JSON."""
    gemini_key = os.environ.get("GEMINI_API_KEY", "").strip()
    openai_key = os.environ.get("OPENAI_API_KEY", "").strip()
    if not gemini_key and not openai_key:
        return None

    lessons = lessons or {}
    hook_dir = lessons.get("hook_directives") or {}
    max_hook_words = int(hook_dir.get("max_hook_words", 14))
    winning = lessons.get("winning_tropes") or []
    avoid = lessons.get("avoid_tropes") or []
    pref_envs = lessons.get("preferred_environments") or []
    avoid_envs = lessons.get("avoid_environments") or []
    learned_block = ""
    if lessons:
        learned_block = (
            "\nCRITICAL SELF-LEARNED FEEDBACK FROM PAST EPISODES (MUST OBEY):\n"
            f"- Hook Rule: Frame 0 MUST use camera_move='dutch_hook' with <= {max_hook_words} spoken words stating the crazy rule + immediate stakes!\n"
            f"- Preferred high-retention universes: {pref_envs[:6]}\n"
            f"- Underperforming universes to avoid repeating back-to-back: {avoid_envs[:4]}\n"
            f"- Winning tropes to double down on: {winning[:4]}\n"
            f"- Mistakes/drop-off traps to NEVER repeat: {avoid[:5]}\n"
        )

    prompt = (
        f"Write Episode #{ep_num} for viral 60 FPS Roblox 3D Shorts channel 'Greyish-wolf' (@dreamworldstales).\n"
        f"NEVER repeat these past titles or premises:\nTitles: {used_titles[-40:]}\nPremises: {used_premises[-40:]}\n"
        f"{learned_block}\n"
        "Strict rules:\n"
        "1. Wild high-concept first-person Roblox universe narrated by Greyish-wolf (~240-310 words across 32-44 ultra-snappy 1.5-2.5s shots).\n"
        "2. Can star both human cast AND non-human characters ('alien', 'robot', 'ghost', 'monster').\n"
        "3. Pick ONE unique environment_type from: " + ", ".join(sorted(VALID_ENVIRONMENTS)) + ".\n"
        "4. Include physical custom_props per shot from: wall_socket_cord, red_button, lever, door, phone, laser_blaster, food_plate, vehicle, chalkboard_toast, alarm_clock, golden_mic, beam_stream, spaceship_console, giant_ruler, treasure_gold.\n"
        "5. Output STRICT JSON with title, premise_id, hook, theme, twist, environment_type, cast ([{id,preset,label}]), shots ([{environment_type,camera_move,mood,sfx,focus,gw_action,gw_expr,custom_props,exact_character_action,pause,text}])."
    )

    try:
        import urllib.request

        if gemini_key:
            url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash:generateContent?key={gemini_key}"
            body = json.dumps({
                "contents": [{"parts": [{"text": prompt}]}],
                "generationConfig": {"responseMimeType": "application/json", "temperature": 0.95},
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
                "temperature": 0.95,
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
        if not (20 <= len(shots) <= 52):
            return None
        words = sum(len(s.get("text", "").split()) for s in shots)
        if not (190 <= words <= 340):
            return None
        env_default = parsed.get("environment_type", "spaceship_bridge")
        if env_default not in VALID_ENVIRONMENTS:
            env_default = "spaceship_bridge"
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
            s["custom_props"] = list(s.get("custom_props") or [])
            if not isinstance(s.get("exact_character_action"), dict):
                s["exact_character_action"] = {
                    "actor": "gw",
                    "action": s.get("gw_action", "idle_look"),
                    "target_prop": s["custom_props"][0] if s["custom_props"] else None,
                    "freeze": cm == "freeze_frame",
                    "two_handed": s.get("gw_action") in ("pull_plug", "grab_plug", "yank", "grab_prop"),
                }
            s["pause"] = float(max(0.18, min(1.0, float(s.get("pause", 0.24)))))
        return parsed
    except Exception as exc:
        print(f"[story_generator] LLM fallback to curated/procedural engine ({exc})")
        return None


def _build_dynamic_story(
    ep_num: int,
    used_ids: set[str],
    recent_envs: list[str] | None = None,
    lessons: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Generate endless unique high-concept Roblox universe plots guided by LEARNED_LESSONS.md."""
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
        # Preserve deterministic variety across episodes
        scored.append((score, -((idx - ep_num) % len(DYNAMIC_UNIVERSES)), item))
    scored.sort(key=lambda t: (t[0], t[1]), reverse=True)
    env, companion_preset, companion_name, base_title, rule_desc, props = scored[0][2]
    pid = f"{env}_v{ep_num}"
    while pid in used_ids:
        pid = f"{pid}_x"
    friend = rng.choice(["Liam", "Noah", "Owen", "Ethan"])
    girl = rng.choice(["Maya", "Chloe", "Zoe", "Lily"])
    villain = "mayor" if env in ("shrink_school", "gravity_city") else "boss_bot"
    villain_preset = "mayor" if villain == "mayor" else "robot"

    max_hw = int((lessons.get("hook_directives") or {}).get("max_hook_words", 14))
    hook_words = f"In this Roblox world, {rule_desc}!".split()
    hook_line = " ".join(hook_words[:max_hw])
    if not hook_line.endswith(("!", "?")):
        hook_line += "!"

    story = {
        "premise_id": pid,
        "universe": env,
        "environment_type": env,
        "title": f"{base_title} (Ep #{ep_num}) #Shorts",
        "hook": hook_line,
        "theme": f"{env}_adventure",
        "twist": f"{villain.replace('_', ' ').title()} rigged the sector breaker until Greyish-wolf unplugged it from the wall.",
        "cast": [
            {"id": "companion", "preset": companion_preset, "label": companion_name},
            {"id": "liam", "preset": "best_friend_boy", "label": friend},
            {"id": "maya", "preset": "best_friend_girl", "label": girl},
            {"id": villain, "preset": villain_preset, "label": villain.replace("_", " ").title()},
        ],
        "shots": [
            _beat(env, "dutch_hook", "point_up", "gw", ["neutral", "wide_eyed_shock"], "curious", "bass_drop",
                  hook_line, props=[props[0]], num_gw=f"#{ep_num}", pause=0.18),
            _beat(env, "whip_pan", "wave", "companion", ["happy_grin", "wide_eyed_shock"], "curious", "pop",
                  f"Even wilder? My partner in here was {companion_name}, ready for trouble!", props=[props[1]], pause=0.20),
            _beat(env, "prop_insert", "press_button", "gw", ["scared_side_glance", "panicked_scream"], "panic", "alarm",
                  f"Suddenly alarms blared red as {villain.replace('_', ' ')} smashed the lock switch!", props=["red_button", "door"], pause=0.22),
            _beat(env, "prop_insert", "pull_plug", "gw", ["angry_furrowed", "happy_grin"], "triumph", "unplug",
                  f"I lunged behind the panel and unplugged the main power cord straight out of the wall!", props=["wall_socket_cord"], pause=0.26),
            _beat(env, "wide_establish", "cheer", "companion", ["happy_grin", "smirk"], "triumph", "bell",
                  f"Cheers exploded everywhere as {friend}, {girl}, and {companion_name} escaped cleanly!", props=["door"], pause=0.22),
            _beat(env, "crash_zoom", "shrug", "gw", ["smirk", "happy_grin"], "triumph", "pop_ding",
                  f"Until tomorrow's crazy world loads up, keep your goggles strapped tight!", props=[props[-1]], pause=0.80),
        ],
    }
    return _expand_short_story_if_needed(story)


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
) -> dict[str, Any]:
    """Attach the clean Backrooms Crab Rave gag on ~28.6% of episodes when ending connects naturally."""
    env = str(story.get("environment_type") or "kitchen")
    shots = list(story.get("shots") or [])
    combined_txt = (
        f"{story.get('hook', '')} {story.get('twist', '')} "
        + " ".join(str(s.get("text", "")) for s in shots)
    ).lower()
    keyword_fit = bool(
        re.search(
            r"\b(?:glitch|glitched|dream|hallucination|trapdoor|portal|party|dance|rave|weird room|void|warp|illusion|nightmare)\b",
            combined_txt,
        )
    )
    naturally_connected = (env in SURREAL_GAG_ENVS) or keyword_fit

    if gag_override is False:
        story["end_gag"] = {"enabled": False, "type": None}
        return story

    if gag_override is True:
        should_enable = True
        if not naturally_connected:
            env = "haunted_park"
            naturally_connected = True
    else:
        should_enable = (ep_num >= 5) and ((ep_num % 7) in (0, 5))

    if not (should_enable and naturally_connected and shots):
        story["end_gag"] = {"enabled": False, "type": None}
        return story

    transitions: dict[str, tuple[str, str, str]] = {
        "haunted_park": (
            "trapdoor_into_weird_rooms",
            "Suddenly a yellow trapdoor snapped open beneath my sneakers—dropping me straight through the carnival floor!",
            "Wait why is everything buzzing yellow, and who invited a whole rave down here?!",
        ),
        "gravity_city": (
            "surreal_reality_glitch",
            "One reality glitch flipped the street door sideways straight into an endless buzzing yellow hallway!",
            "Hold on, am I still dreaming or is there literally a weird dance party down there?!",
        ),
        "shrink_school": (
            "trapdoor_into_weird_rooms",
            "My sneakers slipped right through a hidden floor trapdoor into bright yellow office rooms!",
            "Wait a second, why is heavy rave music blasting from around that corner?!",
        ),
        "underwater_lab": (
            "dream_hallucination_trapdoor",
            "Resetting that airlock door glitched the floor open into weird buzzing yellow rooms!",
            "Am I hallucinating from low oxygen or is someone throwing a rave down here?!",
        ),
        "spaceship_bridge": (
            "warp_glitch_hallucination",
            "That hyperdrive glitch dropped me right through an airlock door into endless yellow carpet!",
            "No way this hallucination has guys in yellow suits throwing a rave?!",
        ),
        "billionaire_bunker": (
            "bizarre_dance_party_twist",
            "The vault reset dropped me straight through a trapdoor into buzzing yellow rooms!",
            "Hold everything—why is there a bizarre dance party happening down this hallway?!",
        ),
    }
    reason, line1, line2 = transitions.get(
        env,
        (
            "surreal_glitch_trapdoor",
            "Wait—the exit door glitched wide open into endless buzzing yellow rooms!",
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
            pause=0.14,
        ),
        _beat(
            env,
            "crash_zoom",
            "wide_eyed",
            "gw",
            ["scared_side_glance", "wide_eyed_shock"],
            "panic",
            "bass_drop",
            line2,
            props=["door"],
            pause=0.08,
        ),
    ]
    story["shots"] = (shots[:-1] + cut_beats) if len(shots) >= 4 else (shots + cut_beats)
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

    min_shots = int((lessons.get("pacing_targets") or {}).get("min_shots", 32))
    story = _expand_short_story_if_needed(story, min_shots=min_shots)
    story = maybe_attach_end_gag(ep_num, story, gag_override=gag_override)
    if lessons and (lessons.get("hook_directives") or {}).get("open_on_dutch_hook", True) and story.get("shots"):
        story["shots"][0]["camera_move"] = "dutch_hook"
        story["shots"][0]["cam"] = "dutch_hook"

    # Expand deterministic shot IDs & keep backwards-compatible fields synced
    for idx, sh in enumerate(story["shots"], start=1):
        sh["id"] = f"{idx:02d}"
        env = sh.get("environment_type") or sh.get("set") or story.get("environment_type", "kitchen")
        sh["environment_type"] = env
        sh["set"] = env
        cm = sh.get("camera_move") or sh.get("cam") or "push_in"
        sh["camera_move"] = cm
        sh["cam"] = cm
        sh["custom_props"] = list(sh.get("custom_props") or [])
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
        f"Generated Episode #{ep_num} ({episode.get('environment_type')}): {episode['title']} "
        f"({len(episode['shots'])} shots, {word_count} words) -> {target}"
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
        "environment_type": ep.get("environment_type", "kitchen"),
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
    parser = argparse.ArgumentParser(description="Greyish-wolf Multi-Universe Story Generator")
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
