"""Cross-platform end-to-end orchestrator for Greyish-wolf (@dreamworldstales) daily 60 FPS Shorts."""

from __future__ import annotations

import win_silent  # noqa: E402,F401

import argparse
import json
import os
import platform
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

from audio_and_captions import find_ffmpeg, run_audio_and_captions
from story_generator import commit_episode_to_history, generate_episode
from youtube_uploader import compute_publish_at_ist, is_slot_already_covered, load_youtube_credentials, upload_video

BASE_DIR = Path(__file__).resolve().parent
ASSETS_DIR = BASE_DIR / "assets"
FONTS_DIR = ASSETS_DIR / "fonts"
EPISODES_DIR = BASE_DIR / "episodes"
WORK_DIR = BASE_DIR / "work"
DEFAULT_RENDER_WIDTH = int(os.environ.get("RENDER_WIDTH", "1080") or 1080)
DEFAULT_RENDER_HEIGHT = int(os.environ.get("RENDER_HEIGHT", "1920") or 1920)
DEFAULT_RENDER_FPS = int(round(float(os.environ.get("RENDER_FPS", "60") or 60)))
DEFAULT_RENDER_SAMPLES = int(os.environ["RENDER_SAMPLES"]) if os.environ.get("RENDER_SAMPLES", "").strip() else None
DEFAULT_RENDER_CHUNKS = int(os.environ.get("RENDER_CHUNKS", "1") or 1)


def find_blender() -> str:
    env_bin = os.environ.get("BLENDER_BIN", "").strip()
    if env_bin and Path(env_bin).exists():
        return env_bin
    on_path = shutil.which("blender")
    if on_path:
        return on_path
    candidates = [
        BASE_DIR / "blender-app" / "blender",
        Path("/usr/local/bin/blender"),
        Path("/opt/blender/blender"),
    ]
    if platform.system() == "Windows":
        candidates.extend([
            Path(r"C:\Program Files\Blender Foundation\Blender 5.3\blender.exe"),
            Path(r"C:\Program Files\Blender Foundation\Blender 5.0\blender.exe"),
            Path(r"C:\Program Files\Blender Foundation\Blender 4.5\blender.exe"),
        ])
    for c in candidates:
        if c.exists():
            return str(c)
    raise FileNotFoundError("Blender executable not found. Install Blender or set BLENDER_BIN.")


def slugify(text: str) -> str:
    cleaned = re.sub(r"[^a-z0-9]+", "_", text.lower()).strip("_")
    return cleaned[:48] or "episode"


def detect_video_codec(ffmpeg_bin: str, prefer_nvenc: bool = False) -> tuple[str, list[str]]:
    """Return ('h264_nvenc', args) when driver supports NVENC at runtime, else cleanly fallback to libx264."""
    if prefer_nvenc:
        try:
            probe = subprocess.run(
                [
                    ffmpeg_bin,
                    "-y",
                    "-f",
                    "lavfi",
                    "-i",
                    "color=c=black:s=256x256:d=0.1",
                    "-frames:v",
                    "1",
                    "-pix_fmt",
                    "yuv420p",
                    "-c:v",
                    "h264_nvenc",
                    "-f",
                    "null",
                    "-",
                ],
                capture_output=True,
                text=True,
                timeout=10,
                creationflags=(subprocess.CREATE_NO_WINDOW if sys.platform == "win32" else 0),
            )
            if probe.returncode == 0:
                return "h264_nvenc", ["-c:v", "h264_nvenc", "-preset", "p5", "-rc", "vbr", "-cq", "20"]
        except Exception:
            pass
    preset = "medium" if os.environ.get("CI") else "slow"
    return "libx264", ["-c:v", "libx264", "-preset", preset, "-crf", "17"]


def _wrap_linux_headless(cmd: list[str], width: int | None = None, height: int | None = None) -> list[str]:
    """Automatically wrap Blender commands with xvfb-run when executing headless on Linux without DISPLAY."""
    if platform.system() == "Linux" and not os.environ.get("DISPLAY"):
        xvfb = shutil.which("xvfb-run")
        if xvfb:
            sw = max(720, int(width or 720))
            sh = max(1280, int(height or 1280))
            return [xvfb, "-a", f"--server-args=-screen 0 {sw}x{sh}x24", *cmd]
    return cmd


def _cloud_subprocess_env(workers: int) -> dict[str, str]:
    """Set deterministic Mesa LLVMpipe env without thread oversubscription across parallel shards."""
    merged = os.environ.copy()
    if platform.system() == "Linux":
        cores = os.cpu_count() or 4
        per_shard = max(1, cores // max(1, int(workers)))
        merged.setdefault("LIBGL_ALWAYS_SOFTWARE", "1")
        merged.setdefault("GALLIUM_DRIVER", "llvmpipe")
        merged.setdefault("MESA_GL_VERSION_OVERRIDE", "4.5")
        merged["LP_NUM_THREADS"] = str(per_shard)
        merged["OMP_NUM_THREADS"] = str(per_shard)
    return merged


def run_blender_render(
    blender_bin: str,
    engine: str,
    workers: int,
    preview: bool,
    benchmark: bool,
    samples: int | None,
    fps: int | None,
    width: int | None,
    height: int | None,
    gpu_backend: str | None,
    revise_shots: str | None = None,
    patch_changed: bool = False,
    cloud_mode: bool = False,
):
    script_py = str(BASE_DIR / "blender_director.py")
    base_cmd = [blender_bin, "-b"]
    if gpu_backend:
        base_cmd.extend(["--gpu-backend", gpu_backend])
    base_cmd.extend(["-P", script_py, "--", "--engine", engine])
    if cloud_mode:
        base_cmd.append("--cloud")
    if width is not None:
        base_cmd.extend(["--width", str(int(width))])
    if height is not None:
        base_cmd.extend(["--height", str(int(height))])
    if fps is not None:
        base_cmd.extend(["--fps", str(int(fps))])
    if samples is not None:
        base_cmd.extend(["--samples", str(samples)])

    _win_cf = subprocess.CREATE_NO_WINDOW if sys.platform == "win32" else 0
    proc_env = _cloud_subprocess_env(workers if (workers > 1 and not preview and not benchmark and not revise_shots and not patch_changed) else 1)

    if preview:
        subprocess.run(_wrap_linux_headless(base_cmd + ["--preview"], width, height), check=True, env=proc_env, creationflags=_win_cf)
        return

    if benchmark:
        subprocess.run(_wrap_linux_headless(base_cmd + ["--benchmark"], width, height), check=True, env=proc_env, creationflags=_win_cf)
        return

    # Scene-level V1 -> V2 patch modes preserve untouched frames in work/tmp_frames
    if revise_shots:
        subprocess.run(_wrap_linux_headless(base_cmd + ["--shots", revise_shots], width, height), check=True, env=proc_env, creationflags=_win_cf)
        return

    if patch_changed:
        subprocess.run(_wrap_linux_headless(base_cmd + ["--patch-changed"], width, height), check=True, env=proc_env, creationflags=_win_cf)
        return

    timeline = json.loads((WORK_DIR / "timeline.json").read_text(encoding="utf-8"))
    total_frames = int(timeline["total_frames"])

    # Clean old tmp_frames before full V1 render
    frames_dir = WORK_DIR / "tmp_frames"
    if frames_dir.exists():
        shutil.rmtree(frames_dir)
    frames_dir.mkdir(parents=True, exist_ok=True)

    if workers <= 1:
        extra = ["--start", "0", "--end", str(total_frames - 1)]
        if samples is None or engine == "auto":
            extra.insert(0, "--calibrate")
        subprocess.run(
            _wrap_linux_headless(base_cmd + extra, width, height),
            check=True,
            env=proc_env,
            creationflags=_win_cf,
        )
        return

    cal_engine = engine
    cal_samples = samples
    # Skip redundant benchmark pass when explicit engine & samples are already locked (saves ~20s + extra scene build on CI)
    if samples is None or engine == "auto":
        bench_proc = subprocess.run(
            _wrap_linux_headless(base_cmd + ["--benchmark"], width, height),
            capture_output=True,
            text=True,
            check=True,
            env=proc_env,
            creationflags=_win_cf,
        )
        print(bench_proc.stdout)
        if "switching to BLENDER_EEVEE" in bench_proc.stdout:
            cal_engine = "eevee"
        m = re.search(r"AUTO-CALIBRATED (?:CYCLES|EEVEE) samples: \d+ -> (\d+)", bench_proc.stdout)
        if m:
            cal_samples = int(m.group(1))

    shard_cmd = [blender_bin, "-b"]
    if gpu_backend:
        shard_cmd.extend(["--gpu-backend", gpu_backend])
    shard_cmd.extend(["-P", script_py, "--", "--engine", cal_engine])
    if cloud_mode:
        shard_cmd.append("--cloud")
    if width is not None:
        shard_cmd.extend(["--width", str(int(width))])
    if height is not None:
        shard_cmd.extend(["--height", str(int(height))])
    if fps is not None:
        shard_cmd.extend(["--fps", str(int(fps))])
    if cal_samples is not None:
        shard_cmd.extend(["--samples", str(cal_samples)])

    chunk = (total_frames + workers - 1) // workers
    procs = []
    for wi in range(workers):
        s_idx = wi * chunk
        e_idx = min(total_frames - 1, (wi + 1) * chunk - 1)
        if s_idx > e_idx:
            continue
        log_p = WORK_DIR / f"blender_worker_{wi}.log"
        lf = open(log_p, "w", encoding="utf-8")
        p = subprocess.Popen(
            _wrap_linux_headless(shard_cmd + ["--start", str(s_idx), "--end", str(e_idx)], width, height),
            stdout=lf,
            stderr=subprocess.STDOUT,
            env=proc_env,
            creationflags=(subprocess.CREATE_NO_WINDOW if sys.platform == "win32" else 0),
        )
        procs.append((wi, p, lf, log_p))
        print(f"Started Blender worker #{wi}: frames [{s_idx}..{e_idx}] -> {log_p.name}")

    failed = False
    for wi, p, lf, log_p in procs:
        rc = p.wait()
        lf.close()
        if rc != 0:
            print(f"Worker #{wi} failed with exit code {rc}! Tail of {log_p.name}:")
            print("\n".join(log_p.read_text(encoding="utf-8", errors="ignore").splitlines()[-30:]))
            failed = True
    if failed:
        raise RuntimeError("One or more parallel Blender render workers failed.")


def _infer_render_size(render_width: int | None, render_height: int | None) -> tuple[int, int]:
    if render_width and render_height:
        return int(render_width), int(render_height)
    first_frame = WORK_DIR / "tmp_frames" / "frame_0000.jpg"
    if first_frame.is_file():
        try:
            from PIL import Image

            with Image.open(first_frame) as im:
                return int(im.width), int(im.height)
        except Exception:
            pass
    return int(DEFAULT_RENDER_WIDTH), int(DEFAULT_RENDER_HEIGHT)


def resolve_clean_gag_clip(
    gag_cfg: dict,
    width: int,
    height: int,
    fps: float,
    ffmpeg_bin: str,
) -> Path | None:
    """Locate or prepare clean caption-free gag clip (preferring exact matching resolution/FPS)."""
    if not gag_cfg or not gag_cfg.get("enabled"):
        return None
    gags_dir = ASSETS_DIR / "gags"
    clean_720 = gags_dir / "backrooms_crab_rave_clean_720p30.mp4"
    clean_1080 = gags_dir / "backrooms_crab_rave_clean.mp4"
    raw_mp4 = gags_dir / "backrooms_crab_rave_raw.mp4"

    if width == 720 and height == 1280 and abs(fps - 30.0) <= 0.5 and clean_720.is_file() and clean_720.stat().st_size > 0:
        return clean_720
    if clean_1080.is_file() and clean_1080.stat().st_size > 0:
        return clean_1080
    cfg_rel = gag_cfg.get("clip_path")
    if cfg_rel and (BASE_DIR / str(cfg_rel)).is_file():
        return BASE_DIR / str(cfg_rel)

    win_cf = subprocess.CREATE_NO_WINDOW if sys.platform == "win32" else 0
    if not raw_mp4.is_file():
        yt_dlp_bin = shutil.which("yt-dlp")
        if yt_dlp_bin:
            gags_dir.mkdir(parents=True, exist_ok=True)
            try:
                subprocess.run(
                    [
                        yt_dlp_bin,
                        "--no-playlist",
                        "-f",
                        "232+234/bestvideo+bestaudio/best",
                        "--merge-output-format",
                        "mp4",
                        "--ffmpeg-location",
                        str(Path(ffmpeg_bin).parent),
                        "-o",
                        str(gags_dir / "backrooms_crab_rave_raw.%(ext)s"),
                        "https://youtu.be/sBCcDXbyPt4",
                    ],
                    check=True,
                    capture_output=True,
                    timeout=90,
                    creationflags=win_cf,
                )
            except Exception:
                pass
    if raw_mp4.is_file():
        gags_dir.mkdir(parents=True, exist_ok=True)
        subprocess.run(
            [
                ffmpeg_bin,
                "-y",
                "-ss",
                "5.70",
                "-t",
                "5.20",
                "-i",
                str(raw_mp4),
                "-vf",
                "crop=304:540:208:368,scale=1080:1920:flags=lanczos,setsar=1,fps=60",
                "-af",
                "loudnorm=I=-14:TP=-1.5:LRA=7,aresample=48000,afade=t=in:st=0:d=0.05,afade=t=out:st=4.90:d=0.30",
                "-c:v",
                "libx264",
                "-preset",
                "slow",
                "-crf",
                "17",
                "-r",
                "60",
                "-pix_fmt",
                "yuv420p",
                "-c:a",
                "aac",
                "-ar",
                "48000",
                "-ac",
                "2",
                "-b:a",
                "192k",
                "-movflags",
                "+faststart",
                str(clean_1080),
            ],
            check=True,
            capture_output=True,
            creationflags=win_cf,
        )
        if clean_1080.is_file():
            return clean_1080
    return None


def mux_and_burn_captions(
    ffmpeg_bin: str,
    episode: dict,
    timeline: dict,
    version_tag: str | None = None,
    out_name: str | None = None,
    expected_fps: float | None = None,
    prefer_nvenc: bool = False,
    out_path_override: Path | None = None,
    render_width: int | None = None,
    render_height: int | None = None,
) -> Path:
    EPISODES_DIR.mkdir(parents=True, exist_ok=True)
    tl_fps = float(timeline.get("fps", 0))
    target_fps = float(expected_fps if expected_fps is not None else tl_fps or DEFAULT_RENDER_FPS)
    if abs(tl_fps - target_fps) > 0.05:
        raise ValueError(f"FPS sync mismatch: timeline.json has {tl_fps} fps, expected {target_fps}")
    fps_str = str(int(round(target_fps)))
    if out_path_override is not None:
        out_mp4 = out_path_override
        out_mp4.parent.mkdir(parents=True, exist_ok=True)
    elif out_name:
        out_mp4 = EPISODES_DIR / out_name
    else:
        ep_num = int(episode["episode_number"])
        slug = slugify(episode["title"].replace("#Shorts", ""))
        suffix = f"_{version_tag}" if version_tag else ""
        out_mp4 = EPISODES_DIR / f"ep_{ep_num:04d}_{slug}{suffix}.mp4"
    dur = float(timeline["total_duration"])

    w_val, h_val = _infer_render_size(render_width, render_height)
    gag_cfg = episode.get("end_gag") or timeline.get("end_gag") or {}
    gag_clip = resolve_clean_gag_clip(gag_cfg, w_val, h_val, target_fps, ffmpeg_bin)
    story_target = out_mp4.with_name(f".pre_gag_{out_mp4.name}") if gag_clip is not None else out_mp4

    codec_name, codec_args = detect_video_codec(ffmpeg_bin, prefer_nvenc=prefer_nvenc)

    # Run inside WORK_DIR with relative paths so ASS drive-letter colons never break on Windows or Linux
    fonts_rel = os.path.relpath(FONTS_DIR, WORK_DIR).replace("\\", "/")
    story_rel = os.path.relpath(story_target, WORK_DIR).replace("\\", "/")

    cmd = [
        ffmpeg_bin,
        "-y",
        "-framerate",
        fps_str,
        "-start_number",
        "0",
        "-i",
        "tmp_frames/frame_%04d.jpg",
        "-i",
        "master_audio.wav",
        "-vf",
        f"ass=captions.ass:fontsdir={fonts_rel}",
        *codec_args,
        "-r",
        fps_str,
        "-pix_fmt",
        "yuv420p",
        "-c:a",
        "aac",
        "-ar",
        "48000",
        "-ac",
        "2",
        "-b:a",
        "192k",
        "-t",
        f"{dur:.4f}",
        "-movflags",
        "+faststart",
        story_rel,
    ]
    print(f"Muxing {fps_str} FPS video ({codec_name}) + burned captions + -14 LUFS audio -> {story_target}")
    win_cf = subprocess.CREATE_NO_WINDOW if sys.platform == "win32" else 0
    subprocess.run(
        cmd,
        cwd=str(WORK_DIR),
        check=True,
        creationflags=win_cf,
    )

    if gag_clip is not None and story_target != out_mp4:
        print(f"Appending clean caption-free gag clip ({gag_clip.name}) -> {out_mp4}")
        fc = (
            f"[0:v]scale={w_val}:{h_val}:flags=lanczos,setsar=1,fps={fps_str},format=yuv420p[v0];"
            f"[1:v]scale={w_val}:{h_val}:flags=lanczos:force_original_aspect_ratio=increase,"
            f"crop={w_val}:{h_val},setsar=1,fps={fps_str},format=yuv420p[v1];"
            "[0:a]aresample=48000,aformat=sample_fmts=fltp:channel_layouts=stereo[a0];"
            "[1:a]aresample=48000,aformat=sample_fmts=fltp:channel_layouts=stereo[a1];"
            "[v0][a0][v1][a1]concat=n=2:v=1:a=1[outv][outa]"
        )
        concat_cmd = [
            ffmpeg_bin,
            "-y",
            "-i",
            str(story_target),
            "-i",
            str(gag_clip),
            "-filter_complex",
            fc,
            "-map",
            "[outv]",
            "-map",
            "[outa]",
            *codec_args,
            "-r",
            fps_str,
            "-pix_fmt",
            "yuv420p",
            "-c:a",
            "aac",
            "-ar",
            "48000",
            "-ac",
            "2",
            "-b:a",
            "192k",
            "-movflags",
            "+faststart",
            str(out_mp4),
        ]
        try:
            subprocess.run(concat_cmd, cwd=str(BASE_DIR), check=True, creationflags=win_cf)
        finally:
            story_target.unlink(missing_ok=True)

    # Verify final MP4 metadata via ffmpeg -i (works identically without ffprobe)
    probe = subprocess.run(
        [ffmpeg_bin, "-i", str(out_mp4)],
        capture_output=True,
        text=True,
        creationflags=(subprocess.CREATE_NO_WINDOW if sys.platform == "win32" else 0),
    )
    for line in probe.stderr.splitlines():
        if any(k in line for k in ("Duration:", "Stream #", "Input #")):
            print("FFMPEG VERIFY:", line.strip())
    return out_mp4


def cleanup_temp():
    for sub in ("tmp_frames", "tmp_audio"):
        p = WORK_DIR / sub
        if p.exists():
            shutil.rmtree(p, ignore_errors=True)


def main():
    parser = argparse.ArgumentParser(description="Greyish-wolf (@dreamworldstales) Hybrid GPU / Cloud 9:16 Pipeline")
    parser.add_argument("--engine", choices=["auto", "cycles", "eevee"], default="auto")
    parser.add_argument("--cloud", action="store_true", help="Enable headless Linux CPU fast preset (540x960@24fps, 1 sample, 4 shards, no SSS/Bloom)")
    parser.add_argument("--workers", type=int, default=DEFAULT_RENDER_CHUNKS)
    parser.add_argument("--chunks", type=int, default=None, help="Alias for parallel render chunks (RENDER_CHUNKS)")
    parser.add_argument("--width", type=int, default=DEFAULT_RENDER_WIDTH, help="Render width (RENDER_WIDTH)")
    parser.add_argument("--height", type=int, default=DEFAULT_RENDER_HEIGHT, help="Render height (RENDER_HEIGHT)")
    parser.add_argument("--fps", type=int, default=DEFAULT_RENDER_FPS, help="Render FPS (defaults to RENDER_FPS env or 60)")
    parser.add_argument("--samples", type=int, default=DEFAULT_RENDER_SAMPLES, help="Render samples (defaults to RENDER_SAMPLES env)")
    parser.add_argument("--gpu-backend", type=str, default=None, help="Optional Blender --gpu-backend (e.g. opengl)")
    parser.add_argument("--prefer-nvenc", action="store_true", help="Use h264_nvenc hardware encoder if supported, else libx264")
    parser.add_argument("--skip-if-slot-covered", action="store_true", help="Exit cleanly if upcoming 4h IST slot was already uploaded (e.g. by PC worker)")
    parser.add_argument("--preview", action="store_true", help="Render 6 preview frames across sets and exit")
    parser.add_argument("--benchmark", action="store_true", help="Run 10-frame render speed benchmark and exit")
    parser.add_argument("--revise-shots", type=str, default=None, help="Re-render only comma-separated shots (e.g. 03,07) for V1->V2")
    parser.add_argument("--patch-changed", action="store_true", help="Re-render only shots changed vs work/shot_manifest.json")
    parser.add_argument("--reassemble-only", action="store_true", help="Skip Blender and re-mux existing frames with captions/audio")
    parser.add_argument("--rebuild-audio", action="store_true", help="Regenerate TTS/audio/captions during a V1->V2 revision")
    parser.add_argument("--version", type=str, default=None, help="Optional output tag (e.g. v3)")
    parser.add_argument("--out-name", type=str, default=None, help="Optional exact MP4 filename inside episodes/")
    parser.add_argument("--premise", type=str, default=None, help="Optional story premise_id (e.g. word_limit_100)")
    parser.add_argument("--episode-number", type=int, default=None, help="Optional episode number override")
    parser.add_argument("--skip-upload", action="store_true", help="Build full MP4 without uploading to YouTube")
    parser.add_argument("--dry-run-upload", action="store_true", help="Validate YouTube upload payload without uploading")
    parser.add_argument("--verify-qa", action="store_true", help="Run strict review_frames QA gate before upload")
    parser.add_argument("--skip-qa", action="store_true", help="Bypass strict pre-upload QA check (debug only)")
    parser.add_argument("--learn", action="store_true", help="Run episode_learner before story generation")
    parser.add_argument("--keep-temp", action="store_true", help="Do not delete tmp_frames/tmp_audio after mux")
    parser.add_argument("--log-history", action="store_true", help="Log episode to episodes/history.json even when --skip-upload")
    args = parser.parse_args()

    cloud_mode = bool(args.cloud or (os.environ.get("CLOUD_MODE") == "1"))
    if cloud_mode:
        os.environ["CLOUD_MODE"] = "1"
        if not os.environ.get("RENDER_WIDTH") and args.width == 1080:
            args.width = 540
        if not os.environ.get("RENDER_HEIGHT") and args.height == 1920:
            args.height = 960
        if not os.environ.get("RENDER_FPS") and args.fps == 60:
            args.fps = 24
        if not os.environ.get("RENDER_SAMPLES") and args.samples is None:
            args.samples = 1
        if not os.environ.get("RENDER_CHUNKS") and args.chunks is None and args.workers == 1:
            args.chunks = 4
        if args.engine == "auto":
            args.engine = "eevee"

    render_workers = int(args.chunks if args.chunks is not None else args.workers)
    is_revision = bool(args.revise_shots or args.patch_changed or args.reassemble_only)

    if args.skip_if_slot_covered and not args.skip_upload and not args.dry_run_upload:
        target_slot = compute_publish_at_ist()
        covered, reason = is_slot_already_covered(target_slot, check_youtube_api=True)
        if covered:
            print(f"Skipping CI render: upcoming 4h IST slot {target_slot} is already covered ({reason}).")
            return

    if os.environ.get("CI") and not args.skip_upload and not args.dry_run_upload:
        # Fail fast (<2s) before rendering if GitHub OAuth Secrets are missing or expired (invalid_grant)
        load_youtube_credentials(open_browser=False)

    t0 = time.time()
    blender_bin = find_blender()
    ffmpeg_bin = find_ffmpeg()
    print(f"Toolchain -> Blender: {blender_bin} | FFmpeg: {ffmpeg_bin}")

    if args.learn and not is_revision:
        subprocess.run(
            [sys.executable, str(BASE_DIR / "episode_learner.py")],
            check=False,
            creationflags=(subprocess.CREATE_NO_WINDOW if sys.platform == "win32" else 0),
        )

    script_path = WORK_DIR / "episode_script.json"
    if is_revision and script_path.exists():
        episode = json.loads(script_path.read_text(encoding="utf-8"))
        print(f"Revision mode -> reusing {script_path.name} (Episode #{episode['episode_number']})")
    else:
        episode = generate_episode(
            script_path,
            premise_override=args.premise,
            episode_number_override=args.episode_number,
        )

    timeline_p = WORK_DIR / "timeline.json"
    prev_tl_fps = None
    if timeline_p.exists():
        try:
            prev_tl_fps = float(json.loads(timeline_p.read_text(encoding="utf-8")).get("fps", 0))
        except Exception:
            prev_tl_fps = None
    if not is_revision or args.rebuild_audio or not timeline_p.exists() or (prev_tl_fps is not None and abs(prev_tl_fps - float(args.fps)) > 0.05):
        run_audio_and_captions(script_path, fps=float(args.fps))

    timeline = json.loads(timeline_p.read_text(encoding="utf-8"))

    if not args.reassemble_only:
        run_blender_render(
            blender_bin=blender_bin,
            engine=args.engine,
            workers=render_workers,
            preview=args.preview,
            benchmark=args.benchmark,
            samples=args.samples,
            fps=args.fps,
            width=args.width,
            height=args.height,
            gpu_backend=args.gpu_backend,
            revise_shots=args.revise_shots,
            patch_changed=args.patch_changed,
            cloud_mode=cloud_mode,
        )

    if args.preview or args.benchmark:
        print(f"Pipeline partial run finished in {time.time() - t0:.1f}s")
        return

    version_tag = args.version or ("v2" if is_revision else None)
    out_mp4 = mux_and_burn_captions(
        ffmpeg_bin,
        episode,
        timeline,
        version_tag=version_tag,
        out_name=args.out_name,
        expected_fps=float(args.fps),
        prefer_nvenc=(args.prefer_nvenc and not cloud_mode and not bool(os.environ.get("CI"))),
        render_width=args.width,
        render_height=args.height,
    )

    must_gate_qa = (args.verify_qa or (not args.skip_upload and not args.dry_run_upload)) and not args.skip_qa
    if must_gate_qa:
        props_manifest_p = WORK_DIR / "props_manifest.json"
        if not props_manifest_p.exists():
            raise RuntimeError(f"Pre-upload safeguard failed: missing visual check manifest ({props_manifest_p})")
        subprocess.run(
            [
                sys.executable,
                str(BASE_DIR / "review_frames.py"),
                "--video",
                str(out_mp4),
                "--width",
                str(args.width),
                "--height",
                str(args.height),
                "--fps",
                str(args.fps),
                "--strict",
            ],
            check=True,
            creationflags=(subprocess.CREATE_NO_WINDOW if sys.platform == "win32" else 0),
        )

    vid_id = None
    pub_at = None
    quota_exceeded = False
    already_covered = False
    res_transient_error = None
    if not args.skip_upload:
        res = upload_video(out_mp4, script_path, dry_run=args.dry_run_upload)
        vid_id = res.get("video_id")
        pub_at = res.get("publish_at")
        quota_exceeded = bool(res.get("quota_exceeded"))
        already_covered = bool(res.get("already_covered"))
        res_transient_error = res.get("transient_error")

    if not quota_exceeded and not already_covered and res_transient_error:
        print(f"Preserved retry state without logging failed upload ({res_transient_error}); MP4 remains available in {out_mp4}.")
    elif quota_exceeded or already_covered:
        reason = "slot already covered" if already_covered else "YouTube quota/upload limit"
        print(f"Skipped episodes/history.json update ({reason}); MP4 remains available in {out_mp4}.")
    elif (not args.skip_upload and not args.dry_run_upload and vid_id) or args.log_history:
        commit_episode_to_history(script_path, youtube_video_id=vid_id, publish_at=pub_at)

    # Preserve frame cache during revisions or when --keep-temp is passed
    if not args.keep_temp and not is_revision:
        cleanup_temp()

    print(f"ALL DONE in {(time.time() - t0) / 60.0:.2f} minutes -> {out_mp4}")


if __name__ == "__main__":
    main()
