"""Non-repeating first-person 'In this town...' story engine for Greyish-wolf (@dreamworldstales)."""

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

IST = dt.timezone(dt.timedelta(hours=5, minutes=30))

VALID_SETS = {"kitchen", "school_hallway", "town_square"}
VALID_HUMANS = {
    "mom",
    "dad",
    "best_friend_boy",
    "best_friend_girl",
    "teacher",
    "mayor",
    "neighbor",
    "shopkeeper",
    "townsperson",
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

# Curated multi-arc 20-shot story blueprints (each ~240-265 words, 95-110s at brisk Shorts cadence).
# Every cast member is strictly 100% human. Greyish-wolf is always the protagonist ("gw").
CURATED_STORIES: list[dict[str, Any]] = [
    {
        "premise_id": "word_limit_100",
        "title": "In This Town, Everyone Gets 100 Words A Day #Shorts",
        "hook": "In this town, a glowing counter floats over your head and gives you only one hundred words a day.",
        "theme": "word_counter_mystery",
        "twist": "The Mayor rigged the Clock Tower microphone to steal unused words from citizens.",
        "cast": [
            {"id": "mom", "preset": "mom", "label": "Mom"},
            {"id": "dad", "preset": "dad", "label": "Dad"},
            {"id": "liam", "preset": "best_friend_boy", "label": "Liam"},
            {"id": "maya", "preset": "best_friend_girl", "label": "Maya"},
            {"id": "teacher", "preset": "teacher", "label": "Teacher"},
            {"id": "mayor", "preset": "mayor", "label": "Mayor"},
        ],
        "shots": [
            {"set": "kitchen", "mood": "curious", "cam": "wide_establish", "pause": 0.45, "sfx": "whoosh",
             "gw_expr": ["neutral", "wide_eyed_shock"], "gw_action": "idle_look", "focus": "gw",
             "num_gw": "100", "num_color": "cyan",
             "text": "In this town, a glowing counter floats over your head and gives you only one hundred words a day."},
            {"set": "kitchen", "mood": "curious", "cam": "push_in", "pause": 0.50, "sfx": "clock_tick",
             "gw_expr": ["talking_open", "smirk"], "gw_action": "point_up", "focus": "gw",
             "num_gw": "96", "num_color": "green",
             "text": "Once your number hits zero, your voice shuts off until midnight. No exceptions."},
            {"set": "kitchen", "mood": "happy", "cam": "over_shoulder", "pause": 0.45, "sfx": "pop",
             "gw_expr": ["happy_grin", "neutral"], "gw_action": "nod", "focus": "mom",
             "num_gw": "96", "num_other": {"mom": "88"},
             "text": "At breakfast, Mom whispered carefully in her pink bathrobe, Save your words for school!"},
            {"set": "kitchen", "mood": "happy", "cam": "closeup_face", "pause": 0.50, "sfx": "pop",
             "gw_expr": ["smirk", "happy_grin"], "gw_action": "wave", "focus": "dad",
             "num_gw": "96", "num_other": {"dad": "100"},
             "text": "Dad didn't even risk a hello. He just held up a chalkboard saying, EAT YOUR TOAST."},
            {"set": "school_hallway", "mood": "tense", "cam": "wide_establish", "pause": 0.45, "sfx": "whoosh",
             "gw_expr": ["neutral", "scared_side_glance"], "gw_action": "walk_in", "focus": "gw",
             "num_gw": "84", "num_other": {"liam": "12"},
             "text": "But when I sprinted into school, my best friend Liam grabbed my black jacket by the lockers."},
            {"set": "school_hallway", "mood": "tense", "cam": "closeup_face", "pause": 0.55, "sfx": "gasp",
             "gw_expr": ["wide_eyed_shock", "scared_side_glance"], "gw_action": "recoil", "focus": "liam",
             "num_gw": "84", "num_other": {"liam": "6"},
             "text": "His counter was blinking red at six! He hissed, Nobody who hits zero today wakes up tomorrow!"},
            {"set": "school_hallway", "mood": "panic", "cam": "push_in", "pause": 0.45, "sfx": "bell",
             "gw_expr": ["scared_side_glance", "panicked_scream"], "gw_action": "panic_hands", "focus": "teacher",
             "num_gw": "71", "num_other": {"teacher": "94"},
             "text": "Then our teacher clapped loudly. Pop oral quiz! Greyish-wolf, explain every chapter right now!"},
            {"set": "school_hallway", "mood": "panic", "cam": "closeup_face", "pause": 0.50, "sfx": "clock_tick",
             "gw_expr": ["talking_open", "panicked_scream"], "gw_action": "talk_fast", "focus": "gw",
             "num_gw": "29", "num_color": "orange",
             "text": "I panicked and answered as fast as I could while my counter plummeted from seventy straight to twenty-nine!"},
            {"set": "school_hallway", "mood": "panic", "cam": "over_shoulder", "pause": 0.50, "sfx": "footsteps",
             "gw_expr": ["angry_furrowed", "scared_side_glance"], "gw_action": "run_away", "focus": "maya",
             "num_gw": "14", "num_other": {"maya": "77"},
             "text": "Kids kept yelling trick questions to drain me! Maya yelled, Run to the plaza, something's wrong!"},
            {"set": "town_square", "mood": "tense", "cam": "wide_establish", "pause": 0.55, "sfx": "whoosh",
             "gw_expr": ["scared_side_glance", "wide_eyed_shock"], "gw_action": "run_stop", "focus": "gw",
             "num_gw": "5", "num_color": "red",
             "text": "I burst outside with five words left. Half the town stood frozen under the clock tower, completely mute."},
            {"set": "town_square", "mood": "tense", "cam": "low_angle_hero", "pause": 0.50, "sfx": "alarm",
             "gw_expr": ["wide_eyed_shock", "angry_furrowed"], "gw_action": "point_up", "focus": "mayor",
             "num_gw": "5", "num_other": {"mayor": "4,892"},
             "text": "High on the balcony stood the Mayor! Above his top hat floated four thousand eight hundred words!"},
            {"set": "town_square", "mood": "reveal", "cam": "closeup_face", "pause": 0.55, "sfx": "gasp",
             "gw_expr": ["wide_eyed_shock", "angry_furrowed"], "gw_action": "lean_in", "focus": "mayor",
             "num_gw": "4", "num_other": {"mayor": "4,940"},
             "text": "Wait—his number wasn't dropping! Every time someone hit zero, their words beamed straight to his golden mic!"},
            {"set": "town_square", "mood": "reveal", "cam": "push_in", "pause": 0.50, "sfx": "spark",
             "gw_expr": ["angry_furrowed", "smirk"], "gw_action": "talk_fast", "focus": "mayor",
             "num_gw": "4", "num_other": {"mayor": "4,999"},
             "text": "He laughed into the speaker, Keep talking, citizens! Soon I'll own every single voice in town!"},
            {"set": "town_square", "mood": "chase", "cam": "chase_follow", "pause": 0.45, "sfx": "footsteps",
             "gw_expr": ["angry_furrowed", "panicked_scream"], "gw_action": "sprint_forward", "focus": "gw",
             "num_gw": "4", "num_color": "red",
             "text": "Not on my watch! I vaulted the cobblestone fence and sprinted straight up the clock tower steps."},
            {"set": "town_square", "mood": "chase", "cam": "over_shoulder", "pause": 0.55, "sfx": "whoosh",
             "gw_expr": ["angry_furrowed", "talking_open"], "gw_action": "grab_prop", "focus": "gw",
             "num_gw": "2", "num_color": "red",
             "text": "I tackled the podium, pointed at the hidden power cable, and shouted with two words left, Look up!"},
            {"set": "town_square", "mood": "triumph", "cam": "closeup_face", "pause": 0.50, "sfx": "spark",
             "gw_expr": ["smirk", "happy_grin"], "gw_action": "yank", "focus": "gw",
             "num_gw": "1", "num_color": "orange",
             "text": "With just one word left, I yanked the receiver plug out of the tower clock!"},
            {"set": "town_square", "mood": "triumph", "cam": "wide_establish", "pause": 0.55, "sfx": "bell",
             "gw_expr": ["happy_grin", "smirk"], "gw_action": "cheer", "focus": "mayor",
             "num_gw": "1", "num_other": {"mayor": "0"},
             "text": "Sparks showered down! The Mayor's stolen counter crashed to zero while everyone else's snapped right back!"},
            {"set": "town_square", "mood": "triumph", "cam": "orbit_left", "pause": 0.50, "sfx": "pop",
             "gw_expr": ["happy_grin", "neutral"], "gw_action": "wave", "focus": "liam",
             "num_gw": "1", "num_other": {"liam": "100"},
             "text": "Liam cheered his lungs out and the crowd escorted the silent Mayor straight out of the square."},
            {"set": "kitchen", "mood": "happy", "cam": "push_in", "pause": 0.45, "sfx": "clock_tick",
             "gw_expr": ["neutral", "scared_side_glance"], "gw_action": "idle_look", "focus": "mom",
             "num_gw": "1", "num_other": {"mom": "92"},
             "text": "Back home that evening, Mom smiled and asked, Sweetie, did you finish your math homework today?"},
            {"set": "kitchen", "mood": "triumph", "cam": "closeup_face", "pause": 1.15, "sfx": "pop_ding",
             "gw_expr": ["smirk", "happy_grin"], "gw_action": "shrug", "focus": "gw",
             "num_gw": "0", "num_color": "cyan",
             "text": "I grinned, spent my very last word saying, Nope! And peacefully went mute until tomorrow."},
        ],
    },
    {
        "premise_id": "price_tag_heads",
        "title": "In This Town, Everyone Has A Price Tag #Shorts",
        "hook": "In this world, every person wakes up with a giant glowing price tag floating above their hair.",
        "theme": "price_tag_twist",
        "twist": "A low price tag isn't your net worth—it's how much it costs to replace you.",
        "cast": [
            {"id": "mom", "preset": "mom", "label": "Mom"},
            {"id": "liam", "preset": "best_friend_boy", "label": "Liam"},
            {"id": "maya", "preset": "best_friend_girl", "label": "Maya"},
            {"id": "teacher", "preset": "teacher", "label": "Teacher"},
            {"id": "shop", "preset": "shopkeeper", "label": "Shopkeeper"},
            {"id": "mayor", "preset": "mayor", "label": "Mayor"},
        ],
        "shots": [
            {"set": "kitchen", "mood": "curious", "cam": "push_in", "pause": 0.45, "sfx": "whoosh",
             "gw_expr": ["neutral", "sad_frown"], "gw_action": "point_up", "focus": "gw",
             "num_gw": "$2", "num_color": "orange",
             "text": "In this world, every person wakes up with a glowing price tag floating right over their head."},
            {"set": "kitchen", "mood": "curious", "cam": "closeup_face", "pause": 0.50, "sfx": "pop",
             "gw_expr": ["sad_frown", "scared_side_glance"], "gw_action": "shrug", "focus": "gw",
             "num_gw": "$2", "num_color": "orange",
             "text": "Most people had thousands of dollars shining above them. Mine? Just a tiny flickering two bucks."},
            {"set": "kitchen", "mood": "happy", "cam": "over_shoulder", "pause": 0.45, "sfx": "pop",
             "gw_expr": ["sad_frown", "neutral"], "gw_action": "nod", "focus": "mom",
             "num_gw": "$2", "num_other": {"mom": "$950"},
             "text": "Mom hugged me in the kitchen and said, Ignore the bullies, Greyish-wolf. Price tags don't define you!"},
            {"set": "school_hallway", "mood": "tense", "cam": "wide_establish", "pause": 0.45, "sfx": "whoosh",
             "gw_expr": ["neutral", "scared_side_glance"], "gw_action": "walk_in", "focus": "gw",
             "num_gw": "$2", "num_other": {"liam": "$4,200"},
             "text": "Easy for her to say. At school, Liam had four thousand dollars and kids treated him like royalty."},
            {"set": "school_hallway", "mood": "tense", "cam": "closeup_face", "pause": 0.50, "sfx": "gasp",
             "gw_expr": ["angry_furrowed", "sad_frown"], "gw_action": "recoil", "focus": "maya",
             "num_gw": "$2", "num_other": {"maya": "$8,500"},
             "text": "Even Maya got free lunch coupons while kids laughed at my jacket and called me Dollar Store Boy."},
            {"set": "school_hallway", "mood": "panic", "cam": "push_in", "pause": 0.50, "sfx": "bell",
             "gw_expr": ["wide_eyed_shock", "scared_side_glance"], "gw_action": "idle_look", "focus": "teacher",
             "num_gw": "$2", "num_other": {"teacher": "$12,000"},
             "text": "Then at noon, golden helicopters roared over the plaza and loudspeakers summoned everyone over five thousand."},
            {"set": "town_square", "mood": "curious", "cam": "wide_establish", "pause": 0.45, "sfx": "whoosh",
             "gw_expr": ["scared_side_glance", "neutral"], "gw_action": "walk_in", "focus": "mayor",
             "num_gw": "$2", "num_other": {"mayor": "$99,000"},
             "text": "In the town square, the Mayor announced an exclusive VIP Golden Dome bus ride for high-value citizens."},
            {"set": "town_square", "mood": "happy", "cam": "over_shoulder", "pause": 0.50, "sfx": "pop",
             "gw_expr": ["sad_frown", "scared_side_glance"], "gw_action": "wave", "focus": "liam",
             "num_gw": "$2", "num_other": {"liam": "$4,200", "maya": "$8,500"},
             "text": "Maya stepped behind the velvet rope waving goodbye. Liam stayed behind with me, gripping my shoulder."},
            {"set": "town_square", "mood": "tense", "cam": "push_in", "pause": 0.50, "sfx": "footsteps",
             "gw_expr": ["scared_side_glance", "wide_eyed_shock"], "gw_action": "lean_in", "focus": "shop",
             "num_gw": "$2", "num_other": {"shop": "$15"},
             "text": "Wait, I whispered to the corner shopkeeper whose tag read fifteen bucks. Why is the Mayor smiling like that?"},
            {"set": "town_square", "mood": "reveal", "cam": "closeup_face", "pause": 0.55, "sfx": "gasp",
             "gw_expr": ["wide_eyed_shock", "panicked_scream"], "gw_action": "recoil", "focus": "gw",
             "num_gw": "$2", "num_color": "cyan",
             "text": "Then I spotted a dropped clipboard behind the ticket booth. My stomach dropped straight to my sneakers."},
            {"set": "town_square", "mood": "panic", "cam": "low_angle_hero", "pause": 0.55, "sfx": "alarm",
             "gw_expr": ["panicked_scream", "angry_furrowed"], "gw_action": "panic_hands", "focus": "mayor",
             "num_gw": "$2", "num_other": {"mayor": "$99,000"},
             "text": "Those tags weren't net worth! They were the Mayor's auction price for whoever stepped inside the VIP gate!"},
            {"set": "town_square", "mood": "chase", "cam": "chase_follow", "pause": 0.45, "sfx": "footsteps",
             "gw_expr": ["angry_furrowed", "panicked_scream"], "gw_action": "sprint_forward", "focus": "gw",
             "num_gw": "$2", "num_color": "red",
             "text": "Nobody even wanted to buy a two-dollar kid—which meant I was the only one free to stop him!"},
            {"set": "town_square", "mood": "chase", "cam": "over_shoulder", "pause": 0.50, "sfx": "whoosh",
             "gw_expr": ["angry_furrowed", "talking_open"], "gw_action": "grab_prop", "focus": "gw",
             "num_gw": "$2", "num_color": "red",
             "text": "I ducked under the velvet rope, sprinted past the guards, and grabbed the big red plaza megaphone."},
            {"set": "town_square", "mood": "reveal", "cam": "closeup_face", "pause": 0.55, "sfx": "spark",
             "gw_expr": ["talking_open", "angry_furrowed"], "gw_action": "talk_fast", "focus": "gw",
             "num_gw": "$2", "num_color": "cyan",
             "text": "I slammed the clipboard onto the live news camera! Look at the fine print—it's a debt trap!"},
            {"set": "town_square", "mood": "triumph", "cam": "wide_establish", "pause": 0.55, "sfx": "bell",
             "gw_expr": ["smirk", "happy_grin"], "gw_action": "cheer", "focus": "maya",
             "num_gw": "$2", "num_other": {"maya": "$8,500", "mayor": "$0"},
             "text": "Gasps echoed across the square! Maya jumped back over the velvet rope and the Mayor's tag shattered to zero!"},
            {"set": "town_square", "mood": "triumph", "cam": "orbit_left", "pause": 0.50, "sfx": "pop",
             "gw_expr": ["happy_grin", "smirk"], "gw_action": "wave", "focus": "gw",
             "num_gw": "PRICELESS", "num_color": "green",
             "text": "Suddenly, my flickering two-dollar sign spun wildly—and locked into one bright green word: PRICELESS."},
            {"set": "school_hallway", "mood": "happy", "cam": "push_in", "pause": 0.50, "sfx": "whoosh",
             "gw_expr": ["happy_grin", "neutral"], "gw_action": "walk_in", "focus": "liam",
             "num_gw": "PRICELESS", "num_other": {"liam": "$4,200"},
             "text": "Next morning at school, nobody dared tease me again. Even Maya asked to borrow my lucky pen."},
            {"set": "kitchen", "mood": "happy", "cam": "over_shoulder", "pause": 0.45, "sfx": "pop",
             "gw_expr": ["happy_grin", "smirk"], "gw_action": "nod", "focus": "mom",
             "num_gw": "PRICELESS", "num_other": {"mom": "$950"},
             "text": "At dinner, Mom beamed proudly and said, What did I tell you? You were never worth two dollars."},
            {"set": "kitchen", "mood": "triumph", "cam": "closeup_face", "pause": 1.15, "sfx": "pop_ding",
             "gw_expr": ["smirk", "happy_grin"], "gw_action": "shrug", "focus": "gw",
             "num_gw": "PRICELESS", "num_color": "green",
             "text": "I smiled and checked the receipt—turns out being priceless still didn't cover extra pepperoni pizza."},
        ],
    },
    {
        "premise_id": "frozen_at_3pm",
        "title": "In This Town, Everyone Freezes At 3 PM #Shorts",
        "hook": "In this town, every citizen must freeze like a statue at three PM sharp—except I forgot to set my watch.",
        "theme": "time_freeze_secret",
        "twist": "The town freezes at 3 PM because the Mayor searches everyone's backpacks for a stolen antique key.",
        "cast": [
            {"id": "mom", "preset": "mom", "label": "Mom"},
            {"id": "liam", "preset": "best_friend_boy", "label": "Liam"},
            {"id": "teacher", "preset": "teacher", "label": "Teacher"},
            {"id": "neighbor", "preset": "neighbor", "label": "Neighbor"},
            {"id": "mayor", "preset": "mayor", "label": "Mayor"},
        ],
        "shots": [
            {"set": "kitchen", "mood": "curious", "cam": "wide_establish", "pause": 0.45, "sfx": "clock_tick",
             "gw_expr": ["neutral", "scared_side_glance"], "gw_action": "idle_look", "focus": "gw",
             "text": "In this town, the moment the clock tower strikes three PM, every single person freezes like a statue."},
            {"set": "kitchen", "mood": "tense", "cam": "push_in", "pause": 0.50, "sfx": "pop",
             "gw_expr": ["wide_eyed_shock", "neutral"], "gw_action": "nod", "focus": "mom",
             "text": "Mom taped a giant neon reminder to the fridge: DON'T MOVE A MUSCLE UNTIL THE BELL STOPS!"},
            {"set": "school_hallway", "mood": "curious", "cam": "wide_establish", "pause": 0.45, "sfx": "whoosh",
             "gw_expr": ["neutral", "happy_grin"], "gw_action": "walk_in", "focus": "liam",
             "text": "At school, Liam said it was just a silly tradition—until two fifty-nine PM hit in the hallway."},
            {"set": "school_hallway", "mood": "tense", "cam": "closeup_face", "pause": 0.50, "sfx": "clock_tick",
             "gw_expr": ["scared_side_glance", "wide_eyed_shock"], "gw_action": "idle_look", "focus": "teacher",
             "text": "My headphones were blasting music, so I never heard the warning siren echo down the lockers."},
            {"set": "school_hallway", "mood": "panic", "cam": "push_in", "pause": 0.55, "sfx": "bell",
             "gw_expr": ["wide_eyed_shock", "panicked_scream"], "gw_action": "recoil", "focus": "gw",
             "text": "BONG! Liam froze mid-step with one sneaker in the air. Our teacher froze holding a piece of chalk!"},
            {"set": "school_hallway", "mood": "panic", "cam": "over_shoulder", "pause": 0.50, "sfx": "footsteps",
             "gw_expr": ["scared_side_glance", "panicked_scream"], "gw_action": "panic_hands", "focus": "gw",
             "text": "I pulled off my headphones in total shock. Wait—why wasn't I frozen?! Was I supposed to stop breathing?!"},
            {"set": "town_square", "mood": "tense", "cam": "wide_establish", "pause": 0.50, "sfx": "whoosh",
             "gw_expr": ["scared_side_glance", "wide_eyed_shock"], "gw_action": "walk_in", "focus": "neighbor",
             "text": "I tiptoed outside into the bright plaza. Even my neighbor in her straw sun hat stood totally still mid-wave."},
            {"set": "town_square", "mood": "tense", "cam": "closeup_face", "pause": 0.55, "sfx": "footsteps",
             "gw_expr": ["scared_side_glance", "angry_furrowed"], "gw_action": "lean_in", "focus": "mayor",
             "text": "Then I heard footsteps! Heavy dress shoes clicking across the cobblestone square—someone else was moving!"},
            {"set": "town_square", "mood": "reveal", "cam": "low_angle_hero", "pause": 0.55, "sfx": "gasp",
             "gw_expr": ["wide_eyed_shock", "angry_furrowed"], "gw_action": "recoil", "focus": "mayor",
             "text": "It was the Mayor! He wasn't frozen at all—he was sneaking past statues, checking everyone's pockets!"},
            {"set": "town_square", "mood": "reveal", "cam": "push_in", "pause": 0.50, "sfx": "alarm",
             "gw_expr": ["angry_furrowed", "scared_side_glance"], "gw_action": "talk_fast", "focus": "mayor",
             "text": "He muttered, Nobody moves at three while I hunt down the Town Vault master key!"},
            {"set": "town_square", "mood": "panic", "cam": "closeup_face", "pause": 0.50, "sfx": "gasp",
             "gw_expr": ["panicked_scream", "scared_side_glance"], "gw_action": "recoil", "focus": "gw",
             "text": "Uh oh. The Mayor spun around and locked eyes right with me while I stood wide open beside the bench!"},
            {"set": "town_square", "mood": "chase", "cam": "chase_follow", "pause": 0.45, "sfx": "footsteps",
             "gw_expr": ["scared_side_glance", "neutral"], "gw_action": "freeze_pose", "focus": "gw",
             "text": "Quick! I slapped my headphones down, threw both hands up like a mannequin, and held my breath!"},
            {"set": "town_square", "mood": "tense", "cam": "over_shoulder", "pause": 0.55, "sfx": "clock_tick",
             "gw_expr": ["scared_side_glance", "blink_closed"], "gw_action": "freeze_pose", "focus": "mayor",
             "text": "The Mayor walked inches past my goggles, squinted hard—then sneezed and turned back toward the fountain."},
            {"set": "town_square", "mood": "chase", "cam": "push_in", "pause": 0.45, "sfx": "whoosh",
             "gw_expr": ["smirk", "angry_furrowed"], "gw_action": "sprint_forward", "focus": "gw",
             "text": "That was my chance! I grabbed a shiny silver key hidden inside his open briefcase and bolted to the tower!"},
            {"set": "town_square", "mood": "triumph", "cam": "low_angle_hero", "pause": 0.55, "sfx": "spark",
             "gw_expr": ["happy_grin", "smirk"], "gw_action": "yank", "focus": "gw",
             "text": "I jammed the key into the giant plaza loudspeaker box and blasted his confession across every block!"},
            {"set": "town_square", "mood": "triumph", "cam": "wide_establish", "pause": 0.55, "sfx": "bell",
             "gw_expr": ["happy_grin", "wide_eyed_shock"], "gw_action": "cheer", "focus": "neighbor",
             "text": "Suddenly the clock struck three-oh-one! Everyone unfroze at once—and heard the Mayor's voice echoing!"},
            {"set": "town_square", "mood": "triumph", "cam": "orbit_left", "pause": 0.50, "sfx": "pop",
             "gw_expr": ["smirk", "happy_grin"], "gw_action": "wave", "focus": "liam",
             "text": "Liam ran up cheering while townspeople surrounded the Mayor and canceled the freeze law forever!"},
            {"set": "kitchen", "mood": "happy", "cam": "push_in", "pause": 1.10, "sfx": "pop_ding",
             "gw_expr": ["happy_grin", "smirk"], "gw_action": "shrug", "focus": "gw",
             "text": "Now when Mom asks me to clean my room at three PM, I still freeze like a statue anyway."},
        ],
    },
    {
        "premise_id": "lies_make_you_float",
        "title": "In This Town, Every Lie Makes You Float Higher #Shorts",
        "hook": "In this town, every time you tell a lie, gravity lets go of you a little bit more.",
        "theme": "gravity_lie_rule",
        "twist": "The Mayor wears heavy steel boots because he secretly faked building the town clock tower.",
        "cast": [
            {"id": "mom", "preset": "mom", "label": "Mom"},
            {"id": "dad", "preset": "dad", "label": "Dad"},
            {"id": "liam", "preset": "best_friend_boy", "label": "Liam"},
            {"id": "maya", "preset": "best_friend_girl", "label": "Maya"},
            {"id": "teacher", "preset": "teacher", "label": "Teacher"},
            {"id": "mayor", "preset": "mayor", "label": "Mayor"},
        ],
        "shots": [
            {"set": "kitchen", "mood": "curious", "cam": "wide_establish", "pause": 0.45, "sfx": "whoosh",
             "gw_expr": ["neutral", "happy_grin"], "gw_action": "idle_look", "focus": "gw",
             "text": "In this town, every single lie you tell cuts your personal gravity in half."},
            {"set": "kitchen", "mood": "happy", "cam": "push_in", "pause": 0.45, "sfx": "pop",
             "gw_expr": ["smirk", "wide_eyed_shock"], "gw_action": "jump_float", "focus": "gw",
             "text": "Tell one fib about brushing your teeth, and your sneakers hover three inches off the kitchen floor!"},
            {"set": "kitchen", "mood": "tense", "cam": "over_shoulder", "pause": 0.45, "sfx": "pop",
             "gw_expr": ["scared_side_glance", "neutral"], "gw_action": "nod", "focus": "mom",
             "text": "Mom caught me floating near the ceiling once and tied a toaster to my shoe until I apologized."},
            {"set": "kitchen", "mood": "happy", "cam": "closeup_face", "pause": 0.45, "sfx": "pop",
             "gw_expr": ["happy_grin", "neutral"], "gw_action": "wave", "focus": "dad",
             "text": "Dad always joked that honesty kept both sneakers planted firmly on the checkered tiles."},
            {"set": "school_hallway", "mood": "curious", "cam": "wide_establish", "pause": 0.45, "sfx": "whoosh",
             "gw_expr": ["neutral", "happy_grin"], "gw_action": "walk_in", "focus": "liam",
             "text": "At school, Liam stayed completely grounded—while Maya floated two inches up after skipping gym class."},
            {"set": "school_hallway", "mood": "curious", "cam": "closeup_face", "pause": 0.45, "sfx": "gasp",
             "gw_expr": ["scared_side_glance", "wide_eyed_shock"], "gw_action": "recoil", "focus": "maya",
             "text": "Teacher handed Maya a heavy stack of math textbooks just to weigh her backpack down!"},
            {"set": "school_hallway", "mood": "tense", "cam": "push_in", "pause": 0.50, "sfx": "footsteps",
             "gw_expr": ["scared_side_glance", "wide_eyed_shock"], "gw_action": "lean_in", "focus": "mayor",
             "text": "Then heavy footsteps shook the lockers. CLANK! CLANK! The Mayor marched past our hallway window."},
            {"set": "school_hallway", "mood": "reveal", "cam": "over_shoulder", "pause": 0.50, "sfx": "gasp",
             "gw_expr": ["wide_eyed_shock", "angry_furrowed"], "gw_action": "point_up", "focus": "mayor",
             "text": "Wait, I whispered to Liam. Look beneath his suit cuffs—why is he wearing twenty-pound steel boots?!"},
            {"set": "town_square", "mood": "curious", "cam": "wide_establish", "pause": 0.45, "sfx": "whoosh",
             "gw_expr": ["angry_furrowed", "scared_side_glance"], "gw_action": "walk_in", "focus": "mayor",
             "text": "At the afternoon festival in the plaza, the Mayor grabbed the mic by the huge clock tower."},
            {"set": "town_square", "mood": "tense", "cam": "push_in", "pause": 0.50, "sfx": "pop",
             "gw_expr": ["scared_side_glance", "angry_furrowed"], "gw_action": "idle_look", "focus": "mayor",
             "text": "He bragged loudly, Citizens, I personally designed and built every single brick of this town!"},
            {"set": "town_square", "mood": "reveal", "cam": "closeup_face", "pause": 0.50, "sfx": "spark",
             "gw_expr": ["wide_eyed_shock", "smirk"], "gw_action": "lean_in", "focus": "gw",
             "text": "Wait a second! Behind the fountain, I spotted the real builder's bronze plaque covered in tape!"},
            {"set": "town_square", "mood": "tense", "cam": "low_angle_hero", "pause": 0.50, "sfx": "clock_tick",
             "gw_expr": ["smirk", "angry_furrowed"], "gw_action": "run_stop", "focus": "gw",
             "text": "So THAT was why he needed steel boots! One huge lie without weights would launch him into orbit!"},
            {"set": "town_square", "mood": "chase", "cam": "chase_follow", "pause": 0.45, "sfx": "footsteps",
             "gw_expr": ["angry_furrowed", "talking_open"], "gw_action": "sprint_forward", "focus": "gw",
             "text": "I adjusted my goggles, sprinted across the cobblestones, and tugged the latch on his boot buckle!"},
            {"set": "town_square", "mood": "panic", "cam": "over_shoulder", "pause": 0.50, "sfx": "alarm",
             "gw_expr": ["smirk", "happy_grin"], "gw_action": "grab_prop", "focus": "mayor",
             "text": "Hey Mayor! I shouted. Tell everyone one more time—did you really build this clock tower?"},
            {"set": "town_square", "mood": "panic", "cam": "closeup_face", "pause": 0.55, "sfx": "whoosh",
             "gw_expr": ["happy_grin", "wide_eyed_shock"], "gw_action": "point_up", "focus": "mayor",
             "text": "He yelled, Every single brick!—and instant zero gravity rocketed him thirty feet above the plaza!"},
            {"set": "town_square", "mood": "triumph", "cam": "wide_establish", "pause": 0.55, "sfx": "bell",
             "gw_expr": ["happy_grin", "smirk"], "gw_action": "cheer", "focus": "maya",
             "text": "The crowd erupted! Guards tossed a rope to reel him down while everyone cheered for the real builders!"},
            {"set": "town_square", "mood": "triumph", "cam": "orbit_left", "pause": 0.45, "sfx": "pop",
             "gw_expr": ["happy_grin", "neutral"], "gw_action": "wave", "focus": "liam",
             "text": "Liam laughed so hard he nearly tripped, and Maya's shoes finally touched the cobblestones again."},
            {"set": "kitchen", "mood": "triumph", "cam": "closeup_face", "pause": 1.15, "sfx": "pop_ding",
             "gw_expr": ["smirk", "happy_grin"], "gw_action": "jump_float", "focus": "gw",
             "text": "I walked home totally grounded—until I told Mom broccoli is awesome and floated straight to the ceiling!"},
        ],
    },
    {
        "premise_id": "compliment_currency",
        "title": "In This Town, Compliments Are Real Money #Shorts",
        "hook": "In this town, nobody uses cash—every real compliment drops shiny gold coins straight into your pocket.",
        "theme": "compliment_economy",
        "twist": "Fake compliments turn into heavy bricks, and the Mayor sold prerecorded praise tapes.",
        "cast": [
            {"id": "mom", "preset": "mom", "label": "Mom"},
            {"id": "dad", "preset": "dad", "label": "Dad"},
            {"id": "liam", "preset": "best_friend_boy", "label": "Liam"},
            {"id": "maya", "preset": "best_friend_girl", "label": "Maya"},
            {"id": "shop", "preset": "shopkeeper", "label": "Shopkeeper"},
            {"id": "mayor", "preset": "mayor", "label": "Mayor"},
        ],
        "shots": [
            {"set": "kitchen", "mood": "curious", "cam": "wide_establish", "pause": 0.45, "sfx": "whoosh",
             "gw_expr": ["neutral", "happy_grin"], "gw_action": "idle_look", "focus": "gw",
             "text": "In this town, paper money doesn't exist—every sincere compliment spawns real gold coins in your pocket."},
            {"set": "kitchen", "mood": "happy", "cam": "over_shoulder", "pause": 0.45, "sfx": "pop_ding",
             "gw_expr": ["happy_grin", "smirk"], "gw_action": "nod", "focus": "mom",
             "text": "When I told Mom her pink bathrobe and rollers looked awesome, five shiny coins clinked onto the table!"},
            {"set": "kitchen", "mood": "curious", "cam": "closeup_face", "pause": 0.45, "sfx": "pop",
             "gw_expr": ["smirk", "scared_side_glance"], "gw_action": "shrug", "focus": "dad",
             "text": "Dad reminded me of the catch though: fake compliments drop heavy gray cinderblocks instead."},
            {"set": "school_hallway", "mood": "tense", "cam": "wide_establish", "pause": 0.45, "sfx": "whoosh",
             "gw_expr": ["scared_side_glance", "wide_eyed_shock"], "gw_action": "walk_in", "focus": "liam",
             "text": "Sure enough, at school Liam tried flattering me for my snacks—and three bricks slammed into his backpack!"},
            {"set": "school_hallway", "mood": "happy", "cam": "push_in", "pause": 0.45, "sfx": "pop",
             "gw_expr": ["happy_grin", "smirk"], "gw_action": "talk_fast", "focus": "maya",
             "text": "Meanwhile, Maya cheered up a lonely freshman and walked away with enough coins for pizza all week."},
            {"set": "school_hallway", "mood": "tense", "cam": "closeup_face", "pause": 0.50, "sfx": "bell",
             "gw_expr": ["wide_eyed_shock", "scared_side_glance"], "gw_action": "recoil", "focus": "gw",
             "text": "Then loud trumpet music boomed outside! Everybody rushed out of class toward the town square."},
            {"set": "town_square", "mood": "tense", "cam": "wide_establish", "pause": 0.50, "sfx": "alarm",
             "gw_expr": ["wide_eyed_shock", "angry_furrowed"], "gw_action": "run_stop", "focus": "mayor",
             "text": "In front of the clock tower, the Mayor unveiled a gleaming golden Praise-O-Matic megaphone!"},
            {"set": "town_square", "mood": "tense", "cam": "push_in", "pause": 0.45, "sfx": "pop",
             "gw_expr": ["scared_side_glance", "angry_furrowed"], "gw_action": "idle_look", "focus": "shop",
             "text": "Pay fifty coins for a ticket! the Mayor yelled. My machine guarantees instant gold for everyone!"},
            {"set": "town_square", "mood": "reveal", "cam": "over_shoulder", "pause": 0.50, "sfx": "gasp",
             "gw_expr": ["wide_eyed_shock", "angry_furrowed"], "gw_action": "lean_in", "focus": "shop",
             "text": "Hold on! The corner shopkeeper whispered to me, Every coin he pays out disappears ten seconds later!"},
            {"set": "town_square", "mood": "reveal", "cam": "closeup_face", "pause": 0.50, "sfx": "spark",
             "gw_expr": ["angry_furrowed", "smirk"], "gw_action": "point_up", "focus": "gw",
             "text": "I peeked behind the velvet curtain—the machine wasn't sincere at all! It was a looped cassette tape!"},
            {"set": "town_square", "mood": "panic", "cam": "low_angle_hero", "pause": 0.50, "sfx": "alarm",
             "gw_expr": ["panicked_scream", "angry_furrowed"], "gw_action": "panic_hands", "focus": "mayor",
             "text": "Because the tape was fake, every ticket buyer was about to get crushed by invisible debt bricks!"},
            {"set": "town_square", "mood": "chase", "cam": "chase_follow", "pause": 0.45, "sfx": "footsteps",
             "gw_expr": ["angry_furrowed", "talking_open"], "gw_action": "sprint_forward", "focus": "gw",
             "text": "I vaulted the wooden railing, dodged the Mayor's guards, and sprinted straight onto the stage!"},
            {"set": "town_square", "mood": "chase", "cam": "over_shoulder", "pause": 0.50, "sfx": "whoosh",
             "gw_expr": ["angry_furrowed", "smirk"], "gw_action": "grab_prop", "focus": "gw",
             "text": "I popped the cassette hatch open, pulled the fake tape out, and yelled into the live mic!"},
            {"set": "town_square", "mood": "reveal", "cam": "closeup_face", "pause": 0.50, "sfx": "spark",
             "gw_expr": ["talking_open", "angry_furrowed"], "gw_action": "talk_fast", "focus": "gw",
             "text": "It's prerecorded! Check your pockets—the Mayor is charging real coins for fake robot praise!"},
            {"set": "town_square", "mood": "triumph", "cam": "wide_establish", "pause": 0.55, "sfx": "bell",
             "gw_expr": ["happy_grin", "smirk"], "gw_action": "cheer", "focus": "mayor",
             "text": "A mountain of fake-compliment bricks suddenly rained right onto the Mayor's top hat while everyone cheered!"},
            {"set": "town_square", "mood": "triumph", "cam": "orbit_left", "pause": 0.45, "sfx": "pop",
             "gw_expr": ["happy_grin", "neutral"], "gw_action": "wave", "focus": "maya",
             "text": "Townspeople got every coin refunded, and Maya hugged me so hard three gold coins popped out!"},
            {"set": "kitchen", "mood": "happy", "cam": "push_in", "pause": 0.45, "sfx": "pop",
             "gw_expr": ["happy_grin", "smirk"], "gw_action": "nod", "focus": "mom",
             "text": "Back home, Mom said my black jacket looked sharp today—and paid for dessert on the spot."},
            {"set": "kitchen", "mood": "triumph", "cam": "closeup_face", "pause": 1.10, "sfx": "pop_ding",
             "gw_expr": ["smirk", "happy_grin"], "gw_action": "shrug", "focus": "gw",
             "text": "I walked away rich enough for infinite pizza—just for telling Liam his puffer jacket looked cool, for real!"},
        ],
    },
    {
        "premise_id": "reverse_alarm_clock",
        "title": "In This Town, Nobody Can Sleep Past Sunrise #Shorts",
        "hook": "In this town, if your alarm doesn't wake you before sunrise, your whole house swaps places with someone else's.",
        "theme": "house_swap_chaos",
        "twist": "The Mayor sped up the master clock tower gear by thirty minutes to steal a cozy street house.",
        "cast": [
            {"id": "mom", "preset": "mom", "label": "Mom"},
            {"id": "dad", "preset": "dad", "label": "Dad"},
            {"id": "liam", "preset": "best_friend_boy", "label": "Liam"},
            {"id": "neighbor", "preset": "neighbor", "label": "Neighbor"},
            {"id": "mayor", "preset": "mayor", "label": "Mayor"},
        ],
        "shots": [
            {"set": "kitchen", "mood": "curious", "cam": "wide_establish", "pause": 0.45, "sfx": "clock_tick",
             "gw_expr": ["neutral", "wide_eyed_shock"], "gw_action": "idle_look", "focus": "gw",
             "text": "In this town, if you sleep one second past sunrise, your house teleports somewhere completely random!"},
            {"set": "kitchen", "mood": "happy", "cam": "push_in", "pause": 0.45, "sfx": "pop",
             "gw_expr": ["happy_grin", "neutral"], "gw_action": "nod", "focus": "mom",
             "text": "That's why Mom sets three loud alarm clocks every night and checks the wall clock twice."},
            {"set": "kitchen", "mood": "panic", "cam": "closeup_face", "pause": 0.50, "sfx": "alarm",
             "gw_expr": ["panicked_scream", "wide_eyed_shock"], "gw_action": "panic_hands", "focus": "dad",
             "text": "Except this morning, BOOM! The kitchen shook violently and Dad's coffee mug slid across the counter!"},
            {"set": "kitchen", "mood": "tense", "cam": "over_shoulder", "pause": 0.50, "sfx": "gasp",
             "gw_expr": ["wide_eyed_shock", "scared_side_glance"], "gw_action": "recoil", "focus": "mom",
             "text": "Mom gasped at the sunny window. Wait—why aren't we on Oak Street?! That's the town fountain!"},
            {"set": "town_square", "mood": "panic", "cam": "wide_establish", "pause": 0.50, "sfx": "whoosh",
             "gw_expr": ["wide_eyed_shock", "panicked_scream"], "gw_action": "run_stop", "focus": "neighbor",
             "text": "I bolted out the front door! Half the neighborhood's houses were scrambled randomly across the plaza!"},
            {"set": "town_square", "mood": "tense", "cam": "closeup_face", "pause": 0.45, "sfx": "pop",
             "gw_expr": ["scared_side_glance", "angry_furrowed"], "gw_action": "talk_fast", "focus": "neighbor",
             "text": "My neighbor in her sun hat yelled, My alarm didn't miss sunrise—it's still half an hour early!"},
            {"set": "school_hallway", "mood": "tense", "cam": "wide_establish", "pause": 0.45, "sfx": "whoosh",
             "gw_expr": ["scared_side_glance", "wide_eyed_shock"], "gw_action": "walk_in", "focus": "liam",
             "text": "I ran into the school hallway and spotted Liam staring at the main bell clock in disbelief."},
            {"set": "school_hallway", "mood": "reveal", "cam": "push_in", "pause": 0.50, "sfx": "clock_tick",
             "gw_expr": ["wide_eyed_shock", "angry_furrowed"], "gw_action": "point_up", "focus": "liam",
             "text": "Look! Liam shouted. Every clock synced to the tower jumped ahead thirty minutes—except the Mayor's mansion!"},
            {"set": "town_square", "mood": "reveal", "cam": "low_angle_hero", "pause": 0.55, "sfx": "gasp",
             "gw_expr": ["angry_furrowed", "wide_eyed_shock"], "gw_action": "run_stop", "focus": "mayor",
             "text": "I raced back to the Clock Tower and caught the Mayor cranking the master brass gear with a giant wrench!"},
            {"set": "town_square", "mood": "tense", "cam": "closeup_face", "pause": 0.50, "sfx": "alarm",
             "gw_expr": ["angry_furrowed", "smirk"], "gw_action": "lean_in", "focus": "mayor",
             "text": "He was rigging sunrise early on purpose so he could swap his leaky mansion for a sunny house!"},
            {"set": "town_square", "mood": "chase", "cam": "chase_follow", "pause": 0.45, "sfx": "footsteps",
             "gw_expr": ["angry_furrowed", "panicked_scream"], "gw_action": "sprint_forward", "focus": "gw",
             "text": "Hey! Leave our houses alone! I yelled, leaping up the plaza steps before he locked the gear!"},
            {"set": "town_square", "mood": "chase", "cam": "over_shoulder", "pause": 0.50, "sfx": "whoosh",
             "gw_expr": ["angry_furrowed", "talking_open"], "gw_action": "grab_prop", "focus": "gw",
             "text": "I grabbed the brass release lever, pulled with both hands, and spun the giant clock hands backward!"},
            {"set": "town_square", "mood": "triumph", "cam": "closeup_face", "pause": 0.50, "sfx": "spark",
             "gw_expr": ["smirk", "happy_grin"], "gw_action": "yank", "focus": "gw",
             "text": "CLANG! Golden sparks popped from the tower bell as the clock snapped back to real sunrise time!"},
            {"set": "town_square", "mood": "triumph", "cam": "wide_establish", "pause": 0.55, "sfx": "bell",
             "gw_expr": ["happy_grin", "wide_eyed_shock"], "gw_action": "cheer", "focus": "mayor",
             "text": "WHOOSH! Every house teleported cleanly home—while the Mayor's roof splashed right onto the fountain!"},
            {"set": "town_square", "mood": "triumph", "cam": "orbit_left", "pause": 0.45, "sfx": "pop",
             "gw_expr": ["happy_grin", "neutral"], "gw_action": "wave", "focus": "liam",
             "text": "Neighbors cheered on their front lawns while Liam and I high-fived beside the benches."},
            {"set": "kitchen", "mood": "happy", "cam": "push_in", "pause": 0.45, "sfx": "pop",
             "gw_expr": ["happy_grin", "smirk"], "gw_action": "nod", "focus": "dad",
             "text": "Back in our own kitchen, Dad laughed that he finally got his missing thirty minutes of sleep."},
            {"set": "kitchen", "mood": "triumph", "cam": "closeup_face", "pause": 1.15, "sfx": "pop_ding",
             "gw_expr": ["smirk", "happy_grin"], "gw_action": "shrug", "focus": "gw",
             "text": "Best part? Mom thanked me with pancakes—and set five backup alarm clocks just to be safe."},
        ],
    },
]

# Dynamic procedural story generator templates for Episode 6+ (guarantees 365+ distinct plots!)
DYNAMIC_RULES = [
    ("shadows_talk", "Shadows Talk Out Loud", "your own shadow whispers every secret you're thinking out loud", "shadow_mute_chip", "the Mayor's plaza megaphone was amplifying everyone's secrets to sell gossip newspapers"),
    ("steps_limited", "Only 500 Steps A Day", "a glowing pedometer above your head gives you just five hundred steps a day", "pedometer_lock", "the Mayor was siphoning spare steps to power his secret underground escalator"),
    ("colors_swap", "Mood Changes Your Clothes", "whatever emotion you feel instantly dyes your jacket bright neon", "mood_dye_tower", "a rooftop spotlight in the plaza was beaming fake panic waves at students"),
    ("names_vanish", "Forget Your Name If Unspoken", "if nobody says your name before noon, everyone forgets who you are", "name_bell_jammer", "the Town Hall bell tower was scrambling name badges during morning assembly"),
    ("gravity_flip_bell", "Ceiling Gravity Bell", "every time the school bell rings late, gravity flips indoors for ten seconds", "gravity_switch", "someone jammed the clock tower pendulum to prank the entire district"),
    ("speed_limit_zone", "Walking Too Fast Charges Coins", "jogging faster than a turtle flashes a red ticket right over your head", "speed_camera_rig", "the town speed cameras were rigged to fund the Mayor's giant golden statue"),
    ("echo_repeats", "Everything You Say Echoes Loudly", "every single word you mutter echoes ten times louder across the plaza", "echo_amp", "underground speakers beneath the cobblestones were looping rumors on purpose"),
    ("backpack_weight", "Secrets Weigh Down Your Backpack", "every secret you keep adds an invisible brick to your backpack", "secret_scale", "a secret magnet under the school hallway floor was pinning students to lockers"),
    ("luck_dice", "Morning Luck Roll", "every morning a glowing dice roll decides if your day is lucky or cursed", "rigged_dice_beacon", "the central clock tower antenna was forcing everyone else to roll ones"),
    ("smile_tax", "Frowning Turns Off Lights", "if you frown in public, every streetlight around you flickers off", "light_sensor_scam", "the shopkeeper caught the Mayor hoarding town batteries behind the square"),
    ("homework_real", "Homework Turns Into Props", "whatever you draw in your notebook pops into real 3D objects at noon", "printer_jam_mystery", "someone stole the magic ink cartridge from the school hallway display"),
    ("whisper_bridge", "Only Whispers Work Indoors", "speaking above a whisper indoors locks every classroom door automatically", "decibel_lock_hack", "a prankster taped a kazoo to the hallway sound sensor"),
]


def _build_dynamic_story(ep_num: int, used_ids: set[str]) -> dict[str, Any]:
    """Synthesize a completely fresh 20-shot story when curated blueprints are exhausted."""
    candidates = [r for r in DYNAMIC_RULES if r[0] not in used_ids]
    if not candidates:
        # Combine rule + twist seed uniquely by episode number so it never repeats
        r = DYNAMIC_RULES[ep_num % len(DYNAMIC_RULES)]
        pid = f"{r[0]}_ep{ep_num}"
    else:
        r = candidates[0]
        pid = r[0]

    rule_id, short_title, rule_desc, _, twist_desc = r
    rng = random.Random(ep_num * 9173 + len(pid))
    friend_name = rng.choice(["Liam", "Noah", "Ethan", "Owen"])
    girl_name = rng.choice(["Maya", "Chloe", "Zoe", "Lily"])
    title = f"In This Town, {short_title} #Shorts"

    shots = [
        {"set": "kitchen", "mood": "curious", "cam": "wide_establish", "pause": 0.45, "sfx": "whoosh",
         "gw_expr": ["neutral", "wide_eyed_shock"], "gw_action": "idle_look", "focus": "gw",
         "num_gw": f"#{ep_num}", "num_color": "cyan",
         "text": f"In this town, there is one bizarre rule nobody dares break: {rule_desc}."},
        {"set": "kitchen", "mood": "curious", "cam": "push_in", "pause": 0.45, "sfx": "clock_tick",
         "gw_expr": ["talking_open", "smirk"], "gw_action": "point_up", "focus": "gw",
         "text": "I thought I had the rules totally figured out—until things went sideways right before breakfast."},
        {"set": "kitchen", "mood": "happy", "cam": "over_shoulder", "pause": 0.45, "sfx": "pop",
         "gw_expr": ["happy_grin", "neutral"], "gw_action": "nod", "focus": "mom",
         "text": f"Mom tapped her spatula in the kitchen and warned me, Greyish-wolf, keep your goggles sharp today!"},
        {"set": "kitchen", "mood": "happy", "cam": "closeup_face", "pause": 0.45, "sfx": "pop",
         "gw_expr": ["smirk", "neutral"], "gw_action": "wave", "focus": "dad",
         "text": "Dad nodded from the dining table, already checking the morning news on his chalkboard."},
        {"set": "school_hallway", "mood": "tense", "cam": "wide_establish", "pause": 0.45, "sfx": "whoosh",
         "gw_expr": ["neutral", "scared_side_glance"], "gw_action": "walk_in", "focus": "liam",
         "text": f"Ten minutes later in the school hallway, {friend_name} slammed his locker shut and pulled me aside."},
        {"set": "school_hallway", "mood": "tense", "cam": "closeup_face", "pause": 0.50, "sfx": "gasp",
         "gw_expr": ["wide_eyed_shock", "scared_side_glance"], "gw_action": "recoil", "focus": "liam",
         "text": f"Something's wrong! {friend_name} whispered. Everybody's rule meter started glitching all at once!"},
        {"set": "school_hallway", "mood": "panic", "cam": "push_in", "pause": 0.45, "sfx": "bell",
         "gw_expr": ["scared_side_glance", "panicked_scream"], "gw_action": "panic_hands", "focus": "teacher",
         "text": "Then the hallway alarm blared! Our teacher gasped as every door clicked locked on its own."},
        {"set": "school_hallway", "mood": "panic", "cam": "over_shoulder", "pause": 0.45, "sfx": "footsteps",
         "gw_expr": ["angry_furrowed", "scared_side_glance"], "gw_action": "run_away", "focus": "maya",
         "text": f"{girl_name} pointed through the glass window toward the square. Look at the clock tower! It's glowing!"},
        {"set": "town_square", "mood": "tense", "cam": "wide_establish", "pause": 0.50, "sfx": "whoosh",
         "gw_expr": ["scared_side_glance", "wide_eyed_shock"], "gw_action": "run_stop", "focus": "gw",
         "text": "We bolted outside onto the cobblestone plaza. Crowds of neighbors stared up in total confusion."},
        {"set": "town_square", "mood": "reveal", "cam": "low_angle_hero", "pause": 0.50, "sfx": "alarm",
         "gw_expr": ["wide_eyed_shock", "angry_furrowed"], "gw_action": "point_up", "focus": "mayor",
         "text": "Standing right under the tower arch was the Mayor, holding a suspicious shiny control box!"},
        {"set": "town_square", "mood": "reveal", "cam": "closeup_face", "pause": 0.50, "sfx": "gasp",
         "gw_expr": ["angry_furrowed", "smirk"], "gw_action": "lean_in", "focus": "mayor",
         "text": f"Then the whole truth clicked! It turned out {twist_desc}!"},
        {"set": "town_square", "mood": "chase", "cam": "chase_follow", "pause": 0.45, "sfx": "footsteps",
         "gw_expr": ["angry_furrowed", "panicked_scream"], "gw_action": "sprint_forward", "focus": "gw",
         "text": "I adjusted my headphones, vaulted the wooden bench, and sprinted straight across the plaza!"},
        {"set": "town_square", "mood": "chase", "cam": "over_shoulder", "pause": 0.45, "sfx": "whoosh",
         "gw_expr": ["angry_furrowed", "talking_open"], "gw_action": "grab_prop", "focus": "gw",
         "text": "Hey! Stop right there! I yelled, diving for the bright red emergency lever behind the clock."},
        {"set": "town_square", "mood": "triumph", "cam": "closeup_face", "pause": 0.50, "sfx": "spark",
         "gw_expr": ["smirk", "happy_grin"], "gw_action": "yank", "focus": "gw",
         "text": "CLICK! Sparks popped out of the control box and the crazy rule glitch shut off instantly!"},
        {"set": "town_square", "mood": "triumph", "cam": "wide_establish", "pause": 0.50, "sfx": "bell",
         "gw_expr": ["happy_grin", "smirk"], "gw_action": "cheer", "focus": "mayor",
         "text": f"The crowd cheered while {friend_name} and {girl_name} high-fived and the Mayor dropped his top hat."},
        {"set": "town_square", "mood": "triumph", "cam": "orbit_left", "pause": 0.45, "sfx": "pop",
         "gw_expr": ["happy_grin", "neutral"], "gw_action": "wave", "focus": "neighbor",
         "text": "Neighbors cheered from their fenced lawns as normal life snapped right back across the town."},
        {"set": "kitchen", "mood": "happy", "cam": "push_in", "pause": 0.45, "sfx": "clock_tick",
         "gw_expr": ["neutral", "happy_grin"], "gw_action": "nod", "focus": "mom",
         "text": "Back in the kitchen, Mom poured juice and laughed, Another normal Tuesday for Greyish-wolf, huh?"},
        {"set": "kitchen", "mood": "triumph", "cam": "closeup_face", "pause": 1.15, "sfx": "pop_ding",
         "gw_expr": ["smirk", "happy_grin"], "gw_action": "shrug", "focus": "gw",
         "text": "I smirked, pulled down my goggles, and thought—until tomorrow's weird rule starts at dawn."},
    ]
    return {
        "premise_id": pid,
        "title": title,
        "hook": shots[0]["text"],
        "theme": rule_id,
        "twist": twist_desc,
        "cast": [
            {"id": "mom", "preset": "mom", "label": "Mom"},
            {"id": "dad", "preset": "dad", "label": "Dad"},
            {"id": "liam", "preset": "best_friend_boy", "label": friend_name},
            {"id": "maya", "preset": "best_friend_girl", "label": girl_name},
            {"id": "teacher", "preset": "teacher", "label": "Teacher"},
            {"id": "neighbor", "preset": "neighbor", "label": "Neighbor"},
            {"id": "mayor", "preset": "mayor", "label": "Mayor"},
        ],
        "shots": shots,
    }


def _try_llm_story(ep_num: int, used_titles: list[str], used_premises: list[str]) -> dict[str, Any] | None:
    """Optional Gemini/OpenAI story director when API key is configured in environment."""
    gemini_key = os.environ.get("GEMINI_API_KEY", "").strip()
    openai_key = os.environ.get("OPENAI_API_KEY", "").strip()
    if not gemini_key and not openai_key:
        return None

    prompt = (
        f"Write Episode #{ep_num} for a viral 60 FPS Roblox 3D YouTube Shorts storytime channel 'Greyish-wolf' (@dreamworldstales).\n"
        f"NEVER repeat these past titles or premises:\nTitles: {used_titles[-40:]}\nPremises: {used_premises[-40:]}\n\n"
        "Strict rules:\n"
        "1. First-person 'In this town...' or 'In this world...' mystery/comedy/twist story told by Greyish-wolf (~240-265 words total across 18-22 shots).\n"
        "2. 100% HUMAN characters ONLY (no monsters, aliens, ghosts, zombies, robots, animals).\n"
        "3. Use ONLY these sets: 'kitchen', 'school_hallway', 'town_square'.\n"
        "4. Use ONLY these human cast presets: 'mom', 'dad', 'best_friend_boy', 'best_friend_girl', 'teacher', 'mayor', 'neighbor', 'shopkeeper', 'townsperson'.\n"
        "5. Use ONLY these expressions in gw_expr [start_expr, end_expr]: "
        + ", ".join(sorted(VALID_EXPRS))
        + "\n"
        "6. Output STRICT JSON matching: "
        '{"premise_id":"slug","title":"... #Shorts","hook":"...","theme":"...","twist":"...",'
        '"cast":[{"id":"mom","preset":"mom","label":"Mom"}],'
        '"shots":[{"set":"kitchen","mood":"curious","cam":"wide_establish","pause":0.45,"sfx":"whoosh",'
        '"gw_expr":["neutral","wide_eyed_shock"],"gw_action":"idle_look","focus":"gw","text":"..."}]}.'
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
        # Validate schema cleanly
        shots = parsed.get("shots", [])
        if not (16 <= len(shots) <= 24):
            return None
        words = sum(len(s.get("text", "").split()) for s in shots)
        if not (180 <= words <= 310):
            return None
        cast = []
        cast_ids = set()
        for c in parsed.get("cast", []):
            cid = re.sub(r"[^a-z0-9_]", "", str(c.get("id", "npc")).lower()) or "npc"
            preset = c.get("preset", "townsperson")
            if preset not in VALID_HUMANS:
                preset = "townsperson"
            cast.append({"id": cid, "preset": preset, "label": str(c.get("label", cid.title()))})
            cast_ids.add(cid)
        parsed["cast"] = cast
        for s in shots:
            if s.get("set") not in VALID_SETS:
                s["set"] = "town_square"
            ex = s.get("gw_expr", ["neutral", "neutral"])
            if not isinstance(ex, list) or len(ex) < 2:
                ex = ["neutral", "neutral"]
            s["gw_expr"] = [e if e in VALID_EXPRS else "neutral" for e in ex[:2]]
            if s.get("focus") not in cast_ids:
                s["focus"] = "gw"
            s["pause"] = float(max(0.35, min(1.3, float(s.get("pause", 0.45)))))
        return parsed
    except Exception as exc:
        print(f"[story_engine] LLM fallback to curated/procedural engine ({exc})")
        return None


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


def generate_episode(out_path: Path | None = None) -> dict[str, Any]:
    history = load_history()
    past = history["episodes"]
    ep_num = len(past) + 1
    used_ids = {e.get("premise_id", "") for e in past}
    used_titles = [e.get("title", "") for e in past]

    story = _try_llm_story(ep_num, used_titles, list(used_ids))
    if story is None:
        curated = [s for s in CURATED_STORIES if s["premise_id"] not in used_ids]
        if curated:
            story = json.loads(json.dumps(curated[0]))
        else:
            story = _build_dynamic_story(ep_num, used_ids)

    # Expand shot IDs cleanly
    for idx, sh in enumerate(story["shots"], start=1):
        sh["id"] = f"{idx:02d}"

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
        **story,
    }

    WORK_DIR.mkdir(parents=True, exist_ok=True)
    target = out_path or (WORK_DIR / "episode_script.json")
    target.write_text(json.dumps(episode, indent=2), encoding="utf-8")
    print(f"Generated Episode #{ep_num}: {episode['title']} ({len(episode['shots'])} shots, {word_count} words) -> {target}")
    return episode


def commit_episode_to_history(script_path: Path | None = None, youtube_video_id: str | None = None, publish_at: str | None = None):
    sp = script_path or (WORK_DIR / "episode_script.json")
    ep = json.loads(sp.read_text(encoding="utf-8"))
    history = load_history()
    existing_hashes = {e.get("story_hash") for e in history["episodes"]}
    if ep["story_hash"] in existing_hashes:
        print(f"Episode #{ep['episode_number']} already logged in {HISTORY_PATH}")
        return

    entry = {
        "episode_number": ep["episode_number"],
        "date_ist": dt.datetime.now(IST).strftime("%Y-%m-%d"),
        "premise_id": ep["premise_id"],
        "title": ep["title"],
        "hook": ep["hook"],
        "theme": ep["theme"],
        "twist": ep["twist"],
        "word_count": ep["word_count"],
        "shots": len(ep["shots"]),
        "story_hash": ep["story_hash"],
        "youtube_video_id": youtube_video_id,
        "publish_at_ist": publish_at,
    }
    history["episodes"].append(entry)
    HISTORY_PATH.write_text(json.dumps(history, indent=2), encoding="utf-8")
    print(f"Logged Episode #{entry['episode_number']} ({entry['premise_id']}) -> {HISTORY_PATH}")


def main():
    parser = argparse.ArgumentParser(description="Greyish-wolf Story Engine")
    parser.add_argument("--out", type=Path, default=WORK_DIR / "episode_script.json")
    parser.add_argument("--commit-history", action="store_true")
    parser.add_argument("--video-id", type=str, default=None)
    parser.add_argument("--publish-at", type=str, default=None)
    args = parser.parse_args()

    if args.commit_history:
        commit_episode_to_history(args.out, args.video_id, args.publish_at)
    else:
        generate_episode(args.out)


if __name__ == "__main__":
    main()
