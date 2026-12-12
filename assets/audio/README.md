# Audio Assets Configuration

- `in_this_town_bg.mp3`: Default "In this town" Roblox background music track sourced from `https://youtu.be/hmrcPwb7rxE` (YouTube ID `hmrcPwb7rxE`, extracted to 44.1 kHz stereo MP3).
- `audio_and_captions.py` resolves background music in this order:
  1. Explicit `--bg-music` / `bg_music_path`
  2. `BG_MUSIC_PATH` environment variable
  3. `assets/audio/in_this_town_bg.mp3` (default)
  4. `assets/audio/in_this_town_bg.wav`
  5. Automatic `yt-dlp` fetch from `https://youtu.be/hmrcPwb7rxE` (with `CREATE_NO_WINDOW` on Windows) -> procedural synth music fallback if offline/unavailable.
- Volume is calibrated to `-18.0 dB` relative to normalized active narration RMS (configurable via `BG_MUSIC_RELATIVE_DB`) with `0.80s` fade-in, `1.20s` fade-out, seamless loop crossfade (`0.50s`) if an episode exceeds track length, and subtle speech-aware ducking.
