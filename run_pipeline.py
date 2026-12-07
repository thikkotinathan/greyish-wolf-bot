"""Cross-platform end-to-end orchestrator for Greyish-wolf (@dreamworldstales) daily 60 FPS Shorts."""

from __future__ import annotations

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
from youtube_uploader import upload_video

BASE_DIR = Path(__file__).resolve().parent
ASSETS_DIR = BASE_DIR / "assets"
FONTS_DIR = ASSETS_DIR / "fonts"
EPISODES_DIR = BASE_DIR / "episodes"
WORK_DIR = BASE_DIR / "work"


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


def run_blender_render(
    blender_bin: str,
    engine: str,
    workers: int,
    preview: bool,
    benchmark: bool,
    samples: int | None,
    gpu_backend: str | None,
    revise_shots: str | None = None,
    patch_changed: bool = False,
):
    script_py = str(BASE_DIR / "blender_director.py")
    base_cmd = [blender_bin, "-b"]
    if gpu_backend:
        base_cmd.extend(["--gpu-backend", gpu_backend])
    base_cmd.extend(["-P", script_py, "--", "--engine", engine])
    if samples is not None:
        base_cmd.extend(["--samples", str(samples)])

    if preview:
        subprocess.run(base_cmd + ["--preview"], check=True)
        return

    if benchmark:
        subprocess.run(base_cmd + ["--benchmark"], check=True)
        return

    # Scene-level V1 -> V2 patch modes preserve untouched frames in work/tmp_frames
    if revise_shots:
        subprocess.run(base_cmd + ["--shots", revise_shots], check=True)
        return

    if patch_changed:
        subprocess.run(base_cmd + ["--patch-changed"], check=True)
        return

    timeline = json.loads((WORK_DIR / "timeline.json").read_text(encoding="utf-8"))
    total_frames = int(timeline["total_frames"])

    # Clean old tmp_frames before full V1 render
    frames_dir = WORK_DIR / "tmp_frames"
    if frames_dir.exists():
        shutil.rmtree(frames_dir)
    frames_dir.mkdir(parents=True, exist_ok=True)

    if workers <= 1:
        subprocess.run(base_cmd + ["--calibrate", "--start", "0", "--end", str(total_frames - 1)], check=True)
        return

    # Calibrate on 10 frames first so all parallel shards use exact calibrated engine & samples
    bench_proc = subprocess.run(base_cmd + ["--benchmark"], capture_output=True, text=True, check=True)
    print(bench_proc.stdout)
    cal_engine = engine
    cal_samples = samples
    if "switching to BLENDER_EEVEE" in bench_proc.stdout:
        cal_engine = "eevee"
    m = re.search(r"AUTO-CALIBRATED (?:CYCLES|EEVEE) samples: \d+ -> (\d+)", bench_proc.stdout)
    if m:
        cal_samples = int(m.group(1))

    shard_cmd = [blender_bin, "-b"]
    if gpu_backend:
        shard_cmd.extend(["--gpu-backend", gpu_backend])
    shard_cmd.extend(["-P", script_py, "--", "--engine", cal_engine])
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
            shard_cmd + ["--start", str(s_idx), "--end", str(e_idx)],
            stdout=lf,
            stderr=subprocess.STDOUT,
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


def mux_and_burn_captions(
    ffmpeg_bin: str,
    episode: dict,
    timeline: dict,
    version_tag: str | None = None,
    out_name: str | None = None,
) -> Path:
    EPISODES_DIR.mkdir(parents=True, exist_ok=True)
    if float(timeline.get("fps", 0)) != 60.0:
        raise ValueError(f"Format lock violation: expected 60.0 fps, got {timeline.get('fps')}")
    if out_name:
        out_mp4 = EPISODES_DIR / out_name
    else:
        ep_num = int(episode["episode_number"])
        slug = slugify(episode["title"].replace("#Shorts", ""))
        suffix = f"_{version_tag}" if version_tag else ""
        out_mp4 = EPISODES_DIR / f"ep_{ep_num:04d}_{slug}{suffix}.mp4"
    dur = float(timeline["total_duration"])

    # Run inside WORK_DIR with relative paths so ASS drive-letter colons never break on Windows or Linux
    fonts_rel = os.path.relpath(FONTS_DIR, WORK_DIR).replace("\\", "/")
    out_rel = os.path.relpath(out_mp4, WORK_DIR).replace("\\", "/")

    cmd = [
        ffmpeg_bin,
        "-y",
        "-framerate",
        "60",
        "-start_number",
        "0",
        "-i",
        "tmp_frames/frame_%04d.jpg",
        "-i",
        "master_audio.wav",
        "-vf",
        f"ass=captions.ass:fontsdir={fonts_rel}",
        "-c:v",
        "libx264",
        "-preset",
        "medium" if os.environ.get("CI") else "slow",
        "-crf",
        "17",
        "-r",
        "60",
        "-pix_fmt",
        "yuv420p",
        "-c:a",
        "aac",
        "-b:a",
        "192k",
        "-t",
        f"{dur:.4f}",
        "-movflags",
        "+faststart",
        out_rel,
    ]
    print(f"Muxing 60 FPS video + burned captions + -14 LUFS audio -> {out_mp4}")
    subprocess.run(cmd, cwd=str(WORK_DIR), check=True)

    # Verify final MP4 metadata via ffmpeg -i (works identically without ffprobe)
    probe = subprocess.run([ffmpeg_bin, "-i", str(out_mp4)], capture_output=True, text=True)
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
    parser = argparse.ArgumentParser(description="Greyish-wolf (@dreamworldstales) Daily 9:16 60 FPS Pipeline")
    parser.add_argument("--engine", choices=["auto", "cycles", "eevee"], default="auto")
    parser.add_argument("--workers", type=int, default=1)
    parser.add_argument("--samples", type=int, default=None)
    parser.add_argument("--gpu-backend", type=str, default=None, help="Optional Blender --gpu-backend (e.g. opengl)")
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
    parser.add_argument("--verify-qa", action="store_true", help="Run review_frames QA check on output MP4 before upload")
    parser.add_argument("--learn", action="store_true", help="Run episode_learner before story generation")
    parser.add_argument("--keep-temp", action="store_true", help="Do not delete tmp_frames/tmp_audio after mux")
    parser.add_argument("--log-history", action="store_true", help="Log episode to episodes/history.json even when --skip-upload")
    args = parser.parse_args()

    is_revision = bool(args.revise_shots or args.patch_changed or args.reassemble_only)
    t0 = time.time()
    blender_bin = find_blender()
    ffmpeg_bin = find_ffmpeg()
    print(f"Toolchain -> Blender: {blender_bin} | FFmpeg: {ffmpeg_bin}")

    if args.learn and not is_revision:
        subprocess.run([sys.executable, str(BASE_DIR / "episode_learner.py")], check=False)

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

    if not is_revision or args.rebuild_audio or not (WORK_DIR / "timeline.json").exists():
        run_audio_and_captions(script_path)

    timeline = json.loads((WORK_DIR / "timeline.json").read_text(encoding="utf-8"))

    if not args.reassemble_only:
        run_blender_render(
            blender_bin=blender_bin,
            engine=args.engine,
            workers=args.workers,
            preview=args.preview,
            benchmark=args.benchmark,
            samples=args.samples,
            gpu_backend=args.gpu_backend,
            revise_shots=args.revise_shots,
            patch_changed=args.patch_changed,
        )

    if args.preview or args.benchmark:
        print(f"Pipeline partial run finished in {time.time() - t0:.1f}s")
        return

    version_tag = args.version or ("v2" if is_revision else None)
    out_mp4 = mux_and_burn_captions(ffmpeg_bin, episode, timeline, version_tag=version_tag, out_name=args.out_name)

    if args.verify_qa:
        subprocess.run([sys.executable, str(BASE_DIR / "review_frames.py"), "--video", str(out_mp4)], check=False)

    vid_id = None
    pub_at = None
    quota_exceeded = False
    if not args.skip_upload:
        res = upload_video(out_mp4, script_path, dry_run=args.dry_run_upload)
        vid_id = res.get("video_id")
        pub_at = res.get("publish_at")
        quota_exceeded = bool(res.get("quota_exceeded"))

    if quota_exceeded:
        print("Skipped episodes/history.json update because YouTube quota/upload limit was hit; MP4 remains available in artifacts.")
    elif (not args.skip_upload and not args.dry_run_upload) or args.log_history:
        commit_episode_to_history(script_path, youtube_video_id=vid_id, publish_at=pub_at)

    # Preserve frame cache during revisions or when --keep-temp is passed
    if not args.keep_temp and not is_revision:
        cleanup_temp()

    print(f"ALL DONE in {(time.time() - t0) / 60.0:.2f} minutes -> {out_mp4}")


if __name__ == "__main__":
    main()
