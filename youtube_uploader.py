"""YouTube Data API v3 uploader for Greyish-wolf (@dreamworldstales) with 4-hour IST scheduling."""

from __future__ import annotations

import win_silent  # noqa: E402,F401

import argparse
import base64
import datetime as dt
import json
import os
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

SCOPES = ["https://www.googleapis.com/auth/youtube.upload", "https://www.googleapis.com/auth/youtube.readonly"]
IST = dt.timezone(dt.timedelta(hours=5, minutes=30))
PUBLISH_SLOTS_IST = [(0, 0), (4, 0), (8, 0), (12, 0), (16, 0), (20, 0)]
MIN_LEAD_MINUTES = 15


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
        creds.refresh(Request())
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


def is_slot_already_covered(
    target_publish_at: str,
    check_youtube_api: bool = True,
    window_minutes: int = 90,
) -> tuple[bool, str]:
    """Check episodes/history.json and live YouTube Studio uploads so PC & CI never double-upload a 4h IST slot."""
    try:
        target_dt = dt.datetime.fromisoformat(target_publish_at.replace("Z", "+00:00")).astimezone(dt.timezone.utc)
    except Exception:
        return False, "invalid_target_timestamp"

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
                if abs((ep_dt - target_dt).total_seconds()) <= window_minutes * 60:
                    return True, f"history.json Episode #{ep.get('episode_number')} ({ep.get('youtube_video_id')}) at {pub_raw}"
        except Exception:
            pass

    # 2. Live YouTube API check (catches PC uploads even before history.json is committed)
    if not check_youtube_api:
        return False, "open_local"
    try:
        creds = load_youtube_credentials(open_browser=False)
        youtube = build("youtube", "v3", credentials=creds)
        ch_resp = youtube.channels().list(part="contentDetails", mine=True).execute()
        items = ch_resp.get("items", [])
        if not items:
            return False, "open_no_channel"
        uploads_pl = items[0].get("contentDetails", {}).get("relatedPlaylists", {}).get("uploads")
        if not uploads_pl:
            return False, "open_no_uploads_playlist"
        pl_resp = youtube.playlistItems().list(part="contentDetails", playlistId=uploads_pl, maxResults=10).execute()
        vids = [it["contentDetails"]["videoId"] for it in pl_resp.get("items", []) if it.get("contentDetails", {}).get("videoId")]
        if not vids:
            return False, "open_empty_uploads"
        v_resp = youtube.videos().list(part="status,snippet", id=",".join(vids)).execute()
        for v in v_resp.get("items", []):
            vid = v.get("id")
            st = v.get("status", {})
            sn = v.get("snippet", {})
            ts = st.get("publishAt") or sn.get("publishedAt")
            if not ts:
                continue
            try:
                v_dt = dt.datetime.fromisoformat(ts.replace("Z", "+00:00")).astimezone(dt.timezone.utc)
            except Exception:
                continue
            if abs((v_dt - target_dt).total_seconds()) <= window_minutes * 60:
                return True, f"youtube video {vid} ('{sn.get('title', '')[:40]}') at {ts}"
        return False, "open"
    except Exception as exc:
        print(f"[youtube_uploader] Slot check fallback ({exc}); treating slot as open.")
        return False, f"unverified:{exc}"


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
    publish_at = None if public_now else (publish_at_override or compute_publish_at_ist())
    body = build_metadata(episode, publish_at, public_now=public_now)

    print(f"Upload target: {video_path.name} ({video_path.stat().st_size / (1024*1024):.1f} MB)")
    print(f"Title: {body['snippet']['title']}")
    print("Visibility: public (immediate)" if public_now else f"Scheduled release (next IST slot): {publish_at}")

    if not public_now and publish_at and skip_if_covered:
        covered, reason = is_slot_already_covered(publish_at, check_youtube_api=not dry_run)
        if covered:
            print(f"[youtube_uploader] Duplicate prevention: slot {publish_at} already covered by {reason}; skipping upload.")
            return {"video_id": None, "publish_at": publish_at, "dry_run": dry_run, "already_covered": True, "quota_exceeded": False, "covered_reason": reason}

    if dry_run:
        has_secret = bool(os.environ.get("YT_CLIENT_SECRET_JSON") or CLIENT_SECRET_FILE.exists())
        has_token = bool(os.environ.get("YT_TOKEN_JSON") or TOKEN_FILE.exists())
        print(f"DRY RUN OK (YT_CLIENT_SECRET_JSON present={has_secret}, YT_TOKEN_JSON present={has_token})")
        return {"video_id": None, "publish_at": publish_at, "dry_run": True, "already_covered": False, "quota_exceeded": False}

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
        print(f"Upload COMPLETE! Video ID: {vid} (https://youtube.com/shorts/{vid}), scheduled for {publish_at}")
        return {"video_id": vid, "publish_at": publish_at, "dry_run": False, "already_covered": False, "quota_exceeded": False}
    except HttpError as exc:
        handled = handle_quota_http_error(exc, publish_at)
        if handled is not None:
            return handled
        raise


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
    args = parser.parse_args()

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
