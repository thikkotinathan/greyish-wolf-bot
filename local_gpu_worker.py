"""Background Windows GPU Queue Worker + Fast 4-Hour IST Uploader for Greyish-wolf (@dreamworldstales)."""

from __future__ import annotations

import win_silent  # noqa: E402,F401

import argparse
import atexit
import ctypes
import datetime as dt
import json
import os
import re
import shutil
import signal
import subprocess
import sys
import time
from pathlib import Path
from typing import Any

BASE_DIR = Path(__file__).resolve().parent
WORK_DIR = BASE_DIR / "work"
QUEUE_DIR = BASE_DIR / "queue"
QUEUE_READY_DIR = QUEUE_DIR / "ready"
QUEUE_UPLOADED_DIR = QUEUE_DIR / "uploaded"
LOG_PATH = WORK_DIR / "gpu_worker.log"
LOCK_PATH = WORK_DIR / "gpu_worker.lock"

MAX_QUEUE_VIDEOS = 6
MIN_FREE_DISK_GB = 2.0
UPLOAD_POLL_SECONDS = 300        # Check upload schedule every 5 minutes
UPLOAD_WINDOW_MINUTES = 90       # Upload next queued episode when slot is <=90m away (ahead of CI fallback)
GPU_WIDTH = 1080
GPU_HEIGHT = 1920
GPU_FPS = 60
GPU_SAMPLES = 8

BELOW_NORMAL_PRIORITY_CLASS = 0x00004000
_PROCESS_QUERY_LIMITED_INFORMATION = 0x1000
_STILL_ACTIVE = 259

_STOP_REQUESTED = False
_LOCK_ACQUIRED = False


def _is_pid_running(pid: int) -> bool:
    """Return True if a process with the given PID is currently alive."""
    if pid <= 0:
        return False
    if sys.platform == "win32":
        kernel32 = ctypes.windll.kernel32
        handle = kernel32.OpenProcess(_PROCESS_QUERY_LIMITED_INFORMATION, False, int(pid))
        if not handle:
            return False
        try:
            exit_code = ctypes.c_ulong(0)
            if kernel32.GetExitCodeProcess(handle, ctypes.byref(exit_code)):
                return int(exit_code.value) == _STILL_ACTIVE
            return True
        finally:
            kernel32.CloseHandle(handle)
    try:
        os.kill(pid, 0)
        return True
    except OSError:
        return False


def release_worker_lock():
    """Release work/gpu_worker.lock only if owned by the current process."""
    global _LOCK_ACQUIRED
    if not _LOCK_ACQUIRED:
        return
    try:
        if LOCK_PATH.exists():
            data = json.loads(LOCK_PATH.read_text(encoding="utf-8"))
            if int(data.get("pid", -1)) == os.getpid():
                LOCK_PATH.unlink(missing_ok=True)
    except Exception:
        pass
    finally:
        _LOCK_ACQUIRED = False


def acquire_worker_lock(mode: str) -> tuple[bool, int | None]:
    """Acquire exclusive PID lock at work/gpu_worker.lock to protect shared work/ state."""
    global _LOCK_ACQUIRED
    WORK_DIR.mkdir(parents=True, exist_ok=True)
    for _ in range(2):
        if LOCK_PATH.exists():
            holder_pid = None
            try:
                holder = json.loads(LOCK_PATH.read_text(encoding="utf-8"))
                holder_pid = int(holder.get("pid", 0))
            except Exception:
                holder_pid = None
            if holder_pid and holder_pid != os.getpid() and _is_pid_running(holder_pid):
                return False, holder_pid
            try:
                LOCK_PATH.unlink(missing_ok=True)
            except OSError:
                return False, holder_pid

        payload = json.dumps({
            "pid": os.getpid(),
            "mode": mode,
            "started_at": dt.datetime.now().isoformat(),
        })
        try:
            fd = os.open(str(LOCK_PATH), os.O_CREAT | os.O_EXCL | os.O_WRONLY)
            with os.fdopen(fd, "w", encoding="utf-8") as f:
                f.write(payload)
            _LOCK_ACQUIRED = True
            atexit.register(release_worker_lock)
            return True, None
        except FileExistsError:
            continue
    return False, None


def _log(msg: str):
    ts = dt.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    line = f"[{ts}] [gpu_worker] {msg}"
    print(line, flush=True)
    try:
        WORK_DIR.mkdir(parents=True, exist_ok=True)
        with open(LOG_PATH, "a", encoding="utf-8") as f:
            f.write(line + "\n")
    except Exception:
        pass


def set_below_normal_priority():
    """Lower process priority to BELOW_NORMAL_PRIORITY_CLASS so Windows stays responsive."""
    if sys.platform != "win32":
        return
    try:
        kernel32 = ctypes.windll.kernel32
        handle = kernel32.GetCurrentProcess()
        kernel32.SetPriorityClass(handle, BELOW_NORMAL_PRIORITY_CLASS)
        _log("Set process priority to BELOW_NORMAL_PRIORITY_CLASS (0x4000).")
    except Exception as exc:
        _log(f"Warning: could not set BELOW_NORMAL_PRIORITY_CLASS ({exc})")


def _subprocess_flags() -> int:
    if sys.platform == "win32":
        return int(getattr(subprocess, "BELOW_NORMAL_PRIORITY_CLASS", BELOW_NORMAL_PRIORITY_CLASS)) | int(
            subprocess.CREATE_NO_WINDOW
        )
    return 0


def _slugify(text: str) -> str:
    cleaned = re.sub(r"[^a-z0-9]+", "_", text.lower()).strip("_")
    return cleaned[:48] or "episode"


def get_free_disk_gb() -> float:
    usage = shutil.disk_usage(BASE_DIR)
    return round(usage.free / float(1024 ** 3), 2)


def list_ready_queue() -> list[tuple[Path, Path, dict[str, Any]]]:
    """Return sorted oldest-first list of (mp4_path, json_path, metadata) in queue/ready."""
    QUEUE_READY_DIR.mkdir(parents=True, exist_ok=True)
    items: list[tuple[int, float, Path, Path, dict[str, Any]]] = []
    for mp4 in QUEUE_READY_DIR.glob("*.mp4"):
        meta_p = mp4.with_suffix(".json")
        if not meta_p.exists() or mp4.stat().st_size <= 0:
            continue
        try:
            meta = json.loads(meta_p.read_text(encoding="utf-8"))
            ep_num = int(meta.get("episode_number", 999999))
            items.append((ep_num, mp4.stat().st_mtime, mp4, meta_p, meta))
        except Exception:
            continue
    items.sort(key=lambda t: (t[0], t[1]))
    return [(mp4, meta_p, meta) for _, _, mp4, meta_p, meta in items]


def _run_low_prio(cmd: list[str], env: dict[str, str] | None = None):
    merged_env = os.environ.copy()
    if env:
        merged_env.update(env)
    return subprocess.run(
        cmd,
        cwd=str(BASE_DIR),
        env=merged_env,
        creationflags=_subprocess_flags() if sys.platform == "win32" else 0,
        check=True,
    )


def render_one_queued_episode() -> Path | None:
    """Render one 1080x1920 @ 60 FPS Shorts episode via GTX 1080 Ti into queue/ready/."""
    ready = list_ready_queue()
    if len(ready) >= MAX_QUEUE_VIDEOS:
        _log(f"Queue full ({len(ready)}/{MAX_QUEUE_VIDEOS} videos ready); skipping render.")
        return None

    free_gb = get_free_disk_gb()
    if free_gb < MIN_FREE_DISK_GB:
        _log(f"PAUSED rendering: C: free disk {free_gb:.2f} GB < {MIN_FREE_DISK_GB:.2f} GB safety floor.")
        return None

    from audio_and_captions import find_ffmpeg, run_audio_and_captions
    from run_pipeline import cleanup_temp, find_blender, mux_and_burn_captions
    from story_generator import generate_episode
    from youtube_uploader import build_metadata

    QUEUE_READY_DIR.mkdir(parents=True, exist_ok=True)
    WORK_DIR.mkdir(parents=True, exist_ok=True)

    # Clear stale temporary frame/audio artifacts before starting
    cleanup_temp()
    qa_report_p = WORK_DIR / "qa" / "qa_alignment_report.json"

    blender_bin = find_blender()
    ffmpeg_bin = find_ffmpeg()

    # Run learner silently before picking next story so episodes apply latest performance rules
    subprocess.run(
        [sys.executable, str(BASE_DIR / "episode_learner.py"), "--no-watch"],
        cwd=str(BASE_DIR),
        creationflags=_subprocess_flags() if sys.platform == "win32" else 0,
        check=False,
    )

    script_path = WORK_DIR / "episode_script.json"
    episode = generate_episode(script_path)
    ep_num = int(episode["episode_number"])
    slug = _slugify(episode["title"].replace("#Shorts", ""))
    ep_id = f"ep_{ep_num:04d}_{slug}"
    _log(f"Starting GPU background render for {ep_id} ({GPU_WIDTH}x{GPU_HEIGHT} @ {GPU_FPS} FPS, samples={GPU_SAMPLES}, free={free_gb:.2f} GB)...")

    run_audio_and_captions(script_path, fps=float(GPU_FPS))
    timeline = json.loads((WORK_DIR / "timeline.json").read_text(encoding="utf-8"))

    # Render frames via Blender EEVEE OpenGL on GTX 1080 Ti at BELOW_NORMAL priority
    cmd_render = [
        blender_bin,
        "-b",
        "--gpu-backend",
        "opengl",
        "-P",
        str(BASE_DIR / "blender_director.py"),
        "--",
        "--timeline",
        str(WORK_DIR / "timeline.json"),
        "--frames-dir",
        str(WORK_DIR / "tmp_frames"),
        "--engine",
        "eevee",
        "--width",
        str(GPU_WIDTH),
        "--height",
        str(GPU_HEIGHT),
        "--fps",
        str(GPU_FPS),
        "--samples",
        str(GPU_SAMPLES),
        "--start",
        "0",
        "--end",
        str(int(timeline["total_frames"]) - 1),
    ]
    _run_low_prio(
        cmd_render,
        env={
            "RENDER_WIDTH": str(GPU_WIDTH),
            "RENDER_HEIGHT": str(GPU_HEIGHT),
            "RENDER_FPS": str(GPU_FPS),
            "RENDER_SAMPLES": str(GPU_SAMPLES),
        },
    )

    tmp_mp4 = QUEUE_READY_DIR / f".tmp_{ep_id}.mp4"
    if tmp_mp4.exists():
        tmp_mp4.unlink()

    mux_and_burn_captions(
        ffmpeg_bin=ffmpeg_bin,
        episode=episode,
        timeline=timeline,
        expected_fps=float(GPU_FPS),
        prefer_nvenc=True,
        out_path_override=tmp_mp4,
    )

    # Strict pre-queue QA safeguard (rig evaluation, 9:16 res, 60 FPS sync, props alignment)
    _run_low_prio([
        sys.executable,
        str(BASE_DIR / "review_frames.py"),
        "--video",
        str(tmp_mp4),
        "--width",
        str(GPU_WIDTH),
        "--height",
        str(GPU_HEIGHT),
        "--fps",
        str(GPU_FPS),
        "--strict",
    ])

    qa_summary = json.loads(qa_report_p.read_text(encoding="utf-8")) if qa_report_p.exists() else {}
    meta_tpl = build_metadata(episode, publish_at=None, public_now=False)

    final_mp4 = QUEUE_READY_DIR / f"{ep_id}.mp4"
    final_json = QUEUE_READY_DIR / f"{ep_id}.json"
    tmp_json = QUEUE_READY_DIR / f".tmp_{ep_id}.json"

    manifest = {
        **episode,
        "episode_id": ep_id,
        "queued_at_ist": dt.datetime.now(dt.timezone(dt.timedelta(hours=5, minutes=30))).isoformat(),
        "resolution": f"{GPU_WIDTH}x{GPU_HEIGHT}",
        "fps": GPU_FPS,
        "samples": GPU_SAMPLES,
        "snippet": meta_tpl["snippet"],
        "qa_summary": {
            "total_shots": qa_summary.get("total_shots"),
            "flagged_count": qa_summary.get("flagged_count"),
            "all_ok": qa_summary.get("all_ok"),
            "sync_errors": qa_summary.get("sync_errors", []),
        },
    }
    tmp_json.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    tmp_mp4.replace(final_mp4)
    tmp_json.replace(final_json)

    cleanup_temp()
    _log(f"QUEUED {final_mp4.name} ({final_mp4.stat().st_size / (1024*1024):.1f} MB) | queue={len(list_ready_queue())}/{MAX_QUEUE_VIDEOS}")
    return final_mp4


def maybe_upload_due_from_queue(
    dry_run: bool = False,
    force_upload: bool = False,
    skip_upload: bool = False,
) -> bool:
    """Check if next 4h IST slot is open and within upload window, then upload oldest queued episode."""
    if skip_upload:
        return False

    ready = list_ready_queue()
    if not ready:
        _log("Uploader check: queue/ready is empty.")
        return False

    from story_generator import commit_episode_to_history
    from youtube_uploader import IST, compute_publish_at_ist, is_slot_already_covered, upload_video

    target_slot = compute_publish_at_ist()
    slot_dt = dt.datetime.fromisoformat(target_slot)
    now_dt = dt.datetime.now(IST)
    mins_until = (slot_dt - now_dt).total_seconds() / 60.0

    if not force_upload and mins_until > UPLOAD_WINDOW_MINUTES:
        _log(
            f"Uploader check: next slot {target_slot} is in {mins_until:.0f}m "
            f"(outside {UPLOAD_WINDOW_MINUTES}m pre-upload window); keeping {len(ready)} queued."
        )
        return False

    covered, reason = is_slot_already_covered(target_slot, check_youtube_api=not dry_run)
    if covered:
        _log(f"Uploader check: slot {target_slot} already covered ({reason}); waiting for next slot.")
        return False

    mp4_p, meta_p, meta = ready[0]
    _log(f"Slot {target_slot} is DUE (in {mins_until:.0f}m) -> uploading oldest queued video {mp4_p.name}...")
    res = upload_video(
        mp4_p,
        meta_p,
        dry_run=dry_run,
        public_now=False,
        publish_at_override=target_slot,
        skip_if_covered=True,
    )

    if res.get("quota_exceeded"):
        _log("Upload deferred due to YouTube API quota/upload limit; keeping video in queue/ready.")
        return False
    if res.get("already_covered"):
        _log("Upload skipped: slot already covered on YouTube.")
        return False
    if dry_run:
        _log(f"Uploader DRY RUN OK for {mp4_p.name} -> {target_slot}")
        return False

    vid_id = res.get("video_id")
    if not vid_id:
        return False

    commit_episode_to_history(meta_p, youtube_video_id=vid_id, publish_at=target_slot)
    QUEUE_UPLOADED_DIR.mkdir(parents=True, exist_ok=True)
    meta["youtube_video_id"] = vid_id
    meta["publish_at_ist"] = target_slot
    archived_json = QUEUE_UPLOADED_DIR / meta_p.name
    archived_json.write_text(json.dumps(meta, indent=2), encoding="utf-8")
    meta_p.unlink(missing_ok=True)
    mp4_p.unlink(missing_ok=True)
    _log(f"Uploaded & cleaned {mp4_p.name} (YouTube ID={vid_id}, publishAt={target_slot}); free disk={get_free_disk_gb():.2f} GB.")
    return True


def _install_signal_handlers():
    def _handle(sig, _frame):
        global _STOP_REQUESTED
        _STOP_REQUESTED = True
        _log(f"Signal {sig} received; exiting cleanly after current step.")

    for s in (signal.SIGINT, signal.SIGTERM):
        try:
            signal.signal(s, _handle)
        except Exception:
            pass


def main():
    parser = argparse.ArgumentParser(description="Greyish-wolf Background GTX 1080 Ti Queue Worker & Auto-Uploader")
    parser.add_argument("--once", action="store_true", help="Render at most one queued episode, check upload slot once, and exit")
    parser.add_argument("--upload-only", action="store_true", help="Only run the 4-hour slot uploader check without rendering")
    parser.add_argument("--dry-run", action="store_true", help="Do not upload to YouTube")
    parser.add_argument("--no-upload", action="store_true", help="Render queue only without checking YouTube uploads")
    parser.add_argument("--force-upload", action="store_true", help="Upload immediately even outside the 90m pre-slot window")
    args = parser.parse_args()

    set_below_normal_priority()
    _install_signal_handlers()

    if args.upload_only:
        maybe_upload_due_from_queue(dry_run=args.dry_run, force_upload=args.force_upload, skip_upload=args.no_upload)
        return

    mode = "once" if args.once else "daemon"
    acquired, holder_pid = acquire_worker_lock(mode)
    if not acquired:
        _log(f"Lock held by active gpu_worker PID {holder_pid}; exiting cleanly to avoid work/ collision.")
        return

    try:
        if args.once:
            maybe_upload_due_from_queue(dry_run=args.dry_run, force_upload=args.force_upload, skip_upload=args.no_upload)
            render_one_queued_episode()
            return

        _log(f"Starting continuous daemon (max_queue={MAX_QUEUE_VIDEOS}, min_free={MIN_FREE_DISK_GB} GB, poll={UPLOAD_POLL_SECONDS}s)...")
        while not _STOP_REQUESTED:
            try:
                maybe_upload_due_from_queue(dry_run=args.dry_run, force_upload=args.force_upload, skip_upload=args.no_upload)
                ready = list_ready_queue()
                free_gb = get_free_disk_gb()
                if len(ready) < MAX_QUEUE_VIDEOS and free_gb >= MIN_FREE_DISK_GB:
                    render_one_queued_episode()
                else:
                    if free_gb < MIN_FREE_DISK_GB:
                        _log(f"Idle: C: free {free_gb:.2f} GB < {MIN_FREE_DISK_GB:.2f} GB floor.")
                    time.sleep(UPLOAD_POLL_SECONDS)
            except Exception as exc:
                _log(f"Worker cycle error (retrying in {UPLOAD_POLL_SECONDS}s): {exc}")
                time.sleep(UPLOAD_POLL_SECONDS)
    finally:
        release_worker_lock()


if __name__ == "__main__":
    main()
