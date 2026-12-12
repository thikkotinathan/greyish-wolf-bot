# End-of-Story Joke Gag Clips

- `backrooms_crab_rave_clean.mp4`: `1080x1920 @ 60 FPS` (`SAR 1:1 DAR 9:16`, `48000 Hz` stereo AAC `-14 LUFS`, `~5.22s`) cropped (`crop=304:540:208:368` from `-ss 5.70 -t 5.20`) from `https://youtu.be/sBCcDXbyPt4` with the top meme banner (`like if its funny` / `what boys dreams be like:`) removed completely and zero overlaid captions.
- `backrooms_crab_rave_clean_720p30.mp4`: `720x1280 @ 30 FPS` companion clean clip for GitHub Actions cloud fallback runs.
- `story_generator.py` attaches `"end_gag": {"enabled": true, ...}` on ~28.6% of episodes (`ep_num >= 5 and ep_num % 7 in (0, 5)`) when the ending naturally sets up a surreal glitch, dream/hallucination, trapdoor into weird rooms, or dance/party twist, with a narrative setup line right before cutting into the clean clip with its own audio and zero story captions.
