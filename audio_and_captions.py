"""Cross-platform neural TTS (edge-tts), emotional score, Foley SFX, -14 LUFS mastering, and 1-2 word ASS captions."""

from __future__ import annotations

import win_silent  # noqa: E402,F401

import argparse
import asyncio
import json
import os
import platform
import shutil
import subprocess
import sys
import time
import wave
from pathlib import Path
from typing import Any

import numpy as np
from scipy.signal import butter, sosfilt

BASE_DIR = Path(__file__).resolve().parent
ASSETS_DIR = BASE_DIR / "assets"
AUDIO_ASSETS_DIR = ASSETS_DIR / "audio"
FONTS_DIR = ASSETS_DIR / "fonts"
WORK_DIR = BASE_DIR / "work"

SR = 48000
FPS = float(os.environ.get("RENDER_FPS", "60") or 60.0)
DEFAULT_VOICE = os.environ.get("EDGE_TTS_VOICE", "en-US-AndrewNeural")
BG_MUSIC_URL = "https://youtu.be/hmrcPwb7rxE"
DEFAULT_BG_MUSIC_PATH = AUDIO_ASSETS_DIR / "in_this_town_bg.mp3"
BG_MUSIC_RELATIVE_DB = float(os.environ.get("BG_MUSIC_RELATIVE_DB", "-20.0") or -20.0)


def find_ffmpeg() -> str:
    env_bin = os.environ.get("FFMPEG_BIN", "").strip()
    if env_bin and Path(env_bin).exists():
        return env_bin
    on_path = shutil.which("ffmpeg")
    if on_path:
        return on_path
    if platform.system() == "Windows":
        candidates = [
            Path(r"C:\Program Files\PictoBlox\resources\ffmpeg\win\ffmpeg.exe"),
            Path.home() / "AppData/Local/ms-playwright/ffmpeg-1011/ffmpeg-win64.exe",
        ]
        for c in candidates:
            if c.exists():
                return str(c)
    raise FileNotFoundError("ffmpeg executable not found. Install ffmpeg or set FFMPEG_BIN.")


async def _synth_edge_shot(text: str, voice: str, rate_pct: int, mp3_path: Path) -> list[dict[str, Any]]:
    import edge_tts

    rate_str = f"{rate_pct:+d}%"
    comm = edge_tts.Communicate(text=text, voice=voice, rate=rate_str, pitch="+1Hz", boundary="WordBoundary")
    word_events: list[dict[str, Any]] = []

    with open(mp3_path, "wb") as f:
        async for chunk in comm.stream():
            ctype = chunk.get("type")
            if ctype == "audio":
                f.write(chunk["data"])
            elif ctype == "WordBoundary":
                start_s = float(chunk["offset"]) / 10_000_000.0
                dur_s = float(chunk["duration"]) / 10_000_000.0
                wtxt = str(chunk.get("text", "")).strip()
                if wtxt:
                    word_events.append({
                        "word": wtxt,
                        "start": start_s,
                        "end": start_s + max(0.06, dur_s),
                    })
    return word_events


def _synth_shot_with_retry(text: str, voice: str, rate_pct: int, wav_path: Path, tmp_dir: Path, ffmpeg_bin: str) -> list[dict[str, Any]]:
    mp3_path = wav_path.with_suffix(".mp3")
    last_err = None
    for attempt in range(3):
        try:
            words = asyncio.run(_synth_edge_shot(text, voice, rate_pct, mp3_path))
            subprocess.run(
                [ffmpeg_bin, "-y", "-i", str(mp3_path), "-ar", str(SR), "-ac", "1", "-c:a", "pcm_s16le", str(wav_path)],
                check=True,
                capture_output=True,
                creationflags=(subprocess.CREATE_NO_WINDOW if sys.platform == "win32" else 0),
            )
            if mp3_path.exists():
                mp3_path.unlink()
            return words
        except Exception as exc:
            last_err = exc
            time.sleep(1.2 * (attempt + 1))

    # Offline fallback on Windows (WinRT/pyttsx3) if network TTS fails completely
    if platform.system() == "Windows":
        try:
            import pyttsx3

            eng = pyttsx3.init()
            eng.setProperty("rate", 195)
            eng.save_to_file(text, str(wav_path))
            eng.runAndWait()
            return []
        except Exception:
            pass
    raise RuntimeError(f"Failed to synthesize TTS for '{text[:40]}...': {last_err}")


def read_wav_mono(path: Path) -> tuple[np.ndarray, int]:
    with wave.open(str(path), "rb") as w:
        sr = w.getframerate()
        ch = w.getnchannels()
        n = w.getnframes()
        raw = w.readframes(n)
    arr = np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32768.0
    if ch > 1:
        arr = arr.reshape(-1, ch).mean(axis=1)
    return arr, sr


def read_wav_stereo(path: Path) -> tuple[np.ndarray, int]:
    """Read a 16-bit PCM WAV file into an (N, 2) float32 array in [-1, 1]."""
    with wave.open(str(path), "rb") as w:
        sr = w.getframerate()
        ch = w.getnchannels()
        n = w.getnframes()
        raw = w.readframes(n)
    arr = np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32768.0
    if ch == 1:
        stereo = np.stack([arr, arr], axis=1)
    else:
        arr = arr.reshape(-1, ch)
        stereo = arr[:, :2].copy()
    return stereo, sr


def write_wav_stereo(path: Path, stereo: np.ndarray, sr: int = SR):
    clipped = np.clip(stereo, -0.999, 0.999)
    pcm = (clipped * 32767.0).astype(np.int16)
    with wave.open(str(path), "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(sr)
        w.writeframes(pcm.tobytes())


def resolve_bg_music_path(
    bg_music_path: Path | None = None,
    ffmpeg_bin: str | None = None,
    allow_download: bool = True,
) -> Path | None:
    """Locate assets/audio/in_this_town_bg.{mp3,wav}, optionally fetching from YouTube if absent."""
    candidates: list[Path] = []
    if bg_music_path is not None:
        candidates.append(Path(bg_music_path))
    env_bg = os.environ.get("BG_MUSIC_PATH", "").strip()
    if env_bg:
        candidates.append(Path(env_bg))
    candidates.extend([DEFAULT_BG_MUSIC_PATH, AUDIO_ASSETS_DIR / "in_this_town_bg.wav"])

    for cand in candidates:
        if cand.is_file() and cand.stat().st_size > 0:
            return cand

    if allow_download:
        yt_dlp_bin = shutil.which("yt-dlp")
        if yt_dlp_bin:
            AUDIO_ASSETS_DIR.mkdir(parents=True, exist_ok=True)
            ff = ffmpeg_bin or find_ffmpeg()
            out_tpl = str(AUDIO_ASSETS_DIR / "in_this_town_bg.%(ext)s")
            win_cf = subprocess.CREATE_NO_WINDOW if sys.platform == "win32" else 0
            for fmt in ("234/bestaudio", "bestaudio"):
                try:
                    subprocess.run(
                        [
                            yt_dlp_bin,
                            "--no-playlist",
                            "-f",
                            fmt,
                            "-x",
                            "--audio-format",
                            "mp3",
                            "--audio-quality",
                            "2",
                            "--ffmpeg-location",
                            str(Path(ff).parent),
                            "-o",
                            out_tpl,
                            BG_MUSIC_URL,
                        ],
                        check=True,
                        capture_output=True,
                        timeout=90,
                        creationflags=win_cf,
                    )
                    if DEFAULT_BG_MUSIC_PATH.is_file() and DEFAULT_BG_MUSIC_PATH.stat().st_size > 0:
                        return DEFAULT_BG_MUSIC_PATH
                except Exception:
                    continue

    print(
        f"Background music not found at {DEFAULT_BG_MUSIC_PATH}; falling back to procedural synth music.",
        flush=True,
    )
    return None


def _load_bg_music_stereo(bg_path: Path, n_samp: int, ffmpeg_bin: str) -> np.ndarray:
    """Decode, loop/trim cleanly with crossfades, and add subtle fade-in/fade-out for episode length."""
    tmp_dir = WORK_DIR / "tmp_audio"
    tmp_dir.mkdir(parents=True, exist_ok=True)
    decoded_wav = tmp_dir / "bg_decoded.wav"
    subprocess.run(
        [
            ffmpeg_bin,
            "-y",
            "-i",
            str(bg_path),
            "-vn",
            "-ar",
            str(SR),
            "-ac",
            "2",
            "-c:a",
            "pcm_s16le",
            str(decoded_wav),
        ],
        check=True,
        capture_output=True,
        creationflags=(subprocess.CREATE_NO_WINDOW if sys.platform == "win32" else 0),
    )
    src, sr_in = read_wav_stereo(decoded_wav)
    if sr_in != SR:
        left = resample_linear(src[:, 0], sr_in, SR)
        right = resample_linear(src[:, 1], sr_in, SR)
        src = np.stack([left, right], axis=1)

    if len(src) == 0:
        return np.zeros((n_samp, 2), dtype=np.float32)

    # Trim negligible digital zero padding at start/end so loop boundaries stay tight
    peak_env = np.max(np.abs(src), axis=1)
    nz = np.where(peak_env > 0.002)[0]
    if len(nz) > 0:
        s0 = max(0, int(nz[0]) - int(SR * 0.03))
        e0 = min(len(src), int(nz[-1]) + int(SR * 0.05))
        if e0 - s0 > SR:
            src = src[s0:e0].copy()

    if len(src) >= n_samp:
        track = src[:n_samp].copy()
    else:
        xfade = min(int(SR * 0.50), max(1, len(src) // 6))
        pieces: list[np.ndarray] = [src.copy()]
        cur_len = len(src)
        while cur_len < n_samp:
            prev = pieces[-1]
            nxt = src.copy()
            if xfade > 1 and len(prev) > xfade and len(nxt) > xfade:
                t = np.linspace(0.0, 1.0, xfade, dtype=np.float32)[:, None]
                fade_out_w = np.cos(0.5 * np.pi * t)
                fade_in_w = np.sin(0.5 * np.pi * t)
                prev[-xfade:] = prev[-xfade:] * fade_out_w + nxt[:xfade] * fade_in_w
                pieces.append(nxt[xfade:])
                cur_len += len(nxt) - xfade
            else:
                pieces.append(nxt)
                cur_len += len(nxt)
        track = np.concatenate(pieces, axis=0)[:n_samp].copy()

    fade_in = min(int(SR * 0.80), n_samp // 8)
    fade_out = min(int(SR * 1.20), n_samp // 6)
    if fade_in > 0:
        track[:fade_in] *= np.linspace(0.0, 1.0, fade_in, dtype=np.float32)[:, None]
    if fade_out > 0:
        track[-fade_out:] *= np.linspace(1.0, 0.0, fade_out, dtype=np.float32)[:, None]
    return track


def _measure_active_voice_rms(voice_path: Path | None, meta: dict[str, Any]) -> float:
    """Measure RMS amplitude of normalized narration over active speech regions."""
    if voice_path is None or not Path(voice_path).is_file():
        return 0.15
    try:
        stereo, _ = read_wav_stereo(Path(voice_path))
        mono = 0.5 * (stereo[:, 0] + stereo[:, 1])
        n = len(mono)
        if n == 0:
            return 0.15
        mask = np.zeros(n, dtype=bool)
        for s in meta.get("shots", []):
            i0 = max(0, int(round(float(s["speech_start"]) * SR)))
            i1 = min(n, int(round(float(s["speech_end"]) * SR)))
            if i1 > i0:
                mask[i0:i1] = True
        samples = mono[mask] if mask.any() else mono
        rms = float(np.sqrt(np.mean(np.square(samples, dtype=np.float64))))
        return max(0.02, rms)
    except Exception:
        return 0.15


def resample_linear(x: np.ndarray, sr_in: int, sr_out: int) -> np.ndarray:
    if sr_in == sr_out:
        return x
    n_out = int(round(len(x) * (sr_out / sr_in)))
    idx = np.linspace(0, max(0, len(x) - 1), n_out, dtype=np.float64)
    return np.interp(idx, np.arange(len(x)), x).astype(np.float32)


def trim_silence(x: np.ndarray, sr: int, thresh: float = 0.006, pad_ms: int = 18) -> tuple[np.ndarray, float]:
    nz = np.where(np.abs(x) > thresh)[0]
    if len(nz) == 0:
        return x, 0.0
    pad = int(sr * pad_ms / 1000.0)
    s = max(0, int(nz[0]) - pad)
    e = min(len(x), int(nz[-1]) + pad)
    out = x[s:e].copy()
    fade = min(int(sr * 0.010), len(out) // 4)
    if fade > 0:
        out[:fade] *= np.linspace(0, 1, fade, dtype=np.float32)
        out[-fade:] *= np.linspace(1, 0, fade, dtype=np.float32)
    return out, s / float(sr)


def _fallback_word_timings(text: str, dur: float) -> list[dict[str, Any]]:
    tokens = text.split()
    if not tokens:
        return []
    weights = [max(2, len(t)) for t in tokens]
    tot = float(sum(weights))
    cur = 0.0
    out = []
    for tok, w in zip(tokens, weights):
        wd = dur * (w / tot)
        out.append({"word": tok, "start": cur, "end": cur + wd})
        cur += wd
    return out


def _align_word_events(text: str, raw_events: list[dict[str, Any]], trim_start_s: float, clip_dur: float) -> list[dict[str, Any]]:
    if not raw_events:
        return _fallback_word_timings(text, clip_dur)
    # Map edge-tts WordBoundary tokens onto clean punctuation-preserving script words
    tokens = text.split()
    shifted = []
    for ev in raw_events:
        s = max(0.0, min(clip_dur - 0.04, ev["start"] - trim_start_s))
        e = max(s + 0.05, min(clip_dur, ev["end"] - trim_start_s))
        shifted.append({"word": ev["word"], "start": s, "end": e})

    # If counts match cleanly, preserve script punctuation for crisp captions
    if len(shifted) == len(tokens):
        for i, tok in enumerate(tokens):
            shifted[i]["word"] = tok
    return shifted


def build_voice_and_timeline(episode: dict[str, Any], ffmpeg_bin: str, fps: float | None = None) -> tuple[dict[str, Any], Path]:
    fps_val = float(fps if fps is not None else FPS)
    tmp_dir = WORK_DIR / "tmp_audio"
    tmp_dir.mkdir(parents=True, exist_ok=True)
    shots_in = episode["shots"]
    end_gag = episode.get("end_gag") or {}
    gag_dur = float(end_gag.get("duration_sec") or 0.0) if end_gag.get("enabled") else 0.0
    # Strict 6-act 68-88s total Short runtime (always >= 65.0s and <= 90.0s, including optional ~5.2s end gag)
    est_min = max(62.5, 68.0 - gag_dur)
    est_max = max(78.0, 88.0 - gag_dur)

    # First pass at +5% energetic storytelling cadence; auto-calibrate rate if outside 62-85s window
    rate_pct = 5
    clips = []
    for attempt in range(2):
        clips = []
        raw_sum = 0.0
        for sh in shots_in:
            wav_p = tmp_dir / f"shot_{sh['id']}.wav"
            raw_words = _synth_shot_with_retry(sh["text"], DEFAULT_VOICE, rate_pct, wav_p, tmp_dir, ffmpeg_bin)
            arr, sr_in = read_wav_mono(wav_p)
            if sr_in != SR:
                arr = resample_linear(arr, sr_in, SR)
            trimmed, trim_s = trim_silence(arr, SR)
            dur = len(trimmed) / float(SR)
            words_rel = _align_word_events(sh["text"], raw_words, trim_s, dur)
            raw_sum += dur + float(sh.get("pause", 0.18))
            clips.append((sh, trimmed, dur, words_rel))

        total_est = raw_sum + 0.25
        if est_min <= total_est <= est_max or attempt == 1:
            break
        # Calibrate speaking speed naturally so total story + optional gag fits cleanly in 68-88s
        if total_est < est_min:
            ratio = total_est / max(1.0, est_min + 2.0)
            rate_pct = max(-12, int(round((100.0 + rate_pct) * ratio - 100.0)))
        else:
            ratio = total_est / max(1.0, est_max - 2.0)
            rate_pct = min(18, int(round((100.0 + rate_pct) * ratio - 100.0)))

    # Scale pauses gently so total story + optional end-gag lands cleanly inside 68-88s (guaranteed >= 65s)
    speech_total = sum(c[2] for c in clips)
    pauses = [float(c[0].get("pause", 0.16)) for c in clips]
    pause_sum = sum(pauses)
    desired_min = max(63.0, 68.5 - gag_dur)
    desired_max = max(78.0, 88.0 - gag_dur)
    cur_total = 0.20 + speech_total + pause_sum
    if cur_total < desired_min and pause_sum > 0:
        scale = min(2.40, (desired_min - 0.20 - speech_total) / pause_sum)
        pauses = [max(0.14, p * scale) for p in pauses]
    elif cur_total > desired_max and pause_sum > 0:
        scale = max(0.35, (desired_max - 0.20 - speech_total) / pause_sum)
        pauses = [max(0.10, p * scale) for p in pauses]
    if end_gag.get("enabled") and pauses:
        pauses[-1] = min(pauses[-1], 0.08)

    cur_t = 0.20
    assembled = []
    for (sh, trimmed, dur, words_rel), p_after in zip(clips, pauses):
        assembled.append((sh, cur_t, cur_t + dur, dur, p_after, trimmed, words_rel))
        cur_t += dur + p_after

    total_frames = int(np.ceil(cur_t * fps_val))
    total_dur = total_frames / fps_val
    total_samples = int(round(total_dur * SR))

    mono = np.zeros(total_samples, dtype=np.float32)
    shot_timeline = []
    for idx, (sh, s_t, e_t, dur, p_after, trimmed, words_rel) in enumerate(assembled):
        i0 = int(round(s_t * SR))
        i1 = min(total_samples, i0 + len(trimmed))
        mono[i0:i1] += trimmed[: i1 - i0]

        shot_start = 0.0 if idx == 0 else round(s_t - 0.12, 4)
        next_start = total_dur if idx == len(assembled) - 1 else round(assembled[idx + 1][1] - 0.12, 4)
        abs_words = [
            {
                "word": w["word"],
                "start": round(s_t + w["start"], 4),
                "end": round(s_t + w["end"], 4),
            }
            for w in words_rel
        ]
        shot_timeline.append({
            "id": sh["id"],
            "act": int(sh.get("act") or min(6, 1 + (len(shot_timeline) * 6) // max(1, len(shots_in)))),
            "set": sh.get("set") or sh.get("environment_type", "kitchen"),
            "environment_type": sh.get("environment_type") or sh.get("set", "kitchen"),
            "mood": sh.get("mood", "curious"),
            "act": sh.get("act"),
            "time_of_day": sh.get("time_of_day", "day"),
            "cam": sh.get("cam") or sh.get("camera_move", "push_in"),
            "camera_move": sh.get("camera_move") or sh.get("cam", "push_in"),
            "sfx": sh.get("sfx", "pop"),
            "gw_expr": sh.get("gw_expr", ["neutral", "neutral"]),
            "gw_action": sh.get("gw_action", "idle_look"),
            "focus": sh.get("focus", "gw"),
            "custom_props": list(sh.get("custom_props") or []),
            "exact_character_action": sh.get("exact_character_action") or {},
            "scale_override": sh.get("scale_override") or {},
            "num_gw": sh.get("num_gw"),
            "num_color": sh.get("num_color", "cyan"),
            "num_other": sh.get("num_other", {}),
            "speech_start": round(s_t, 4),
            "speech_end": round(e_t, 4),
            "shot_start": shot_start,
            "shot_end": next_start,
            "frame_start": int(round(shot_start * fps_val)),
            "frame_end": int(round(next_start * fps_val)),
            "text": sh["text"],
            "words": abs_words,
        })

    voice_stereo = np.stack([mono, mono], axis=1)
    raw_voice = tmp_dir / "voice_raw.wav"
    write_wav_stereo(raw_voice, voice_stereo)

    norm_voice = tmp_dir / "voice_norm.wav"
    af = (
        "highpass=f=80,"
        "equalizer=f=190:t=q:w=1.1:g=2.2,"
        "equalizer=f=3400:t=q:w=1.3:g=-1.5,"
        "acompressor=threshold=-17dB:ratio=3.0:attack=6:release=110:makeup=2.0,"
        "loudnorm=I=-14:TP=-1.5:LRA=7"
    )
    subprocess.run(
        [ffmpeg_bin, "-y", "-i", str(raw_voice), "-af", af, "-ar", str(SR), "-ac", "2", str(norm_voice)],
        check=True,
        capture_output=True,
        creationflags=(subprocess.CREATE_NO_WINDOW if sys.platform == "win32" else 0),
    )

    meta = {
        "episode_number": episode["episode_number"],
        "premise_id": episode.get("premise_id"),
        "environment_type": episode.get("environment_type", "kitchen"),
        "title": episode["title"],
        "fps": fps_val,
        "total_frames": total_frames,
        "total_duration": round(total_dur, 4),
        "end_gag": end_gag,
        "cast": episode.get("cast", []),
        "shots": shot_timeline,
    }
    timeline_path = WORK_DIR / "timeline.json"
    timeline_path.write_text(json.dumps(meta, indent=2), encoding="utf-8")
    print(f"Voice timeline: {total_dur:.3f}s ({total_frames} frames @ {fps_val:g}fps, rate={rate_pct:+d}%)")
    return meta, norm_voice


def _add_stereo(buf: np.ndarray, start_s: float, sig: np.ndarray, gain: float = 1.0, pan: float = 0.0):
    i0 = int(round(start_s * SR))
    if i0 < 0 or i0 >= len(buf):
        return
    n = min(len(sig), len(buf) - i0)
    if n <= 0:
        return
    lg = gain * np.sqrt(0.5 * (1.0 - pan))
    rg = gain * np.sqrt(0.5 * (1.0 + pan))
    buf[i0 : i0 + n, 0] += sig[:n] * lg
    buf[i0 : i0 + n, 1] += sig[:n] * rg


def _lowpass(sig: np.ndarray, cutoff_hz: float) -> np.ndarray:
    sos = butter(3, min(cutoff_hz, SR * 0.45), btype="low", fs=SR, output="sos")
    return sosfilt(sos, sig).astype(np.float32)


def _synth_procedural_music(meta: dict[str, Any], n_samp: int, rng: np.random.Generator) -> np.ndarray:
    """Procedural fallback music bed if assets/audio/in_this_town_bg.mp3 is unavailable."""
    total_dur = meta["total_duration"]
    shots = meta["shots"]
    music = np.zeros((n_samp, 2), dtype=np.float32)

    def mood_at(sec: float) -> str:
        for s in shots:
            if s["shot_start"] <= sec < s["shot_end"]:
                return s.get("mood", "curious")
        return "triumph"

    # Dynamic emotional progression at 126 BPM
    beat = 60.0 / 126.0
    prog_bright = [
        (261.63, 329.63, 392.00, 130.81),  # C
        (196.00, 246.94, 293.66, 98.00),   # G
        (220.00, 261.63, 329.63, 110.00),  # Am
        (174.61, 220.00, 261.63, 87.31),   # F
    ]
    prog_tense = [
        (220.00, 261.63, 329.63, 110.00),  # Am
        (174.61, 220.00, 261.63, 87.31),   # F
        (146.83, 174.61, 220.00, 73.42),   # Dm
        (164.81, 207.65, 246.94, 82.41),   # E
    ]

    num_beats = int(total_dur / beat) + 1
    for b in range(num_beats):
        bt = b * beat
        mood = mood_at(bt)
        is_intense = mood in ("tense", "panic", "chase", "reveal")
        is_chase = mood in ("panic", "chase")
        chord = (prog_tense if is_intense else prog_bright)[(b // 4) % 4]
        bass_f = chord[3]

        # Kick drum
        kt = np.linspace(0, 0.16, int(SR * 0.16), dtype=np.float32)
        kick = np.sin(2 * np.pi * (120 * np.exp(-kt * 26) + 46) * kt) * np.exp(-kt * 20)
        _add_stereo(music, bt, kick, gain=0.48 if is_chase else (0.34 if is_intense else 0.25))

        # Off-beat hi-hat
        h_n = int(SR * 0.05)
        hat = _lowpass(rng.normal(0, 1, h_n).astype(np.float32), 7500.0) * np.exp(-np.linspace(0, 1, h_n, dtype=np.float32) * 14)
        _add_stereo(music, bt + beat * 0.5, hat, gain=0.14 if is_chase else 0.08, pan=0.18)

        # Warm marimba/rhodes arpeggio
        for sub in range(2):
            nt = bt + sub * (beat * 0.5)
            freq = chord[(b * 2 + sub) % 3] * (1.5 if is_chase else 1.0)
            pt = np.linspace(0, 0.24, int(SR * 0.24), dtype=np.float32)
            pluck = (np.sin(2 * np.pi * freq * pt) + 0.30 * np.sin(2 * np.pi * freq * 2 * pt)) * np.exp(-pt * 15)
            _add_stereo(music, nt, pluck, gain=0.22, pan=(-0.22 if sub == 0 else 0.22))

        # Warm bass + pad swell on downbeat of bar
        if b % 4 == 0:
            pad_d = beat * 3.9
            pdt = np.linspace(0, pad_d, int(SR * pad_d), dtype=np.float32)
            pad = (
                np.sin(2 * np.pi * chord[0] * 0.5 * pdt)
                + 0.7 * np.sin(2 * np.pi * chord[2] * 0.5 * pdt)
            ) * np.sin(np.pi * np.clip(pdt / pad_d, 0, 1))
            _add_stereo(music, bt, _lowpass(pad, 950.0), gain=0.14)

        if b % 2 == 0:
            btt = np.linspace(0, 0.40, int(SR * 0.40), dtype=np.float32)
            bass = np.tanh(1.5 * np.sin(2 * np.pi * bass_f * btt)) * np.exp(-btt * 4.5)
            _add_stereo(music, bt, bass, gain=0.26)
    return music


def synth_music_and_sfx(
    meta: dict[str, Any],
    ffmpeg_bin: str | None = None,
    voice_path: Path | None = None,
    bg_music_path: Path | None = None,
) -> Path:
    rng = np.random.default_rng(1000 + int(meta.get("episode_number", 1)))
    total_dur = meta["total_duration"]
    n_samp = int(round(total_dur * SR))
    shots = meta["shots"]
    ff = ffmpeg_bin or find_ffmpeg()

    resolved_bg = resolve_bg_music_path(bg_music_path=bg_music_path, ffmpeg_bin=ff)
    if resolved_bg is not None:
        music = _load_bg_music_stereo(resolved_bg, n_samp, ff)
    else:
        music = _synth_procedural_music(meta, n_samp, rng)

    sfx = np.zeros((n_samp, 2), dtype=np.float32)

    # Synced Foley SFX per shot cue
    for s in shots:
        cue = s.get("sfx", "pop")
        t0 = s["shot_start"]
        sp0 = s["speech_start"]

        if cue == "whoosh":
            wt = np.linspace(0, 0.24, int(SR * 0.24), dtype=np.float32)
            wh = _lowpass(rng.normal(0, 1, len(wt)).astype(np.float32), 2600.0)
            wh *= np.maximum(0.0, np.sin(np.pi * wt / 0.24)) ** 2
            _add_stereo(sfx, t0, wh, gain=0.45)

        elif cue == "clock_tick":
            for k in range(4):
                tk = np.linspace(0, 0.045, int(SR * 0.045), dtype=np.float32)
                tick = np.sin(2 * np.pi * (1450 if k % 2 == 0 else 1120) * tk) * np.exp(-tk * 80)
                _add_stereo(sfx, sp0 + k * 0.48, tick, gain=0.38, pan=(-0.15 if k % 2 == 0 else 0.15))

        elif cue == "footsteps":
            for k in range(5):
                ft = np.linspace(0, 0.08, int(SR * 0.08), dtype=np.float32)
                step = (
                    np.sin(2 * np.pi * (160 * np.exp(-ft * 28) + 60) * ft)
                    + 0.4 * _lowpass(rng.normal(0, 1, len(ft)).astype(np.float32), 1400.0)
                ) * np.exp(-ft * 36)
                _add_stereo(sfx, sp0 + k * 0.28, step, gain=0.42, pan=(-0.2 if k % 2 == 0 else 0.2))

        elif cue == "gasp":
            gt = np.linspace(0, 0.35, int(SR * 0.35), dtype=np.float32)
            thump = np.sin(2 * np.pi * (95 * np.exp(-gt * 10) + 38) * gt) * np.exp(-gt * 9)
            _add_stereo(sfx, t0 + 0.05, thump, gain=0.55)

        elif cue == "bell":
            bt_arr = np.linspace(0, 0.65, int(SR * 0.65), dtype=np.float32)
            bell = (np.sin(2 * np.pi * 880 * bt_arr) + 0.5 * np.sin(2 * np.pi * 1760 * bt_arr)) * np.exp(-bt_arr * 5.5)
            _add_stereo(sfx, t0 + 0.08, bell, gain=0.42)

        elif cue in ("alarm", "alarm_clock"):
            at = np.linspace(0, 0.90, int(SR * 0.90), dtype=np.float32)
            al = np.sin(2 * np.pi * (720 + 220 * np.sin(2 * np.pi * 5.0 * at)) * at) * np.exp(-at * 1.4) * 0.28
            _add_stereo(sfx, t0 + 0.05, al, gain=0.45)

        elif cue == "spark":
            st = np.linspace(0, 0.35, int(SR * 0.35), dtype=np.float32)
            sp = rng.normal(0, 1, len(st)).astype(np.float32) * np.exp(-st * 11) * 0.45
            _add_stereo(sfx, sp0 + 0.15, sp, gain=0.45)

        elif cue == "pop":
            pt = np.linspace(0, 0.09, int(SR * 0.09), dtype=np.float32)
            pop = np.sin(2 * np.pi * (420 + 480 * np.exp(-pt * 38)) * pt) * np.exp(-pt * 32)
            _add_stereo(sfx, t0 + 0.05, pop, gain=0.32)

        elif cue == "pop_ding":
            dt_arr = np.linspace(0, 0.55, int(SR * 0.55), dtype=np.float32)
            ding = (np.sin(2 * np.pi * 1318.5 * dt_arr) + 0.4 * np.sin(2 * np.pi * 2637.0 * dt_arr)) * np.exp(-dt_arr * 7.5)
            _add_stereo(sfx, max(0.0, s["speech_end"] - 0.12), ding, gain=0.55)

        elif cue == "unplug":
            # Rubber detent tug + sharp plug-pop + faint electrical crackle
            ut = np.linspace(0, 0.34, int(SR * 0.34), dtype=np.float32)
            tug = _lowpass(rng.normal(0, 1, len(ut)).astype(np.float32), 1800.0) * np.exp(-ut * 14) * 0.35
            pop_f = np.sin(2 * np.pi * (560 * np.exp(-ut * 24) + 120) * ut) * np.exp(-ut * 20) * 0.65
            snap = np.roll(rng.normal(0, 1, len(ut)).astype(np.float32) * np.exp(-ut * 35) * 0.55, int(SR * 0.10))
            _add_stereo(sfx, sp0 + 0.08, tug + pop_f + snap, gain=0.65)

        elif cue == "click":
            ct = np.linspace(0, 0.06, int(SR * 0.06), dtype=np.float32)
            clk = (np.sin(2 * np.pi * 2400 * ct) + 0.6 * np.sin(2 * np.pi * 1150 * ct)) * np.exp(-ct * 90)
            _add_stereo(sfx, sp0 + 0.04, clk, gain=0.48)

        elif cue == "bass_drop":
            bt_arr = np.linspace(0, 0.48, int(SR * 0.48), dtype=np.float32)
            sub = np.tanh(1.6 * np.sin(2 * np.pi * (115 * np.exp(-bt_arr * 6.5) + 36) * bt_arr)) * np.exp(-bt_arr * 4.5)
            _add_stereo(sfx, t0 + 0.02, sub, gain=0.62)

        elif cue == "laser":
            lt = np.linspace(0, 0.28, int(SR * 0.28), dtype=np.float32)
            las = np.sin(2 * np.pi * (1850 * np.exp(-lt * 8.5) + 220) * lt) * np.exp(-lt * 10)
            _add_stereo(sfx, sp0 + 0.05, las, gain=0.45)

        elif cue == "shrink":
            st = np.linspace(0, 0.42, int(SR * 0.42), dtype=np.float32)
            sh = np.sin(2 * np.pi * (1400 * np.exp(-st * 4.5) + 180) * st) * np.exp(-st * 5)
            _add_stereo(sfx, sp0 + 0.05, sh, gain=0.48)

        elif cue == "door_slam":
            dt_arr = np.linspace(0, 0.26, int(SR * 0.26), dtype=np.float32)
            thud = (np.sin(2 * np.pi * (110 * np.exp(-dt_arr * 14) + 42) * dt_arr) + 0.35 * _lowpass(rng.normal(0, 1, len(dt_arr)).astype(np.float32), 1100.0)) * np.exp(-dt_arr * 13)
            _add_stereo(sfx, t0 + 0.04, thud, gain=0.58)

        elif cue == "cat_meow":
            mt = np.linspace(0, 0.42, int(SR * 0.42), dtype=np.float32)
            f0 = 620.0 + 300.0 * np.sin(np.pi * np.clip(mt / 0.34, 0.0, 1.0)) - 140.0 * (mt / 0.42)
            vib = 18.0 * np.sin(2 * np.pi * 16.0 * mt)
            meow = (np.sin(2 * np.pi * (f0 + vib) * mt) + 0.35 * np.sin(4 * np.pi * f0 * mt)) * np.sin(np.pi * mt / 0.42) * np.exp(-mt * 2.1)
            _add_stereo(sfx, sp0 + 0.06, meow, gain=0.38)

        elif cue == "cat_hiss":
            ht = np.linspace(0, 0.46, int(SR * 0.46), dtype=np.float32)
            raw_h = rng.normal(0, 1, len(ht)).astype(np.float32)
            hiss = (_lowpass(raw_h, 6200.0) - _lowpass(raw_h, 1600.0)) * np.sin(np.pi * np.clip(ht / 0.14, 0.0, 0.5)) * np.exp(-ht * 4.8)
            _add_stereo(sfx, sp0 + 0.04, hiss, gain=0.52)

        elif cue == "hatch_creak":
            ct = np.linspace(0, 0.58, int(SR * 0.58), dtype=np.float32)
            creak_f = 185.0 + 135.0 * np.sin(2 * np.pi * 2.2 * ct) + 40.0 * np.sin(2 * np.pi * 19.0 * ct)
            creak = (np.tanh(2.2 * np.sin(2 * np.pi * creak_f * ct)) * 0.45 + 0.25 * _lowpass(rng.normal(0, 1, len(ct)).astype(np.float32), 1300.0)) * np.exp(-ct * 2.8)
            _add_stereo(sfx, t0 + 0.05, creak, gain=0.46)

        elif cue == "factory_hum":
            ft = np.linspace(0, 0.95, int(SR * 0.95), dtype=np.float32)
            env_f = np.sin(np.pi * ft / 0.95)
            hum = (
                0.55 * np.sin(2 * np.pi * 58.0 * ft)
                + 0.30 * np.sin(2 * np.pi * 116.0 * ft)
                + 0.15 * np.sin(2 * np.pi * 174.0 * ft) * (0.65 + 0.35 * np.sin(2 * np.pi * 6.0 * ft))
            ) * env_f
            _add_stereo(sfx, t0 + 0.02, hum, gain=0.42)

        elif cue == "intercom":
            it = np.linspace(0, 0.44, int(SR * 0.44), dtype=np.float32)
            beep = np.sin(2 * np.pi * 1380.0 * it) * np.exp(-it * 24) * 0.55
            raw_s = rng.normal(0, 1, len(it)).astype(np.float32)
            squelch = (_lowpass(raw_s, 3200.0) - _lowpass(raw_s, 900.0)) * np.exp(-it * 6.5) * 0.45
            _add_stereo(sfx, t0 + 0.02, beep + squelch, gain=0.52)

        elif cue == "fire_crackle":
            ft = np.linspace(0, 0.72, int(SR * 0.72), dtype=np.float32)
            flame = _lowpass(rng.normal(0, 1, len(ft)).astype(np.float32), 750.0) * 0.35 * np.sin(np.pi * ft / 0.72)
            snaps = np.zeros_like(ft)
            for idx_k in rng.integers(0, max(1, len(ft) - 600), size=9):
                sp_t = np.linspace(0, 0.012, min(576, len(ft) - idx_k), dtype=np.float32)
                snaps[idx_k:idx_k + len(sp_t)] += rng.normal(0, 1, len(sp_t)).astype(np.float32) * np.exp(-sp_t * 280) * 0.85
            _add_stereo(sfx, t0 + 0.04, flame + snaps, gain=0.48)

        elif cue == "glass_break":
            gt = np.linspace(0, 0.52, int(SR * 0.52), dtype=np.float32)
            raw_g = rng.normal(0, 1, len(gt)).astype(np.float32)
            shatter = (raw_g - _lowpass(raw_g, 2100.0)) * np.exp(-gt * 9.5) * 0.65
            shards = (np.sin(2 * np.pi * 3150 * gt) + 0.7 * np.sin(2 * np.pi * 4680 * gt)) * np.exp(-gt * 11.0) * 0.45
            _add_stereo(sfx, sp0 + 0.05, shatter + shards, gain=0.56)

        elif cue == "coin_clink":
            ct = np.linspace(0, 0.30, int(SR * 0.30), dtype=np.float32)
            coin = (0.5 * np.sin(2 * np.pi * 2460 * ct) + 0.4 * np.sin(2 * np.pi * 3720 * ct) + 0.25 * np.sin(2 * np.pi * 5180 * ct)) * np.exp(-ct * 14.0)
            _add_stereo(sfx, sp0 + 0.06, coin, gain=0.45)

        elif cue == "thunder_wind":
            wt = np.linspace(0, 0.90, int(SR * 0.90), dtype=np.float32)
            wind = _lowpass(rng.normal(0, 1, len(wt)).astype(np.float32), 950.0) * np.sin(np.pi * wt / 0.90) * 0.42
            rumble = np.tanh(1.4 * np.sin(2 * np.pi * (64.0 * np.exp(-wt * 2.0) + 34.0) * wt)) * np.exp(-wt * 2.4) * 0.52
            _add_stereo(sfx, t0 + 0.03, wind + rumble, gain=0.55)

        elif cue == "warm_chime":
            ct = np.linspace(0, 0.80, int(SR * 0.80), dtype=np.float32)
            chime = np.zeros_like(ct)
            for j, f_note in enumerate((523.25, 659.25, 783.99, 1046.50)):
                delay_i = int(j * 0.065 * SR)
                if delay_i < len(ct):
                    nt = ct[: len(ct) - delay_i]
                    chime[delay_i:] += np.sin(2 * np.pi * f_note * nt) * np.exp(-nt * 4.5) * 0.35
            _add_stereo(sfx, t0 + 0.04, chime, gain=0.48)

    # Smooth ducking under speech + Act 3-5 tension swell + 0.35s pre-reveal silence cuts
    speech_mask = np.zeros(n_samp, dtype=np.float32)
    tension_mask = np.ones(n_samp, dtype=np.float32)
    for idx_s, s in enumerate(shots):
        i0 = max(0, int((s["speech_start"] - 0.08) * SR))
        i1 = min(n_samp, int((s["speech_end"] + 0.12) * SR))
        speech_mask[i0:i1] = 1.0
        act_no = int(s.get("act") or min(6, 1 + (idx_s * 6) // max(1, len(shots))))
        mood_s = str(s.get("mood") or "curious")
        if act_no in (3, 4, 5) or mood_s in ("tense", "panic", "chase", "reveal"):
            si0 = max(0, int(s["shot_start"] * SR))
            si1 = min(n_samp, int(s["shot_end"] * SR))
            tension_mask[si0:si1] = 1.38 if act_no == 5 or mood_s == "panic" else 1.24

    win = int(SR * 0.24)
    smooth = np.convolve(speech_mask, np.ones(win, dtype=np.float32) / win, mode="same")
    ten_win = int(SR * 0.45)
    ten_smooth = np.convolve(tension_mask, np.ones(ten_win, dtype=np.float32) / ten_win, mode="same")

    # 0.35s pre-reveal music drop right before key reveal / intercom / unplug shock beats
    reveal_dip = np.ones(n_samp, dtype=np.float32)
    last_dip_t = -99.0
    dip_count = 0
    ramp_n = int(SR * 0.03)
    for idx_s, s in enumerate(shots):
        act_no = int(s.get("act") or min(6, 1 + (idx_s * 6) // max(1, len(shots))))
        t_cut = float(s.get("speech_start", s["shot_start"])) + 0.02
        is_shock = (
            act_no >= 2
            and t_cut > 6.0
            and (
                str(s.get("mood") or "") == "reveal"
                or str(s.get("sfx") or "") in ("intercom", "unplug", "bass_drop", "glass_break")
            )
        )
        if is_shock and dip_count < 4 and (t_cut - last_dip_t) >= 8.0:
            d0 = max(0, int((t_cut - 0.35) * SR))
            d1 = min(n_samp, int(t_cut * SR))
            if d1 - d0 > ramp_n * 2:
                env_dip = np.full(d1 - d0, 0.02, dtype=np.float32)
                env_dip[:ramp_n] = np.linspace(1.0, 0.02, ramp_n, dtype=np.float32)
                env_dip[-ramp_n:] = np.linspace(0.02, 1.0, ramp_n, dtype=np.float32)
                reveal_dip[d0:d1] = np.minimum(reveal_dip[d0:d1], env_dip)
                last_dip_t = t_cut
                dip_count += 1

    # Hold exact 1.0x gain during active speech, breathe gently in pauses, and swell during Acts 3-5
    duck_curve = (1.16 - 0.16 * np.clip(smooth, 0.0, 1.0)) * ten_smooth * reveal_dip
    music_ducked = music * duck_curve[:, None]

    voice_rms = _measure_active_voice_rms(voice_path, meta)
    target_bg_rms = voice_rms * (10.0 ** (BG_MUSIC_RELATIVE_DB / 20.0))
    active_sel = speech_mask > 0.5
    if active_sel.any():
        cur_bg_rms = float(np.sqrt(np.mean(np.square(music_ducked[active_sel], dtype=np.float64))))
    else:
        cur_bg_rms = float(np.sqrt(np.mean(np.square(music_ducked, dtype=np.float64))))
    if cur_bg_rms > 1e-6:
        music_ducked = music_ducked * np.float32(target_bg_rms / cur_bg_rms)
    music_ducked = np.clip(music_ducked, -0.35, 0.35)

    bg_label = resolved_bg.name if resolved_bg is not None else "procedural_synth"
    print(
        f"Background music: {bg_label} "
        f"(voice_rms={20.0 * np.log10(max(voice_rms, 1e-6)):.1f} dBFS, "
        f"bg_rms={20.0 * np.log10(max(target_bg_rms, 1e-6)):.1f} dBFS, "
        f"rel={BG_MUSIC_RELATIVE_DB:+.1f} dB)"
    )

    bed = music_ducked + sfx * 0.50
    fade_out = min(len(bed), int(SR * 0.30))
    bed[-fade_out:] *= np.linspace(1, 0, fade_out, dtype=np.float32)[:, None]

    bed_path = WORK_DIR / "tmp_audio/music_sfx.wav"
    bed_path.parent.mkdir(parents=True, exist_ok=True)
    write_wav_stereo(bed_path, bed)
    return bed_path


def mix_master(meta: dict[str, Any], voice_path: Path, bed_path: Path, ffmpeg_bin: str) -> Path:
    out_wav = WORK_DIR / "master_audio.wav"
    dur = meta["total_duration"]
    fc = (
        f"[0:a]aresample=48000,apad=whole_dur={dur}[v];"
        f"[1:a]aresample=48000,atrim=0:{dur}[b];"
        "[v][b]amix=inputs=2:duration=first:weights=1.0 1.0:normalize=0,"
        f"loudnorm=I=-14:TP=-1.5:LRA=7,alimiter=limit=0.92:attack=3:release=50,atrim=0:{dur}[out]"
    )
    subprocess.run(
        [
            ffmpeg_bin,
            "-y",
            "-i",
            str(voice_path),
            "-i",
            str(bed_path),
            "-filter_complex",
            fc,
            "-map",
            "[out]",
            "-ar",
            str(SR),
            "-ac",
            "2",
            "-c:a",
            "pcm_s16le",
            str(out_wav),
        ],
        check=True,
        capture_output=True,
        creationflags=(subprocess.CREATE_NO_WINDOW if sys.platform == "win32" else 0),
    )
    print(f"Mastered audio (-14 LUFS) -> {out_wav}")
    return out_wav


def _fmt_ass_time(t: float) -> str:
    t = max(0.0, t)
    h = int(t // 3600)
    m = int((t % 3600) // 60)
    s = t % 60.0
    return f"{h}:{m:02d}:{s:05.2f}"


def build_ass_captions(meta: dict[str, Any]) -> Path:
    """Burn-ready bold high-contrast centered 1-3 word pop-in captions inside YouTube Shorts safe zone."""
    font_name = "Montserrat Black" if (FONTS_DIR / "Montserrat-Black.ttf").exists() else "Arial Black"
    # Shorts safe zone: clear of top 190px, right 190px icon rail, and bottom 480px title/CTA overlay
    header = f"""[Script Info]
Title: {meta['title']}
ScriptType: v4.00+
PlayResX: 1080
PlayResY: 1920
WrapStyle: 2

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: ViralPop,{font_name},84,&H00FFFFFF,&H0000FFFF,&H00000000,&H80000000,-1,0,0,0,100,100,0,0,1,10,3,2,80,190,480,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    lines = []
    for s in meta["shots"]:
        words = s.get("words") or _fallback_word_timings(s["text"], s["speech_end"] - s["speech_start"])
        # Punchy 1-3 word centered chunks (isolates punctuated/long/number hero words)
        i = 0
        while i < len(words):
            w0 = words[i]
            txt0 = w0["word"]
            if (
                i == len(words) - 1
                or txt0.endswith(("!", "?", ".", ","))
                or len(txt0) >= 8
                or any(ch.isdigit() for ch in txt0)
            ):
                group = [w0]
                i += 1
            else:
                group = [w0]
                i += 1
                if i < len(words):
                    w1 = words[i]
                    txt_12 = f"{txt0} {w1['word']}"
                    if len(txt_12) <= 16:
                        group.append(w1)
                        i += 1
                        if (
                            i < len(words)
                            and not w1["word"].endswith(("!", "?", ".", ","))
                            and len(w1["word"]) < 7
                        ):
                            w2 = words[i]
                            txt_123 = f"{txt_12} {w2['word']}"
                            if (
                                len(txt_123) <= 18
                                and not any(ch.isdigit() for ch in w2["word"])
                            ):
                                group.append(w2)
                                i += 1

            t_start = group[0]["start"]
            t_end = max(t_start + 0.14, group[-1]["end"])
            if i < len(words):
                t_end = max(t_end, min(words[i]["start"], t_end + 0.08))
            phrase = " ".join(g["word"] for g in group).upper()
            lines.append(
                f"Dialogue: 0,{_fmt_ass_time(t_start)},{_fmt_ass_time(t_end)},ViralPop,,0,0,0,,{{\\fscx115\\fscy115\\t(0,55,\\fscx100\\fscy100)}}{phrase}"
            )

    ass_path = WORK_DIR / "captions.ass"
    ass_path.write_text(header + "\n".join(lines) + "\n", encoding="utf-8")
    print(f"Generated {len(lines)} bold 1-3 word pop-in captions -> {ass_path}")
    return ass_path


def run_audio_and_captions(
    script_path: Path | None = None,
    fps: float | None = None,
    bg_music_path: Path | None = None,
):
    sp = script_path or (WORK_DIR / "episode_script.json")
    episode = json.loads(sp.read_text(encoding="utf-8"))
    ffmpeg_bin = find_ffmpeg()
    meta, vp = build_voice_and_timeline(episode, ffmpeg_bin, fps=fps)
    bp = synth_music_and_sfx(meta, ffmpeg_bin=ffmpeg_bin, voice_path=vp, bg_music_path=bg_music_path)
    mix_master(meta, vp, bp, ffmpeg_bin)
    build_ass_captions(meta)


def main():
    parser = argparse.ArgumentParser(description="Greyish-wolf Audio & Captions Pipeline")
    parser.add_argument("--script", type=Path, default=WORK_DIR / "episode_script.json")
    parser.add_argument("--fps", type=float, default=FPS)
    parser.add_argument("--bg-music", type=Path, default=None, help="Optional path to background music audio file")
    args = parser.parse_args()
    run_audio_and_captions(args.script, fps=args.fps, bg_music_path=args.bg_music)


if __name__ == "__main__":
    main()
