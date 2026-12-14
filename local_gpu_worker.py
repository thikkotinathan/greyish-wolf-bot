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
import threading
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

MAX_READY_QUEUE = 25
MAX_QUEUE_VIDEOS = MAX_READY_QUEUE
MIN_FREE_DISK_GB = 1.25
UPLOAD_POLL_SECONDS = 300        # Check upload schedule every 5 minutes
PRESCHEDULE_HORIZON_HOURS = 200  # Pre-schedule any open 4h IST slots within the next 200h (~8 days / 50 slots) via YouTube publishAt
GPU_WIDTH = 1080
GPU_HEIGHT = 1920
GPU_FPS = 60
GPU_SAMPLES = 8

BELOW_NORMAL_PRIORITY_CLASS = 0x00004000
_PROCESS_QUERY_LIMITED_INFORMATION = 0x1000
_STILL_ACTIVE = 259

_STOP_REQUESTED = False
_LOCK_ACQUIRED = False
_UPLOAD_LOCK = threading.Lock()


def _is_pid_running(pid: int) -> bool:
    """Return True if a live Python worker process owns pid (immune to stale non-Python PID reuse)."""
    if pid <= 0:
        return False
    if sys.platform == "win32":
        kernel32 = ctypes.windll.kernel32
        handle = kernel32.OpenProcess(_PROCESS_QUERY_LIMITED_INFORMATION, False, int(pid))
        if not handle:
            return False
        try:
            exit_code = ctypes.c_ulong(0)
            if kernel32.GetExitCodeProcess(handle, ctypes.byref(exit_code)) and int(exit_code.value) != _STILL_ACTIVE:
                return False
            buf = ctypes.create_unicode_buffer(512)
            size = ctypes.c_ulong(512)
            if hasattr(kernel32, "QueryFullProcessImageNameW") and kernel32.QueryFullProcessImageNameW(handle, 0, buf, ctypes.byref(size)):
                exe_name = Path(buf.value).name.lower()
                if "python" not in exe_name:
                    return False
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


def _preflight_check_manifest(manifest_path: Path) -> list[str]:
    """Verify dry-build props_manifest has zero blockers, overlaps, ungrounded/floating doors, or missing PBR."""
    if not manifest_path.exists():
        return ["missing_props_manifest"]
    try:
        pm = json.loads(manifest_path.read_text(encoding="utf-8"))
    except Exception as exc:
        return [f"invalid_props_manifest:{exc}"]
    issues: list[str] = []
    for sid, m in pm.items():
        if m.get("camera_blockers"):
            issues.append(f"shot_{sid}:camera_blockers:{m['camera_blockers']}")
        if m.get("overlap_pairs"):
            issues.append(f"shot_{sid}:overlap:{m['overlap_pairs']}")
        if m.get("floating_doors"):
            issues.append(f"shot_{sid}:floating_doors:{m['floating_doors']}")
        if m.get("duplicate_colliding_door"):
            issues.append(f"shot_{sid}:duplicate_colliding_door")
        if m.get("grounding_errors"):
            issues.append(f"shot_{sid}:grounding:{m['grounding_errors']}")
        if not m.get("rig_evaluated", True):
            issues.append(f"shot_{sid}:rig_hidden")
        if not m.get("hair_textured", True):
            issues.append(f"shot_{sid}:plain_hair")
        if not m.get("face_plate_2d", True):
            issues.append(f"shot_{sid}:missing_2d_face")
        if m.get("legacy_3d_eyeballs"):
            issues.append(f"shot_{sid}:legacy_eyeballs:{m['legacy_3d_eyeballs']}")
        if m.get("floating_text_objects"):
            issues.append(f"shot_{sid}:floating_text:{m['floating_text_objects']}")
        if m.get("untextured_flat_materials"):
            issues.append(f"shot_{sid}:flat_mats:{m['untextured_flat_materials']}")
    return issues


def render_one_queued_episode() -> Path | None:
    """Render one 1080x1920 @ 60 FPS Shorts episode via GTX 1080 Ti into queue/ready/."""
    from audio_and_captions import find_ffmpeg, run_audio_and_captions
    from run_pipeline import cleanup_temp, find_blender, mux_and_burn_captions
    from story_generator import generate_episode, record_failed_premise
    from youtube_uploader import build_metadata

    ready = list_ready_queue()
    if len(ready) >= MAX_QUEUE_VIDEOS:
        _log(f"Queue full ({len(ready)}/{MAX_QUEUE_VIDEOS} videos ready); skipping render.")
        return None

    # Always reclaim stale temporary frame/audio artifacts BEFORE checking C: disk safety floor
    cleanup_temp()
    _cleanup_stale_tmp_files(max_age_sec=0)

    free_gb = get_free_disk_gb()
    if free_gb < MIN_FREE_DISK_GB:
        _log(f"PAUSED rendering: C: free disk {free_gb:.2f} GB < {MIN_FREE_DISK_GB:.2f} GB safety floor.")
        return None

    QUEUE_READY_DIR.mkdir(parents=True, exist_ok=True)
    WORK_DIR.mkdir(parents=True, exist_ok=True)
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
    excluded_now: set[str] = set()
    episode: dict[str, Any] | None = None
    timeline: dict[str, Any] | None = None

    for attempt in range(1, 4):
        cand_ep = generate_episode(script_path, exclude_premises=excluded_now)
        cand_pid = str(cand_ep.get("premise_id") or "")
        try:
            run_audio_and_captions(script_path, fps=float(GPU_FPS))
            timeline_cand = json.loads((WORK_DIR / "timeline.json").read_text(encoding="utf-8"))
            cmd_dry = [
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
                "--dry-build",
            ]
            _run_low_prio(
                cmd_dry,
                env={
                    "RENDER_WIDTH": str(GPU_WIDTH),
                    "RENDER_HEIGHT": str(GPU_HEIGHT),
                    "RENDER_FPS": str(GPU_FPS),
                    "RENDER_SAMPLES": str(GPU_SAMPLES),
                },
            )
            preflight_issues = _preflight_check_manifest(WORK_DIR / "props_manifest.json")
            if preflight_issues:
                raise RuntimeError(f"Dry-build preflight failed: {preflight_issues[:4]}")
            episode = cand_ep
            timeline = timeline_cand
            break
        except Exception as exc:
            cnt = record_failed_premise(cand_pid, f"preflight:{exc}")
            excluded_now.add(cand_pid)
            cleanup_temp()
            _log(f"Preflight failed attempt {attempt}/3 for premise={cand_pid} (24h failures={cnt}): {exc}")
            if attempt >= 3:
                raise

    assert episode is not None and timeline is not None
    ep_num = int(episode["episode_number"])
    ep_premise = str(episode.get("premise_id") or "")
    slug = _slugify(episode["title"].replace("#Shorts", ""))
    ep_id = f"ep_{ep_num:04d}_{slug}"
    _log(f"Preflight PASSED; starting GPU background render for {ep_id} ({GPU_WIDTH}x{GPU_HEIGHT} @ {GPU_FPS} FPS, samples={GPU_SAMPLES}, free={free_gb:.2f} GB)...")

    tmp_mp4 = QUEUE_READY_DIR / f".tmp_{ep_id}.mp4"
    try:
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
    except Exception as exc:
        if tmp_mp4.exists():
            tmp_mp4.unlink(missing_ok=True)
        cnt = record_failed_premise(ep_premise, f"render_qa:{exc}")
        cleanup_temp()
        _log(f"Recorded failure #{cnt} for {ep_id} ({ep_premise}); moving cleanly past broken premise on retry: {exc}")
        raise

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


def _cleanup_stale_tmp_files(max_age_sec: int = 3600):
    """Remove only orphaned .tmp_* partials older than max_age_sec; never delete valid queued videos."""
    QUEUE_READY_DIR.mkdir(parents=True, exist_ok=True)
    now = time.time()
    for p in QUEUE_READY_DIR.glob(".tmp_*"):
        try:
            if (now - p.stat().st_mtime) > max_age_sec:
                p.unlink(missing_ok=True)
                _log(f"Cleaned orphaned temp artifact {p.name}.")
        except Exception:
            pass


def maybe_upload_due_from_queue(
    dry_run: bool = False,
    force_upload: bool = False,
    skip_upload: bool = False,
    max_uploads_per_pass: int = MAX_READY_QUEUE,
) -> bool:
    """Pre-schedule queued episodes into open 4h IST slots within the 200h horizon, preserving queue on quota limit."""
    if skip_upload:
        return False

    uploaded_any = False
    with _UPLOAD_LOCK:
        from story_generator import commit_episode_to_history
        from youtube_uploader import (
            IST,
            compute_publish_at_ist,
            find_next_open_slot_ist,
            get_quota_cooldown_remaining,
            upload_video,
        )

        for _ in range(max(1, int(max_uploads_per_pass))):
            if _STOP_REQUESTED:
                break
            ready = list_ready_queue()
            if not ready:
                if not uploaded_any:
                    _log("Uploader check: queue/ready is empty.")
                break

            if not dry_run:
                q_blocked, q_reason, q_mins = get_quota_cooldown_remaining()
                if q_blocked:
                    _log(f"Uploader check: YouTube quota cooldown active ({q_reason}, {q_mins}m left); keeping {len(ready)} queued.")
                    break

            try:
                target_slot, covered_slots, qerr = find_next_open_slot_ist(
                    horizon_hours=PRESCHEDULE_HORIZON_HOURS,
                    check_youtube_api=not dry_run,
                )
                if qerr and target_slot is None:
                    _log(f"Uploader check deferred ({qerr}); keeping {len(ready)} queued.")
                    break
                if not target_slot:
                    _log(
                        f"Uploader check: all {len(covered_slots)} 4h IST slots in next {PRESCHEDULE_HORIZON_HOURS}h "
                        f"already covered; keeping {len(ready)} queued."
                    )
                    break

                slot_dt = dt.datetime.fromisoformat(target_slot)
                mins_until = (slot_dt - dt.datetime.now(IST)).total_seconds() / 60.0
                mp4_p, meta_p, meta = ready[0]
                _log(f"Next open slot {target_slot} (in {mins_until:.0f}m) -> uploading {mp4_p.name}...")

                res = upload_video(
                    mp4_p,
                    meta_p,
                    dry_run=dry_run,
                    public_now=False,
                    publish_at_override=target_slot,
                    skip_if_covered=True,
                )

                if res.get("quota_exceeded"):
                    _log(f"Upload deferred due to YouTube API quota/limit ({res.get('error_reason')}); keeping {mp4_p.name} safely in queue/ready.")
                    break
                if res.get("already_covered"):
                    _log(f"Upload skipped: slot {target_slot} already covered on YouTube ({res.get('covered_reason')}); keeping {mp4_p.name} queued.")
                    break
                if res.get("transient_error"):
                    _log(f"Transient upload error for {mp4_p.name} ({res.get('transient_error')}); keeping file safely in queue/ready.")
                    break
                if dry_run:
                    _log(f"Uploader DRY RUN OK for {mp4_p.name} -> {target_slot}")
                    break

                vid_id = res.get("video_id")
                if not vid_id:
                    _log(f"Upload returned no video_id for {mp4_p.name}; preserving queue item safely.")
                    break

                commit_episode_to_history(meta_p, youtube_video_id=vid_id, publish_at=target_slot)
                QUEUE_UPLOADED_DIR.mkdir(parents=True, exist_ok=True)
                meta["youtube_video_id"] = vid_id
                meta["publish_at_ist"] = target_slot
                archived_json = QUEUE_UPLOADED_DIR / meta_p.name
                tmp_arch = archived_json.with_suffix(".tmp")
                tmp_arch.write_text(json.dumps(meta, indent=2), encoding="utf-8")
                tmp_arch.replace(archived_json)
                meta_p.unlink(missing_ok=True)
                mp4_p.unlink(missing_ok=True)
                uploaded_any = True
                _log(f"Uploaded & archived {mp4_p.name} (YouTube ID={vid_id}, publishAt={target_slot}); free disk={get_free_disk_gb():.2f} GB.")
            except Exception as exc:
                _log(f"Uploader error (queue items preserved): {exc}")
                break

    return uploaded_any


def _upload_poller_loop(dry_run: bool, force_upload: bool, skip_upload: bool):
    """Independent background uploader loop so multi-minute Blender renders never starve 4h slots."""
    while not _STOP_REQUESTED:
        for _ in range(UPLOAD_POLL_SECONDS):
            if _STOP_REQUESTED:
                return
            time.sleep(1)
        try:
            maybe_upload_due_from_queue(dry_run=dry_run, force_upload=force_upload, skip_upload=skip_upload)
        except Exception as exc:
            _log(f"Background upload poller warning: {exc}")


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
        from run_pipeline import cleanup_temp

        _cleanup_stale_tmp_files(max_age_sec=0)
        cleanup_temp()
        if args.once:
            maybe_upload_due_from_queue(dry_run=args.dry_run, force_upload=args.force_upload, skip_upload=args.no_upload)
            render_one_queued_episode()
            return

        _log(
            f"Starting continuous daemon (max_queue={MAX_QUEUE_VIDEOS}, min_free={MIN_FREE_DISK_GB} GB, "
            f"poll={UPLOAD_POLL_SECONDS}s, preschedule_horizon={PRESCHEDULE_HORIZON_HOURS}h)..."
        )
        up_thread = threading.Thread(
            target=_upload_poller_loop,
            args=(args.dry_run, args.force_upload, args.no_upload),
            daemon=True,
        )
        up_thread.start()

        consecutive_render_errors = 0
        while not _STOP_REQUESTED:
            try:
                maybe_upload_due_from_queue(dry_run=args.dry_run, force_upload=args.force_upload, skip_upload=args.no_upload)
                cleanup_temp()
                _cleanup_stale_tmp_files(max_age_sec=0)
                ready = list_ready_queue()
                free_gb = get_free_disk_gb()
                if len(ready) < MAX_QUEUE_VIDEOS and free_gb >= MIN_FREE_DISK_GB:
                    render_one_queued_episode()
                    consecutive_render_errors = 0
                else:
                    if free_gb < MIN_FREE_DISK_GB:
                        _log(f"Idle: C: free {free_gb:.2f} GB < {MIN_FREE_DISK_GB:.2f} GB floor.")
                    time.sleep(UPLOAD_POLL_SECONDS)
            except Exception as exc:
                consecutive_render_errors += 1
                _cleanup_stale_tmp_files(max_age_sec=0)
                backoff = min(1800, UPLOAD_POLL_SECONDS * (1 if consecutive_render_errors <= 1 else 3))
                _log(f"Worker cycle error #{consecutive_render_errors} (backing off {backoff}s while upload poller continues): {exc}")
                for _ in range(backoff):
                    if _STOP_REQUESTED:
                        break
                    time.sleep(1)
    finally:
        release_worker_lock()


if __name__ == "__main__":
    main()
