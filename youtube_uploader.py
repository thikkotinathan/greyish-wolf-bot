"""YouTube Data API v3 uploader for Greyish-wolf (@dreamworldstales) with 4-hour IST scheduling."""

from __future__ import annotations

import win_silent  # noqa: E402,F401

import argparse
import base64
import datetime as dt
import json
import math
import os
import sys
import threading
import time
from pathlib import Path
from typing import Any

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError
from googleapiclient.http import MediaFileUpload

BASE_DIR = Path(__file__).resolve().parent
CREDS_DIR = BASE_DIR / "credentials"
CLIENT_SECRET_FILE = CREDS_DIR / "client_secret.json"
TOKEN_FILE = CREDS_DIR / "token.json"
HISTORY_PATH = BASE_DIR / "episodes" / "history.json"
WORK_DIR = BASE_DIR / "work"
QUOTA_STATE_FILE = WORK_DIR / "upload_quota_state.json"

SCOPES = ["https://www.googleapis.com/auth/youtube.upload", "https://www.googleapis.com/auth/youtube.readonly"]
IST = dt.timezone(dt.timedelta(hours=5, minutes=30))
PUBLISH_SLOTS_IST = [(0, 0), (4, 0), (8, 0), (12, 0), (16, 0), (20, 0)]
MIN_LEAD_MINUTES = 15
DEFAULT_SLOT_WINDOW_MINUTES = 45
PRESCHEDULE_HORIZON_HOURS = 200
MAX_PRESCHEDULE_HOURS = PRESCHEDULE_HORIZON_HOURS
QUOTA_COOLDOWN_MINUTES = 60
_HISTORY_LOCK = threading.Lock()


def _decode_json_env(var_name: str) -> dict[str, Any] | None:
    raw = os.environ.get(var_name, "").strip()
    if not raw:
        return None
    try:
        return json.loads(raw)
    except json.JSONDecodeError:
        try:
            decoded = base64.b64decode(raw).decode("utf-8")
            return json.loads(decoded)
        except Exception as exc:
            raise ValueError(f"Environment variable {var_name} is neither valid JSON nor base64 JSON: {exc}") from exc


def compute_publish_at_ist(
    now_ist: dt.datetime | None = None,
    min_lead_minutes: int = MIN_LEAD_MINUTES,
) -> str:
    """Pick the next upcoming IST slot in [00:00, 04:00, 08:00, 12:00, 16:00, 20:00] at least min_lead_minutes ahead."""
    now = now_ist.astimezone(IST) if now_ist else dt.datetime.now(IST)
    cutoff = now + dt.timedelta(minutes=min_lead_minutes)

    for day_offset in (0, 1):
        d = now.date() + dt.timedelta(days=day_offset)
        for hour, minute in PUBLISH_SLOTS_IST:
            candidate = dt.datetime.combine(d, dt.time(hour, minute, 0), tzinfo=IST)
            if candidate >= cutoff:
                return candidate.isoformat()

    # Fallback unreachable because tomorrow's first slot is always >= cutoff
    tomorrow_first = dt.datetime.combine(
        now.date() + dt.timedelta(days=1),
        dt.time(PUBLISH_SLOTS_IST[0][0], PUBLISH_SLOTS_IST[0][1], 0),
        tzinfo=IST,
    )
    return tomorrow_first.isoformat()


def iter_upcoming_slots_ist(
    now_ist: dt.datetime | None = None,
    min_lead_minutes: int = MIN_LEAD_MINUTES,
    horizon_hours: int = PRESCHEDULE_HORIZON_HOURS,
) -> list[str]:
    """Return ordered 4h IST slot ISO timestamps from min_lead_minutes up to horizon_hours ahead."""
    now = now_ist.astimezone(IST) if now_ist else dt.datetime.now(IST)
    cutoff = now + dt.timedelta(minutes=min_lead_minutes)
    horizon_end = now + dt.timedelta(hours=horizon_hours)
    max_days = max(3, int(math.ceil(horizon_hours / 24.0)) + 2)
    out: list[str] = []
    for day_offset in range(0, max_days):
        d = now.date() + dt.timedelta(days=day_offset)
        for hour, minute in PUBLISH_SLOTS_IST:
            cand = dt.datetime.combine(d, dt.time(hour, minute, 0), tzinfo=IST)
            if cutoff <= cand <= horizon_end:
                out.append(cand.isoformat())
    return out


def iter_recent_slots_ist(now_ist: dt.datetime | None = None, lookback_hours: int = 24) -> list[str]:
    """Return ordered 4h IST slots that occurred in the trailing lookback_hours window."""
    now = now_ist.astimezone(IST) if now_ist else dt.datetime.now(IST)
    start = now - dt.timedelta(hours=lookback_hours)
    out: list[str] = []
    for day_offset in (-2, -1, 0):
        d = now.date() + dt.timedelta(days=day_offset)
        for hour, minute in PUBLISH_SLOTS_IST:
            cand = dt.datetime.combine(d, dt.time(hour, minute, 0), tzinfo=IST)
            if start <= cand <= now:
                out.append(cand.isoformat())
    return out


def get_oauth_client_info() -> dict[str, str | None]:
    """Return non-secret OAuth project_id and client_id metadata (never exposing secrets/tokens)."""
    client_data = _decode_json_env("YT_CLIENT_SECRET_JSON") or _decode_json_env("YOUTUBE_CLIENT_SECRET_JSON")
    if not client_data and CLIENT_SECRET_FILE.exists():
        try:
            client_data = json.loads(CLIENT_SECRET_FILE.read_text(encoding="utf-8"))
        except Exception:
            client_data = None
    token_data = _decode_json_env("YT_TOKEN_JSON") or _decode_json_env("YOUTUBE_TOKEN_JSON")
    if not token_data and TOKEN_FILE.exists():
        try:
            token_data = json.loads(TOKEN_FILE.read_text(encoding="utf-8"))
        except Exception:
            token_data = None
    blk = ((client_data or {}).get("installed") or (client_data or {}).get("web") or {})
    return {
        "project_id": blk.get("project_id"),
        "client_id": blk.get("client_id") or (token_data or {}).get("client_id"),
        "token_client_id": (token_data or {}).get("client_id"),
    }


def _load_history_dict() -> dict[str, Any]:
    if HISTORY_PATH.exists():
        try:
            data = json.loads(HISTORY_PATH.read_text(encoding="utf-8"))
            if isinstance(data, dict):
                data.setdefault("episodes", [])
                data.setdefault("slot_events", [])
                return data
        except Exception:
            pass
    return {"channel": "@dreamworldstales", "protagonist": "Greyish-wolf", "episodes": [], "slot_events": []}


def _save_history_dict(data: dict[str, Any]):
    HISTORY_PATH.parent.mkdir(parents=True, exist_ok=True)
    tmp = HISTORY_PATH.with_suffix(f".tmp.{os.getpid()}.{threading.get_ident()}")
    tmp.write_text(json.dumps(data, indent=2), encoding="utf-8")
    tmp.replace(HISTORY_PATH)


def record_slot_event(
    slot_ist: str,
    status: str,
    source: str = "youtube_uploader",
    episode_number: int | None = None,
    video_id: str | None = None,
    error_reason: str | None = None,
):
    """Record or update a 4h IST slot status (filled|attempted|quota_blocked|skipped_missed) atomically."""
    if not slot_ist:
        return
    with _HISTORY_LOCK:
        hist = _load_history_dict()
        events: list[dict[str, Any]] = list(hist.get("slot_events") or [])
        entry: dict[str, Any] = {
            "slot_ist": slot_ist,
            "status": status,
            "source": source,
            "recorded_at_ist": dt.datetime.now(IST).isoformat(),
        }
        if episode_number is not None:
            entry["episode_number"] = int(episode_number)
        if video_id:
            entry["video_id"] = str(video_id)
        if error_reason:
            entry["error_reason"] = str(error_reason)[:240]

        replaced = False
        for idx, prev in enumerate(events):
            if prev.get("slot_ist") == slot_ist:
                # Never overwrite a confirmed 'filled' entry with a non-filled fallback note
                if prev.get("status") == "filled" and status != "filled":
                    replaced = True
                    break
                events[idx] = entry
                replaced = True
                break
        if not replaced:
            events.append(entry)
        events.sort(key=lambda e: str(e.get("slot_ist", "")))
        hist["slot_events"] = events[-150:]
        _save_history_dict(hist)


def save_quota_blocked(reason: str, slot_ist: str | None = None, cooldown_minutes: int = QUOTA_COOLDOWN_MINUTES):
    """Persist quota cooldown window so worker avoids hammering Google API while retaining queue."""
    try:
        WORK_DIR.mkdir(parents=True, exist_ok=True)
        now = dt.datetime.now(IST)
        retry_dt = now + dt.timedelta(minutes=cooldown_minutes)
        payload = {
            "quota_blocked": True,
            "reason": reason,
            "slot_ist": slot_ist,
            "blocked_at_ist": now.isoformat(),
            "retry_after_ist": retry_dt.isoformat(),
        }
        tmp = QUOTA_STATE_FILE.with_suffix(".tmp")
        tmp.write_text(json.dumps(payload, indent=2), encoding="utf-8")
        tmp.replace(QUOTA_STATE_FILE)
    except Exception:
        pass


def get_quota_cooldown_remaining() -> tuple[bool, str | None, int]:
    """Return (is_blocked, reason, remaining_minutes) if a recent quota/uploadLimit cooldown is active."""
    if not QUOTA_STATE_FILE.exists():
        return False, None, 0
    try:
        data = json.loads(QUOTA_STATE_FILE.read_text(encoding="utf-8"))
        if not data.get("quota_blocked"):
            return False, None, 0
        retry_dt = dt.datetime.fromisoformat(str(data["retry_after_ist"]))
        now = dt.datetime.now(IST)
        rem_sec = (retry_dt - now).total_seconds()
        if rem_sec <= 0:
            return False, None, 0
        return True, data.get("reason"), max(1, int(round(rem_sec / 60.0)))
    except Exception:
        return False, None, 0


def clear_quota_blocked():
    try:
        QUOTA_STATE_FILE.unlink(missing_ok=True)
    except Exception:
        pass


def load_youtube_credentials(open_browser: bool = True) -> Credentials:
    """Load OAuth credentials from GitHub Secrets env vars, falling back to local credentials/*.json."""
    token_data = _decode_json_env("YT_TOKEN_JSON") or _decode_json_env("YOUTUBE_TOKEN_JSON")
    client_data = _decode_json_env("YT_CLIENT_SECRET_JSON") or _decode_json_env("YOUTUBE_CLIENT_SECRET_JSON")

    creds: Credentials | None = None
    used_local_token = False

    if token_data:
        creds = Credentials.from_authorized_user_info(token_data, SCOPES)
    elif TOKEN_FILE.exists():
        creds = Credentials.from_authorized_user_file(str(TOKEN_FILE), SCOPES)
        used_local_token = True

    if creds and creds.expired and creds.refresh_token:
        try:
            creds.refresh(Request())
        except Exception as exc:
            err_s = str(exc)
            if "invalid_grant" in err_s.lower():
                raise RuntimeError(
                    "YouTube OAuth refresh token expired or revoked (Google Cloud 'Testing' apps expire tokens every 7 days). "
                    "Publish app to 'In production' or re-run `python youtube_uploader.py --auth` locally and update GitHub Secrets "
                    "YOUTUBE_TOKEN_JSON / YT_TOKEN_JSON."
                ) from exc
            raise
        if used_local_token:
            TOKEN_FILE.write_text(creds.to_json(), encoding="utf-8")

    if creds and creds.valid:
        return creds

    # Local interactive fallback only if running locally with client_secret.json and no valid token yet
    if os.environ.get("CI"):
        raise RuntimeError(
            "YouTube OAuth token missing or invalid in CI. Set GitHub Secrets YT_CLIENT_SECRET_JSON and YT_TOKEN_JSON (see CLOUD_SETUP.md)."
        )

    if client_data:
        flow = InstalledAppFlow.from_client_config(client_data, SCOPES)
    elif CLIENT_SECRET_FILE.exists():
        flow = InstalledAppFlow.from_client_secrets_file(str(CLIENT_SECRET_FILE), SCOPES)
    else:
        raise FileNotFoundError(
            f"Missing YouTube OAuth credentials. Set YT_CLIENT_SECRET_JSON + YT_TOKEN_JSON or place files in {CREDS_DIR}."
        )

    # Force unbuffered flush so OAuth URL is immediately visible even under redirected stdout
    import sys
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(line_buffering=True)
    creds = flow.run_local_server(
        port=0,
        access_type="offline",
        prompt="select_account consent",
        open_browser=open_browser,
    )
    CREDS_DIR.mkdir(parents=True, exist_ok=True)
    TOKEN_FILE.write_text(creds.to_json(), encoding="utf-8")
    return creds


def build_metadata(episode: dict[str, Any], publish_at: str | None, public_now: bool = False) -> dict[str, Any]:
    raw_title = episode.get("title", f"In This Town Episode #{episode.get('episode_number', 1)} #Shorts").strip()
    if "#Shorts" not in raw_title and "#shorts" not in raw_title:
        raw_title = f"{raw_title} #Shorts"
    title = raw_title[:100]

    hook = episode.get("hook", "")
    ep_num = episode.get("episode_number", 1)
    description = (
        f"{hook}\n\n"
        f"Episode #{ep_num} starring Greyish-wolf on @dreamworldstales!\n"
        "New 60 FPS Roblox-style 3D storytime Shorts drop every 4 hours (12 AM, 4 AM, 8 AM, 12 PM, 4 PM & 8 PM IST).\n\n"
        "Subscribe so you never miss the next wild universe twist!\n"
        "#Shorts #Roblox #RobloxStorytime #GreyishWolf #DreamWorldsTales #InThisTown #3DAnimation #RobloxShorts"
    )

    status_obj: dict[str, Any] = {
        "privacyStatus": "public" if public_now else "private",
        "selfDeclaredMadeForKids": False,
    }
    if not public_now and publish_at:
        status_obj["publishAt"] = publish_at

    return {
        "snippet": {
            "title": title,
            "description": description,
            "tags": [
                "shorts",
                "roblox",
                "roblox storytime",
                "greyish-wolf",
                "dreamworldstales",
                "in this town",
                "roblox animation",
                "3d storytime",
                "blender 3d",
            ],
            "categoryId": "20",
            "defaultLanguage": "en",
        },
        "status": status_obj,
    }


def handle_quota_http_error(exc: HttpError, publish_at: str | None) -> dict[str, Any] | None:
    """Detect daily YouTube quotaExceeded/uploadLimitExceeded errors and return graceful skip metadata."""
    status = getattr(getattr(exc, "resp", None), "status", None)
    raw = exc.content.decode("utf-8", errors="ignore") if isinstance(getattr(exc, "content", None), bytes) else str(exc)
    reasons = set()
    try:
        payload = json.loads(raw)
        for err in payload.get("error", {}).get("errors", []):
            if err.get("reason"):
                reasons.add(str(err["reason"]))
    except Exception:
        pass
    low = raw.lower()
    if "quotaexceeded" in low:
        reasons.add("quotaExceeded")
    if "uploadlimitexceeded" in low:
        reasons.add("uploadLimitExceeded")
    if reasons & {"quotaExceeded", "uploadLimitExceeded"} or (status in (403, 429) and ("quota" in low or "uploadlimit" in low)):
        reason_str = ",".join(sorted(reasons)) or f"http_{status}"
        print(
            f"[youtube_uploader] WARNING: YouTube API limit hit ({reason_str}); "
            "skipping upload safely without modifying episodes/history.json."
        )
        return {
            "video_id": None,
            "publish_at": publish_at,
            "dry_run": False,
            "quota_exceeded": True,
            "error_reason": reason_str,
        }
    return None


def fetch_live_youtube_uploads() -> tuple[list[dict[str, Any]], str | None]:
    """Fetch recent channel uploads once via YouTube Data API v3; return (items, error_reason)."""
    try:
        creds = load_youtube_credentials(open_browser=False)
        youtube = build("youtube", "v3", credentials=creds)
        ch_resp = youtube.channels().list(part="contentDetails", mine=True).execute()
        items = ch_resp.get("items", [])
        if not items:
            return [], "no_channel"
        uploads_pl = items[0].get("contentDetails", {}).get("relatedPlaylists", {}).get("uploads")
        if not uploads_pl:
            return [], "no_uploads_playlist"
        pl_resp = youtube.playlistItems().list(part="contentDetails", playlistId=uploads_pl, maxResults=50).execute()
        vids = [it["contentDetails"]["videoId"] for it in pl_resp.get("items", []) if it.get("contentDetails", {}).get("videoId")][:50]
        if not vids:
            return [], None
        v_resp = youtube.videos().list(part="status,snippet", id=",".join(vids)).execute()
        return list(v_resp.get("items", [])), None
    except HttpError as exc:
        q = handle_quota_http_error(exc, None)
        if q is not None:
            save_quota_blocked(str(q.get("error_reason") or "quotaExceeded"))
            return [], f"quota:{q.get('error_reason')}"
        return [], str(exc)
    except Exception as exc:
        return [], str(exc)


def is_slot_already_covered(
    target_publish_at: str,
    check_youtube_api: bool = True,
    window_minutes: int = DEFAULT_SLOT_WINDOW_MINUTES,
    live_videos: list[dict[str, Any]] | None = None,
) -> tuple[bool, str]:
    """Check episodes/history.json and live YouTube Studio uploads so PC & CI never double-upload a 4h IST slot."""
    try:
        target_dt = dt.datetime.fromisoformat(target_publish_at.replace("Z", "+00:00")).astimezone(dt.timezone.utc)
    except Exception:
        return False, "invalid_target_timestamp"

    known_vid_slots: dict[str, dt.datetime] = {}
    # 1. Local/repo history check
    if HISTORY_PATH.exists():
        try:
            hist = json.loads(HISTORY_PATH.read_text(encoding="utf-8"))
            for ep in hist.get("episodes", []):
                if not ep.get("youtube_video_id"):
                    continue
                pub_raw = ep.get("publish_at_ist")
                if not pub_raw:
                    continue
                try:
                    ep_dt = dt.datetime.fromisoformat(str(pub_raw).replace("Z", "+00:00")).astimezone(dt.timezone.utc)
                except Exception:
                    continue
                known_vid_slots[str(ep["youtube_video_id"])] = ep_dt
                if abs((ep_dt - target_dt).total_seconds()) <= window_minutes * 60:
                    return True, f"history.json Episode #{ep.get('episode_number')} ({ep.get('youtube_video_id')}) at {pub_raw}"
        except Exception:
            pass

    # 2. Live YouTube API check (catches PC uploads even before history.json is committed)
    if live_videos is None:
        if not check_youtube_api:
            return False, "open_local"
        live_videos, err_reason = fetch_live_youtube_uploads()
        if err_reason:
            print(f"[youtube_uploader] Slot check fallback ({err_reason}); treating slot as open.")
            return False, f"unverified:{err_reason}"

    for v in live_videos:
        vid = str(v.get("id") or "")
        st = v.get("status", {})
        sn = v.get("snippet", {})
        # Prefer explicit scheduled publishAt; only fallback to public publishedAt if this video isn't already bound to a different slot in history.json
        explicit_pub = st.get("publishAt")
        ts = explicit_pub or (sn.get("publishedAt") if st.get("privacyStatus") == "public" else None)
        if not ts:
            continue
        try:
            v_dt = dt.datetime.fromisoformat(ts.replace("Z", "+00:00")).astimezone(dt.timezone.utc)
        except Exception:
            continue
        if not explicit_pub and vid in known_vid_slots:
            if abs((known_vid_slots[vid] - target_dt).total_seconds()) > window_minutes * 60:
                continue
        if abs((v_dt - target_dt).total_seconds()) <= window_minutes * 60:
            return True, f"youtube video {vid} ('{sn.get('title', '')[:40]}') at {ts}"
    return False, "open"


def find_next_open_slot_ist(
    now_ist: dt.datetime | None = None,
    min_lead_minutes: int = MIN_LEAD_MINUTES,
    horizon_hours: int = PRESCHEDULE_HORIZON_HOURS,
    check_youtube_api: bool = True,
    window_minutes: int = DEFAULT_SLOT_WINDOW_MINUTES,
) -> tuple[str | None, list[dict[str, str]], str | None]:
    """Return (next_open_slot_iso, covered_slots, quota_error) across upcoming 4h IST slots."""
    live_videos: list[dict[str, Any]] | None = None
    quota_err: str | None = None
    if check_youtube_api:
        live_videos, err = fetch_live_youtube_uploads()
        if err and err.startswith("quota:"):
            quota_err = err
            live_videos = []
        elif err:
            live_videos = None

    covered_list: list[dict[str, str]] = []
    for slot_iso in iter_upcoming_slots_ist(now_ist=now_ist, min_lead_minutes=min_lead_minutes, horizon_hours=horizon_hours):
        covered, reason = is_slot_already_covered(
            slot_iso,
            check_youtube_api=False if live_videos is not None else check_youtube_api,
            window_minutes=window_minutes,
            live_videos=live_videos,
        )
        if covered:
            covered_list.append({"slot_ist": slot_iso, "reason": reason})
            continue
        return slot_iso, covered_list, quota_err
    return None, covered_list, quota_err


def sync_slot_ledger(
    now_ist: dt.datetime | None = None,
    check_youtube_api: bool = True,
    horizon_hours: int = PRESCHEDULE_HORIZON_HOURS,
) -> list[dict[str, Any]]:
    """Audit recent 24h + upcoming 200h 4h IST slots against history.json & live YouTube, logging missed past slots."""
    now = now_ist.astimezone(IST) if now_ist else dt.datetime.now(IST)
    live_videos: list[dict[str, Any]] | None = None
    if check_youtube_api:
        live_videos, err = fetch_live_youtube_uploads()
        if err:
            live_videos = []

    hist = _load_history_dict()
    event_map = {e.get("slot_ist"): e for e in (hist.get("slot_events") or []) if e.get("slot_ist")}
    all_slots = iter_recent_slots_ist(now, lookback_hours=24) + iter_upcoming_slots_ist(now, horizon_hours=horizon_hours)

    ledger: list[dict[str, Any]] = []
    for slot_iso in dict.fromkeys(all_slots):
        slot_dt = dt.datetime.fromisoformat(slot_iso)
        covered, reason = is_slot_already_covered(
            slot_iso,
            check_youtube_api=False,
            live_videos=live_videos,
        )
        ev = event_map.get(slot_iso)
        is_upcoming = slot_dt >= now + dt.timedelta(minutes=MIN_LEAD_MINUTES)
        if covered:
            if not ev or ev.get("status") != "filled":
                record_slot_event(slot_iso, "filled", source="youtube_live_audit", error_reason=None)
            ledger.append({"slot_ist": slot_iso, "upcoming": is_upcoming, "status": "filled", "detail": reason})
        elif not is_upcoming:
            if ev and ev.get("status") in ("quota_blocked", "attempted"):
                ledger.append({"slot_ist": slot_iso, "upcoming": False, "status": ev["status"], "detail": ev.get("error_reason", "")})
            else:
                reason_miss = "missed_window_offline_or_ci_timeout"
                record_slot_event(slot_iso, "skipped_missed", source="slot_audit", error_reason=reason_miss)
                ledger.append({"slot_ist": slot_iso, "upcoming": False, "status": "skipped_missed", "detail": reason_miss})
        else:
            if ev and ev.get("status") == "quota_blocked":
                ledger.append({"slot_ist": slot_iso, "upcoming": True, "status": "quota_blocked", "detail": ev.get("error_reason", "")})
            else:
                ledger.append({"slot_ist": slot_iso, "upcoming": True, "status": "open", "detail": "ready_to_schedule"})
    return ledger


def upload_video(
    video_path: Path,
    script_path: Path,
    dry_run: bool = False,
    public_now: bool = False,
    publish_at_override: str | None = None,
    skip_if_covered: bool = True,
) -> dict[str, Any]:
    if not video_path.exists():
        raise FileNotFoundError(f"Video file not found: {video_path}")
    episode = json.loads(script_path.read_text(encoding="utf-8"))
    if public_now:
        publish_at = None
    elif publish_at_override:
        publish_at = publish_at_override
    elif skip_if_covered:
        next_open, _, _ = find_next_open_slot_ist(check_youtube_api=not dry_run)
        publish_at = next_open or compute_publish_at_ist()
    else:
        publish_at = compute_publish_at_ist()
    body = build_metadata(episode, publish_at, public_now=public_now)

    print(f"Upload target: {video_path.name} ({video_path.stat().st_size / (1024*1024):.1f} MB)")
    print(f"Title: {body['snippet']['title']}")
    print("Visibility: public (immediate)" if public_now else f"Scheduled release (next IST slot): {publish_at}")

    if not public_now and publish_at and skip_if_covered:
        covered, reason = is_slot_already_covered(publish_at, check_youtube_api=not dry_run)
        if covered:
            record_slot_event(publish_at, "filled", source="duplicate_prevent")
            print(f"[youtube_uploader] Duplicate prevention: slot {publish_at} already covered by {reason}; skipping upload.")
            return {"video_id": None, "publish_at": publish_at, "dry_run": dry_run, "already_covered": True, "quota_exceeded": False, "covered_reason": reason}

    if dry_run:
        has_secret = bool(os.environ.get("YT_CLIENT_SECRET_JSON") or CLIENT_SECRET_FILE.exists())
        has_token = bool(os.environ.get("YT_TOKEN_JSON") or TOKEN_FILE.exists())
        print(f"DRY RUN OK (YT_CLIENT_SECRET_JSON present={has_secret}, YT_TOKEN_JSON present={has_token})")
        return {"video_id": None, "publish_at": publish_at, "dry_run": True, "already_covered": False, "quota_exceeded": False}

    if not public_now:
        q_active, q_reason, q_mins = get_quota_cooldown_remaining()
        if q_active:
            if publish_at:
                record_slot_event(publish_at, "quota_blocked", source="quota_cooldown", episode_number=episode.get("episode_number"), error_reason=q_reason)
            print(f"[youtube_uploader] Quota cooldown active ({q_reason}, {q_mins}m left); keeping file in queue safely.")
            return {"video_id": None, "publish_at": publish_at, "dry_run": False, "already_covered": False, "quota_exceeded": True, "error_reason": q_reason}

    if publish_at:
        record_slot_event(publish_at, "attempted", source="upload_start", episode_number=episode.get("episode_number"))

    last_exc: Exception | None = None
    for attempt in range(3):
        try:
            creds = load_youtube_credentials()
            youtube = build("youtube", "v3", credentials=creds)

            media = MediaFileUpload(str(video_path), chunksize=8 * 1024 * 1024, resumable=True, mimetype="video/mp4")
            request = youtube.videos().insert(part="snippet,status", body=body, media_body=media)

            response = None
            while response is None:
                status, response = request.next_chunk()
                if status:
                    print(f"Upload progress: {int(status.progress() * 100)}%")

            vid = response.get("id")
            clear_quota_blocked()
            if publish_at:
                record_slot_event(publish_at, "filled", source="upload_complete", episode_number=episode.get("episode_number"), video_id=vid)
            print(f"Upload COMPLETE! Video ID: {vid} (https://youtube.com/shorts/{vid}), scheduled for {publish_at}")
            return {"video_id": vid, "publish_at": publish_at, "dry_run": False, "already_covered": False, "quota_exceeded": False}
        except HttpError as exc:
            handled = handle_quota_http_error(exc, publish_at)
            if handled is not None:
                save_quota_blocked(str(handled.get("error_reason") or "quotaExceeded"), slot_ist=publish_at)
                if publish_at:
                    record_slot_event(publish_at, "quota_blocked", source="upload_http_error", episode_number=episode.get("episode_number"), error_reason=handled.get("error_reason"))
                return handled
            last_exc = exc
            http_status = getattr(getattr(exc, "resp", None), "status", 0)
            if http_status in (500, 502, 503, 504) and attempt < 2:
                time.sleep(3 * (attempt + 1))
                continue
            break
        except Exception as exc:
            last_exc = exc
            if attempt < 2:
                time.sleep(3 * (attempt + 1))
                continue
            break

    err_msg = str(last_exc) if last_exc else "unknown_upload_error"
    if publish_at:
        record_slot_event(publish_at, "attempted", source="upload_transient_error", episode_number=episode.get("episode_number"), error_reason=err_msg)
    print(f"[youtube_uploader] WARNING: transient upload failure for {video_path.name} ({err_msg}); keeping video in queue.")
    return {
        "video_id": None,
        "publish_at": publish_at,
        "dry_run": False,
        "already_covered": False,
        "quota_exceeded": False,
        "transient_error": err_msg,
    }


def authenticate_and_verify(open_browser: bool = True, expected_channel_id: str | None = None) -> dict[str, Any]:
    """Run local OAuth flow (or validate existing token) and print channel info + secret hints."""
    creds = load_youtube_credentials(open_browser=open_browser)
    youtube = build("youtube", "v3", credentials=creds)
    resp = youtube.channels().list(part="snippet,statistics", mine=True).execute()
    items = resp.get("items", [])
    if items:
        ch = items[0]
        cid = ch.get("id", "")
        title = ch["snippet"]["title"]
        handle = ch["snippet"].get("customUrl", "")
        subs = ch.get("statistics", {}).get("subscriberCount", "?")
        print(f"Authenticated YouTube channel: {title} ({handle}) | Channel ID: {cid} | Subscribers: {subs}")
        if expected_channel_id and cid != expected_channel_id:
            raise RuntimeError(
                f"Authenticated channel mismatch: got {cid} ({title} / {handle}), expected {expected_channel_id}."
            )
    else:
        print("Authenticated successfully (no channel metadata returned).")
        if expected_channel_id:
            raise RuntimeError(f"Expected channel ID {expected_channel_id}, but channels.list(mine=True) returned empty.")
    print(f"Token saved at: {TOKEN_FILE}")
    print("Next for GitHub Actions: paste credentials/client_secret.json into YT_CLIENT_SECRET_JSON")
    print("and credentials/token.json into YT_TOKEN_JSON (or YOUTUBE_TOKEN_JSON) in your GitHub repository Secrets.")
    return resp


def main():
    parser = argparse.ArgumentParser(description="Upload Greyish-wolf Short to YouTube (4-hour IST slots)")
    parser.add_argument("--auth", action="store_true", help="Authenticate YouTube OAuth and save credentials/token.json")
    parser.add_argument("--no-browser", action="store_true", help="Do not auto-open OS default browser during OAuth")
    parser.add_argument("--expected-channel-id", type=str, default=None, help="Verify mine=True matches this channel ID")
    parser.add_argument("--video", type=Path, required=False)
    parser.add_argument("--script", type=Path, default=BASE_DIR / "work" / "episode_script.json")
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--public", action="store_true", help="Upload immediately as public instead of scheduling")
    parser.add_argument("--check-slot", action="store_true", help="Check whether the next 4h IST slot is already covered")
    parser.add_argument("--verify-auth", action="store_true", help="Verify cached/env OAuth credentials headlessly against YouTube API")
    parser.add_argument("--diagnostics", action="store_true", help="Audit 4h IST slot ledger and OAuth client info")
    args = parser.parse_args()

    if args.verify_auth:
        authenticate_and_verify(open_browser=False, expected_channel_id=args.expected_channel_id)
        return

    if args.diagnostics:
        info = get_oauth_client_info()
        ledger = sync_slot_ledger(check_youtube_api=not args.dry_run)
        next_open, covered_upcoming, qerr = find_next_open_slot_ist(check_youtube_api=not args.dry_run)
        upcoming_rows = [r for r in ledger if r.get("upcoming")]
        filled_upcoming = [r for r in upcoming_rows if r.get("status") == "filled"]
        print(f"OAUTH_CLIENT: project_id={info.get('project_id')} client_id={info.get('client_id')}")
        print(f"PRESCHEDULED_UPCOMING: {len(filled_upcoming)}/{len(upcoming_rows)} (covered={len(covered_upcoming)})")
        print(f"NEXT_OPEN_SLOT: {next_open} quota_err={qerr}")
        for row in ledger:
            print(f"  SLOT {row['slot_ist']} -> {row['status']} ({row['detail']})")
        return

    if args.check_slot:
        slot = compute_publish_at_ist()
        covered, reason = is_slot_already_covered(slot, check_youtube_api=True)
        print(f"SLOT_CHECK target={slot} status={'COVERED' if covered else 'OPEN'} reason={reason}")
        return

    if args.auth:
        authenticate_and_verify(
            open_browser=not args.no_browser,
            expected_channel_id=args.expected_channel_id,
        )
        return

    if not args.video:
        parser.error("--video is required unless --auth is passed")
    upload_video(args.video, args.script, dry_run=args.dry_run, public_now=args.public)


if __name__ == "__main__":
    main()
