"""Autonomous Performance & Visual Post-Mortem Learner for Greyish-wolf (@dreamworldstales)."""

from __future__ import annotations

import win_silent  # noqa: E402,F401

import argparse
import datetime as dt
import json
import os
import re
import subprocess
import sys
from pathlib import Path
from typing import Any

from youtube_uploader import IST, load_youtube_credentials

BASE_DIR = Path(__file__).resolve().parent
EPISODES_DIR = BASE_DIR / "episodes"
HISTORY_PATH = EPISODES_DIR / "history.json"
WORK_DIR = BASE_DIR / "work"
QA_REPORT_PATH = WORK_DIR / "qa" / "qa_alignment_report.json"
GNEEF_DOC_PATH = BASE_DIR / "GNEEF_QUALITY_STANDARD.md"
LESSONS_PATH = BASE_DIR / "LEARNED_LESSONS.md"
WATCH_PY_PATH = BASE_DIR / ".agents" / "skills" / "watch" / "scripts" / "watch.py"

DEFAULT_VISUAL_RULES = {
    "always_dutch_hook_frame0": True,
    "min_motion_delta_non_freeze": 0.70,
    "require_prop_unplug_motion": True,
    "min_unplug_motion_delta": 1.20,
    "prevent_arm_board_clip": True,
    "unobstructed_3qtr_plug_pull": True,
    "avoid_camera_obstruction": True,
    "shorts_safe_zone_margins": True,
    "forbid_floating_3d_text": True,
    "require_2d_face_plate": True,
    "forbid_legacy_3d_eyeballs": True,
    "require_dense_simple_shape_worlds": True,
    "require_world_pbr_textures": True,
    "forbid_prop_actor_overlap": True,
    "forbid_floating_doors": True,
    "require_prop_grounding": True,
    "require_sculpted_textured_hair": True,
}

DEFAULT_PACING_TARGETS = {
    "min_shots": 22,
    "max_sec_per_cut": 3.4,
    "target_words_min": 160,
    "target_words_max": 260,
    "max_hook_words": 15,
}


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


def load_gneed_standard_summary() -> list[str]:
    if not GNEEF_DOC_PATH.exists():
        return [
            "Open Frame 0 on a tilted Dutch-angle rule hook under 2 seconds.",
            "Match every narration noun/verb with animated 1:1 3D geometric props.",
            "Keep 1.5-2.5s shot cuts with continuous acting and zero static holds outside freeze-frames.",
        ]
    lines = GNEEF_DOC_PATH.read_text(encoding="utf-8", errors="ignore").splitlines()
    bullets = [l.strip("-* ").strip() for l in lines if l.strip().startswith(("-", "*")) and len(l.strip()) > 20]
    return bullets[:8]


def _parse_iso_duration_sec(dur_iso: str) -> float | None:
    m = re.match(r"PT(?:(\d+)H)?(?:(\d+)M)?(?:(\d+(?:\.\d+)?)S)?", dur_iso or "")
    if not m:
        return None
    h = int(m.group(1) or 0)
    mi = int(m.group(2) or 0)
    s = float(m.group(3) or 0.0)
    return round(h * 3600 + mi * 60 + s, 2)


def fetch_youtube_video_metrics(video_ids: list[str], offline: bool = False) -> tuple[dict[str, dict[str, Any]], bool]:
    """Query latest YouTube Data API v3 stats and optional Analytics retention metrics."""
    clean_ids = [v for v in dict.fromkeys(video_ids) if v]
    if offline or not clean_ids:
        return {}, False

    try:
        from googleapiclient.discovery import build
        from googleapiclient.errors import HttpError
    except ImportError as exc:
        print(f"[episode_learner] googleapiclient missing ({exc}); skipping API fetch.")
        return {}, False

    try:
        creds = load_youtube_credentials(open_browser=False)
    except Exception as exc:
        print(f"[episode_learner] YouTube OAuth unavailable ({exc}); falling back to cached history/local QA.")
        return {}, False

    youtube = build("youtube", "v3", credentials=creds)
    metrics_by_id: dict[str, dict[str, Any]] = {}
    analytics_available = False

    for start in range(0, len(clean_ids), 50):
        batch = clean_ids[start : start + 50]
        try:
            resp = youtube.videos().list(
                part="snippet,statistics,contentDetails",
                id=",".join(batch),
            ).execute()
        except Exception as exc:
            print(f"[episode_learner] Data API videos().list error: {exc}")
            continue

        for item in resp.get("items", []):
            vid = item.get("id")
            stats = item.get("statistics", {})
            snip = item.get("snippet", {})
            cdet = item.get("contentDetails", {})
            views = int(stats.get("viewCount", 0) or 0)
            likes = int(stats.get("likeCount", 0) or 0)
            comments = int(stats.get("commentCount", 0) or 0)
            eng_rate = round(((likes + comments) / float(views)) * 100.0, 2) if views > 0 else 0.0
            metrics_by_id[vid] = {
                "view_count": views,
                "like_count": likes,
                "comment_count": comments,
                "engagement_rate_pct": eng_rate,
                "duration_sec": _parse_iso_duration_sec(cdet.get("duration", "")),
                "published_at": snip.get("publishedAt"),
                "average_view_percentage": None,
                "average_view_duration_sec": None,
                "analytics_source": "youtube_data_api_v3",
                "metrics_updated_at_ist": dt.datetime.now(IST).isoformat(),
            }

    # Optional YouTube Analytics API retention query (falls back gracefully if scope/API disabled)
    scopes = set(getattr(creds, "scopes", None) or [])
    can_try_analytics = (not scopes) or any("analytics" in s for s in scopes)
    if metrics_by_id and can_try_analytics:
        try:
            yta = build("youtubeAnalytics", "v2", credentials=creds)
            today_str = dt.datetime.now(IST).strftime("%Y-%m-%d")
            start_str = (dt.datetime.now(IST) - dt.timedelta(days=90)).strftime("%Y-%m-%d")
            for vid in list(metrics_by_id.keys()):
                try:
                    aresp = yta.reports().query(
                        ids="channel==MINE",
                        startDate=start_str,
                        endDate=today_str,
                        metrics="averageViewPercentage,averageViewDuration",
                        filters=f"video=={vid}",
                    ).execute()
                    rows = aresp.get("rows") or []
                    if rows:
                        metrics_by_id[vid]["average_view_percentage"] = round(float(rows[0][0]), 2)
                        metrics_by_id[vid]["average_view_duration_sec"] = round(float(rows[0][1]), 2)
                        metrics_by_id[vid]["analytics_source"] = "youtube_analytics_v2+data_api_v3"
                        analytics_available = True
                except HttpError as exc:
                    if exc.resp.status in (401, 403):
                        break
                except Exception:
                    break
        except Exception:
            pass

    return metrics_by_id, analytics_available


def find_local_video_for_episode(ep_num: int) -> Path | None:
    if not EPISODES_DIR.exists():
        return None
    prefix = f"ep_{ep_num:04d}"
    candidates = sorted(EPISODES_DIR.glob(f"{prefix}*.mp4"), key=lambda p: p.stat().st_mtime, reverse=True)
    return candidates[0] if candidates else None


def run_watch_postmortem(video_path: Path) -> dict[str, Any]:
    """Run local Watch frame extraction & inspect pacing/resolution without external network dependency."""
    result: dict[str, Any] = {
        "video": str(video_path),
        "frames_extracted": 0,
        "watch_report_path": None,
    }
    if not WATCH_PY_PATH.exists() or not video_path.exists():
        return result

    out_dir = WORK_DIR / "qa" / "learner_watch" / video_path.stem
    out_dir.mkdir(parents=True, exist_ok=True)
    proc = subprocess.run(
        [
            sys.executable,
            "-c",
            "import sys, runpy; import win_silent; p = sys.argv[1]; sys.argv = sys.argv[1:]; runpy.run_path(p, run_name='__main__')",
            str(WATCH_PY_PATH),
            str(video_path),
            "--engine",
            "local",
            "--detail",
            "efficient",
            "--max-frames",
            "16",
            "--out-dir",
            str(out_dir),
            "--question",
            "Audit first-2s hook clarity, action motion, camera blocking, and 1:1 prop visibility",
        ],
        cwd=str(BASE_DIR),
        capture_output=True,
        text=True,
        creationflags=(subprocess.CREATE_NO_WINDOW if sys.platform == "win32" else 0),
    )
    rep = out_dir / "watch_postmortem.md"
    txt = proc.stdout or proc.stderr or ""
    rep.write_text(txt, encoding="utf-8")
    frame_hits = re.findall(r"frame_\d+\.jpg", txt)
    result["frames_extracted"] = len(frame_hits)
    result["watch_report_path"] = str(rep)
    return result


def _try_llm_postmortem(ep: dict[str, Any], metrics: dict[str, Any], issues: list[str], gneed_rules: list[str]) -> str | None:
    gemini_key = os.environ.get("GEMINI_API_KEY", "").strip()
    if not gemini_key:
        return None
    try:
        import urllib.request

        prompt = (
            "Write a 2-sentence surgical Gneef-standard Short post-mortem critique for Roblox 3D Short "
            f"Episode #{ep.get('episode_number')} ('{ep.get('title')}').\n"
            f"Hook: {ep.get('hook')}\nMetrics: {json.dumps(metrics)}\nDetected issues: {issues}\n"
            f"Gneef rules: {gneed_rules[:4]}"
        )
        url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash:generateContent?key={gemini_key}"
        body = json.dumps({
            "contents": [{"parts": [{"text": prompt}]}],
            "generationConfig": {"temperature": 0.3, "maxOutputTokens": 180},
        }).encode("utf-8")
        req = urllib.request.Request(url, data=body, headers={"Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=20) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        return data["candidates"][0]["content"]["parts"][0]["text"].strip()
    except Exception:
        return None


def critique_episode(
    ep: dict[str, Any],
    metrics: dict[str, Any] | None,
    qa_report: dict[str, Any] | None,
    avg_views: float,
    gneed_rules: list[str],
    use_watch: bool = True,
) -> dict[str, Any]:
    ep_num = int(ep.get("episode_number", 0))
    m = dict(metrics or ep.get("metrics") or {})
    views = int(m.get("view_count", 0) or 0)
    likes = int(m.get("like_count", 0) or 0)
    eng = float(m.get("engagement_rate_pct", 0.0) or 0.0)
    ret = m.get("average_view_percentage")
    shots_count = int(ep.get("shots", 0) or 0)
    word_count = int(ep.get("word_count", 0) or 0)
    hook_text = (ep.get("hook") or "").strip()
    hook_words = len(hook_text.split())

    prior_qa_warnings: list[str] = list(ep.get("qa_warnings") or [])
    if qa_report and len(qa_report.get("shots", [])) == shots_count:
        flagged = qa_report.get("auto_revise_shots") or []
        if flagged:
            prior_qa_warnings = [f"flagged_shots:{','.join(flagged)}"]

    # Calculate age in hours if published_at present
    age_hours = 24.0
    pub_iso = m.get("published_at") or ep.get("publish_at_ist")
    if pub_iso:
        try:
            pub_dt = dt.datetime.fromisoformat(pub_iso.replace("Z", "+00:00"))
            age_hours = max(0.0, (dt.datetime.now(dt.timezone.utc) - pub_dt.astimezone(dt.timezone.utc)).total_seconds() / 3600.0)
        except Exception:
            pass

    low_views = (age_hours >= 6.0 and views < max(500.0, avg_views * 0.65)) or (views < 100 and age_hours >= 3.0)
    low_eng = views >= 25 and eng < 3.0
    low_ret = ret is not None and float(ret) < 65.0
    needs_postmortem = bool(low_views or low_eng or low_ret or prior_qa_warnings or shots_count < 20 or hook_words > 15)

    findings: list[str] = []
    strengths: list[str] = []
    directives: list[str] = []

    if shots_count and shots_count < 20:
        avg_cut = round((word_count / 2.8) / max(1, shots_count), 2) if word_count else 3.2
        findings.append(f"Slow shot pacing ({shots_count} shots, est ~{avg_cut}s/cut vs 62-85s Gneef target >=22 shots).")
        directives.append("Keep 22-28 distinct camera cuts across a 62-85s standalone arc.")
    elif shots_count >= 22:
        strengths.append(f"Crisp Gneef-grade cut pacing ({shots_count} shots).")

    if hook_words > 15:
        findings.append(f"First-3-second hook too wordy ({hook_words} words); open with 'In this town, ...' under 15 words on Frame 0 dutch_hook.")
        directives.append("Open Shot 01 with 'In this town, ...' rule hook (<=15 words) on Frame 0 dutch_hook.")
    elif hook_words > 0:
        strengths.append(f"Punchy 'In this town' hook ({hook_words} words).")

    if prior_qa_warnings:
        findings.append(f"Logged QA alignment warnings: {', '.join(prior_qa_warnings)}.")
        directives.append("Enforce zero floating 3D text, UV-locked 2D graphic face plates (no protruding eyeballs), dense simple-shape PBR worlds, 1:1 prop visibility, and measurable motion delta.")

    if low_views:
        findings.append(f"Low early reach ({views} views after {age_hours:.1f}h); strengthen Frame 0 visual rule prop & cliffhanger twist.")
        directives.append("Open immediately on oversized rule prop/counter + high-contrast stakes in Frame 0.")
    if low_eng:
        findings.append(f"Low engagement ({likes} likes / {eng:.2f}% rate); increase mid-video comedic beat + shocking twist payoff.")
        directives.append("Deliver sharper comedic twist at 75% mark and punchy cutoff line.")
    if low_ret:
        findings.append(f"Retention drop-off ({ret:.1f}% avg view vs >=65% target); eliminate static mid-video dialogue.")
        directives.append("Ban consecutive static dialogue holds; alternate whip_pan / crash_zoom / prop_insert.")

    watch_meta = None
    if use_watch and needs_postmortem:
        local_mp4 = find_local_video_for_episode(ep_num)
        if local_mp4:
            watch_meta = run_watch_postmortem(local_mp4)

    tier = "viral" if views >= 10000 and eng >= 4.0 else ("growing" if views >= 500 else ("pending" if age_hours < 6.0 and not prior_qa_warnings else "needs_improvement"))
    summary_txt = " ".join(findings) if findings else "Clean Gneef pacing, hook length, and prop execution; preserve winning pattern."
    llm_note = _try_llm_postmortem(ep, m, findings, gneed_rules) if needs_postmortem else None
    if llm_note:
        summary_txt = f"{summary_txt} | LLM insight: {llm_note}"

    return {
        "episode_number": ep_num,
        "premise_id": ep.get("premise_id"),
        "environment_type": ep.get("environment_type", "town_square"),
        "title": ep.get("title"),
        "youtube_video_id": ep.get("youtube_video_id"),
        "performance_tier": tier,
        "metrics": m,
        "qa_warnings": prior_qa_warnings,
        "strengths": strengths,
        "findings": findings,
        "directives": directives,
        "watch_frames_checked": watch_meta["frames_extracted"] if watch_meta else 0,
        "post_mortem": summary_txt,
    }


def build_learned_rules(diagnostics: list[dict[str, Any]], history_eps: list[dict[str, Any]]) -> dict[str, Any]:
    sorted_by_views = sorted(diagnostics, key=lambda d: int((d.get("metrics") or {}).get("view_count", 0) or 0), reverse=True)
    preferred_envs = [d["environment_type"] for d in sorted_by_views if int((d.get("metrics") or {}).get("view_count", 0) or 0) >= 500 and d.get("environment_type")]
    if not preferred_envs:
        preferred_envs = ["town_square", "school_hallway", "kitchen", "haunted_park", "shrink_school", "gravity_city"]
    avoid_envs = [d["environment_type"] for d in diagnostics if d.get("performance_tier") == "needs_improvement" and d.get("environment_type") and d["environment_type"] not in preferred_envs]

    winning_tropes = [
        "Open Frame 0 immediately with 'In this town, ...' + tilted dutch_hook + one clear mystery rule under 5s.",
        "Keep 22-28 snappy shots averaging 2.2-3.2s per cut across a full 62-85s standalone cause-and-effect arc.",
        "Include literal 1:1 animated physical props (unplugging cords, holding chalkboards, pulling switches) matching narration lines.",
    ]
    avoid_tropes = [
        "Never include floating 3D numbers, mid-air timers, or text labels inside the 3D scene.",
        "Never write multi-part episodes ('Part 2', 'Ep #N') or inject unrelated sci-fi/sector filler.",
        "Never leave narration action nouns without matching animated 3D primitive props or flat untextured surfaces.",
    ]
    for d in diagnostics:
        for dir_item in d.get("directives", []):
            if dir_item not in avoid_tropes and len(avoid_tropes) < 8:
                avoid_tropes.append(dir_item)

    recent_premises = [e.get("premise_id") for e in history_eps[-10:] if e.get("premise_id")]

    return {
        "updated_at_ist": dt.datetime.now(IST).isoformat(),
        "total_episodes_analyzed": len(diagnostics),
        "preferred_environments": list(dict.fromkeys(preferred_envs)),
        "avoid_environments": list(dict.fromkeys(avoid_envs)),
        "recent_premises": recent_premises,
        "hook_directives": {
            "open_on_dutch_hook": True,
            "max_hook_words": 14,
            "state_rule_and_stakes_under_2s": True,
        },
        "pacing_targets": dict(DEFAULT_PACING_TARGETS),
        "visual_enforcements": dict(DEFAULT_VISUAL_RULES),
        "winning_tropes": winning_tropes,
        "avoid_tropes": avoid_tropes,
    }


def render_learned_lessons_md(rules: dict[str, Any], diagnostics: list[dict[str, Any]]) -> str:
    payload_json = json.dumps(rules, indent=2)
    lines = [
        "# LEARNED_LESSONS — Greyish-wolf (@dreamworldstales) Autonomous Feedback Memory",
        "",
        f"> Auto-updated by `episode_learner.py` at `{rules['updated_at_ist']}` | Episodes analyzed: **{len(diagnostics)}**",
        "",
        "## Top Winning Patterns",
        *[f"- {w}" for w in rules["winning_tropes"]],
        "",
        "## Mistakes & Drop-Off Causes to Eliminate",
        *[f"- {a}" for a in rules["avoid_tropes"]],
        "",
        "## Enforced Rules for Story, Blender & QA",
        f"- **Preferred Environments:** {', '.join(rules['preferred_environments'])}",
        f"- **Hook Rule:** Frame 0 `dutch_hook` with `<= {rules['hook_directives']['max_hook_words']}` spoken words stating universe rule + stakes under 2 seconds.",
        f"- **Cut Pacing:** >= `{rules['pacing_targets']['min_shots']}` shots (`<= {rules['pacing_targets']['max_sec_per_cut']}s` avg cut), `{rules['pacing_targets']['target_words_min']}–{rules['pacing_targets']['target_words_max']}` spoken words (65–85s standalone runtime).",
        f"- **Blender Visual Enforcement:** `min_motion_delta_non_freeze={rules['visual_enforcements']['min_motion_delta_non_freeze']}`, UV-locked 2D graphic face plates with glossy catchlights, sculpted directional-strand hair, strict non-overlapping spatial slots (`overlap_pairs=[]`), floor-grounded props & walled doors, dense simple-shape multi-layered PBR worlds (zero sparse voids), zero floating 3D text, unobstructed 3/4 plug-pull blocking, and Shorts safe-zone margins.",
        "",
        "## Episode Post-Mortem Log",
    ]
    for d in diagnostics:
        m = d.get("metrics") or {}
        views = m.get("view_count", "n/a")
        likes = m.get("like_count", "n/a")
        comments = m.get("comment_count", "n/a")
        ret = m.get("average_view_percentage")
        ret_str = f" | avgView%={ret}%" if ret is not None else ""
        lines.append(
            f"### Episode #{d['episode_number']}: {d.get('title')} (`{d.get('premise_id')}` / `{d.get('environment_type')}`)"
        )
        lines.append(
            f"- **Metrics:** YouTube ID `{d.get('youtube_video_id')}` | views={views}, likes={likes}, comments={comments}{ret_str} | tier=`{d.get('performance_tier')}`"
        )
        if d.get("strengths"):
            lines.append(f"- **What Worked:** {' '.join(d['strengths'])}")
        if d.get("findings"):
            lines.append(f"- **Drop-Off / Mistake Critique:** {' '.join(d['findings'])}")
        lines.append(f"- **Post-Mortem Takeaway:** {d.get('post_mortem')}")
        lines.append("")

    lines.extend([
        "<!-- LEARNED_RULES_JSON_START",
        payload_json,
        "LEARNED_RULES_JSON_END -->",
        "",
    ])
    return "\n".join(lines)


def run_learning_cycle(
    dry_run: bool = False,
    offline: bool = False,
    use_watch: bool = True,
) -> dict[str, Any]:
    history = load_history()
    episodes = history.get("episodes", [])
    gneed_rules = load_gneed_standard_summary()

    qa_report = None
    if QA_REPORT_PATH.exists():
        try:
            qa_report = json.loads(QA_REPORT_PATH.read_text(encoding="utf-8"))
        except Exception:
            qa_report = None

    video_ids = [str(e.get("youtube_video_id")) for e in episodes if e.get("youtube_video_id")]
    live_metrics, analytics_used = fetch_youtube_video_metrics(video_ids, offline=offline)

    known_views = [
        int((live_metrics.get(e.get("youtube_video_id")) or e.get("metrics") or {}).get("view_count", 0) or 0)
        for e in episodes
    ]
    avg_views = (sum(known_views) / float(len(known_views))) if known_views else 0.0

    diagnostics = []
    for ep in episodes:
        vid = ep.get("youtube_video_id")
        m = live_metrics.get(vid) if vid else None
        diag = critique_episode(ep, m, qa_report, avg_views, gneed_rules, use_watch=use_watch)
        diagnostics.append(diag)

        # Merge updated metrics & critique back into history record
        if m:
            ep["metrics"] = m
        ep["performance_tier"] = diag["performance_tier"]
        ep["qa_warnings"] = diag["qa_warnings"]
        ep["post_mortem"] = diag["post_mortem"]

    rules = build_learned_rules(diagnostics, episodes)
    md_text = render_learned_lessons_md(rules, diagnostics)

    if not dry_run:
        EPISODES_DIR.mkdir(parents=True, exist_ok=True)
        # Preserve any concurrent slot_events updates before writing atomically
        latest = load_history()
        if isinstance(latest.get("slot_events"), list):
            history["slot_events"] = latest["slot_events"]
        tmp_hist = HISTORY_PATH.with_suffix(f".tmp.{os.getpid()}")
        tmp_hist.write_text(json.dumps(history, indent=2), encoding="utf-8")
        tmp_hist.replace(HISTORY_PATH)
        LESSONS_PATH.write_text(md_text, encoding="utf-8")
        print(
            f"[episode_learner] Updated {LESSONS_PATH.name} & {HISTORY_PATH.name} "
            f"({len(diagnostics)} episodes, data_api_hits={len(live_metrics)}, analytics_api={analytics_used})"
        )
    else:
        print(
            f"[episode_learner] DRY RUN OK ({len(diagnostics)} episodes analyzed, "
            f"data_api_hits={len(live_metrics)}, analytics_api={analytics_used}; no files written)"
        )
    return {"rules": rules, "diagnostics": diagnostics, "analytics_used": analytics_used}


def main():
    parser = argparse.ArgumentParser(description="Greyish-wolf Autonomous Performance & Visual Learner")
    parser.add_argument("--dry-run", action="store_true", help="Analyze metrics & QA without modifying disk files")
    parser.add_argument("--offline", action="store_true", help="Skip live YouTube API queries (local history/QA only)")
    parser.add_argument("--no-watch", action="store_true", help="Skip Watch local frame extraction pass")
    args = parser.parse_args()
    run_learning_cycle(dry_run=args.dry_run, offline=args.offline, use_watch=not args.no_watch)


if __name__ == "__main__":
    main()
