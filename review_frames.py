"""Watch + Webapp-Testing Visual QA, Shorts Safe-Zone & Script-to-Visual Alignment Checker (1080x1920)."""

from __future__ import annotations

import win_silent  # noqa: E402,F401

import argparse
import html
import json
import os
import re
import subprocess
import sys
from pathlib import Path
from PIL import Image, ImageChops, ImageDraw, ImageStat

BASE_DIR = Path(__file__).resolve().parent
WORK_DIR = BASE_DIR / "work"
WATCH_SCRIPTS_DIR = BASE_DIR / ".agents" / "skills" / "watch" / "scripts"
LESSONS_PATH = BASE_DIR / "LEARNED_LESSONS.md"
DEFAULT_RENDER_WIDTH = int(os.environ.get("RENDER_WIDTH", "1080") or 1080)
DEFAULT_RENDER_HEIGHT = int(os.environ.get("RENDER_HEIGHT", "1920") or 1920)
DEFAULT_RENDER_FPS = float(os.environ.get("RENDER_FPS", "60") or 60.0)

# Narrative keyword -> required procedural prop(s) & active movement expectation
ALIGNMENT_RULES: list[tuple[str, tuple[str, ...]]] = [
    (r"\b(?:unplug|unplugged|plug|cord|socket|outlet|cable)\b", ("wall_socket_cord",)),
    (r"\b(?:suitcase|suitcases|luggage)\b", ("suitcase",)),
    (r"\b(?:ladder|ladders)\b", ("ladder",)),
    (r"\b(?:book|books|ledger|rulebook|diary|journal)\b", ("book",)),
    (r"\b(?:counter|scoreboard|number\s+board|headcount|countdown)\b", ("counter_display",)),
    (r"\b(?:plaque|house number|house numbers|porch sign)\b", ("house_plaque",)),
    (r"\b(?:cat|cats|tabby|lust|ginger)\b", ("cat_pet", "ginger_cat")),
    (r"\b(?:gift|gifts|present|presents)\b", ("gift_box",)),
    (r"\b(?:laptop|computer|monitor)\b", ("laptop",)),
    (r"\b(?:folder|folders|document|documents|evidence|blueprint|blueprints|files)\b", ("folder",)),
    (r"\b(?:coffee|cup|cups|mug|cocoa)\b", ("coffee_cup",)),
    (r"\b(?:bell|bells)\b", ("bell",)),
    (r"\b(?:chalkboard|eat your toast|pop quiz)\b", ("chalkboard_toast", "chalkboard_quiz")),
    (r"\b(?:button|switch)\b", ("red_button", "spaceship_console")),
    (r"\b(?:lever|dial)\b", ("lever",)),
    (r"\b(?:door|doors|airlock|mirror)\b", ("door", "iron_gate")),
    (r"\b(?:hatch|trapdoor|basement hatch|floor hatch)\b", ("floor_hatch", "door")),
    (r"\b(?:smoke|fumes)\b", ("smoke_plume",)),
    (r"\b(?:iron gate|iron gates|iron doors|gates slammed|gate slammed)\b", ("iron_gate", "door")),
    (r"\b(?:dog|puppy)\b", ("dog_pet",)),
    (r"\b(?:mic|microphone|beam|beams)\b", ("golden_mic", "beam_stream")),
    (r"\b(?:toast|plate|pie|pizza|breakfast|supper)\b", ("food_plate",)),
    (r"\b(?:phone|trivia|riddles)\b", ("phone",)),
    (r"\b(?:alarm clock|(?<!o')clock|clocks)\b", ("alarm_clock",)),
    (r"\b(?:laser|blaster)\b", ("laser_blaster",)),
    (r"\b(?:ruler|shrink|inch)\b", ("giant_ruler",)),
]


def _extract_frame(ffmpeg_bin: str, video_path: Path, sec: float, out_jpg: Path):
    subprocess.run(
        [ffmpeg_bin, "-y", "-ss", f"{max(0.0, sec):.3f}", "-i", str(video_path), "-frames:v", "1", "-update", "1", str(out_jpg)],
        check=True,
        capture_output=True,
        creationflags=(subprocess.CREATE_NO_WINDOW if sys.platform == "win32" else 0),
    )


def extract_frames_from_video(video_path: Path, timeline: dict, out_dir: Path, ffmpeg_bin: str) -> list[dict]:
    """Extract Start, Mid, and End keyframes per shot for Watch + alignment inspection."""
    out_dir.mkdir(parents=True, exist_ok=True)
    items = []
    for sh in timeline["shots"]:
        sid = sh["id"]
        t0 = float(sh["shot_start"])
        t1 = float(sh["shot_end"])
        dur = max(0.25, t1 - t0)
        start_p = out_dir / f"qa_shot_{sid}_start.jpg"
        mid_p = out_dir / f"qa_shot_{sid}.jpg"
        end_p = out_dir / f"qa_shot_{sid}_end.jpg"
        _extract_frame(ffmpeg_bin, video_path, t0 + min(0.15, dur * 0.15), start_p)
        _extract_frame(ffmpeg_bin, video_path, 0.5 * (t0 + t1), mid_p)
        _extract_frame(ffmpeg_bin, video_path, max(t0 + 0.05, t1 - min(0.15, dur * 0.15)), end_p)
        items.append({"shot": sh, "start": start_p, "mid": mid_p, "end": end_p})
    return items


def collect_frames_from_cache(timeline: dict, frames_dir: Path) -> list[dict]:
    items = []
    for sh in timeline["shots"]:
        f0 = int(sh["frame_start"])
        f1 = max(f0 + 1, int(sh["frame_end"]))
        fm = (f0 + f1) // 2
        mid_p = frames_dir / f"frame_{fm:04d}.jpg"
        start_p = frames_dir / f"frame_{min(f1 - 1, f0 + 4):04d}.jpg"
        end_p = frames_dir / f"frame_{max(f0, f1 - 4):04d}.jpg"
        if mid_p.exists():
            items.append({
                "shot": sh,
                "start": start_p if start_p.exists() else mid_p,
                "mid": mid_p,
                "end": end_p if end_p.exists() else mid_p,
            })
    return items


def compute_motion_delta(start_path: Path, end_path: Path) -> float:
    """Measure RMS pixel delta between shot start and end keyframes (flags accidental static shots)."""
    with Image.open(start_path) as a_raw, Image.open(end_path) as b_raw:
        a = a_raw.convert("RGB").resize((270, 480))
        b = b_raw.convert("RGB").resize((270, 480))
        diff = ImageChops.difference(a, b)
        stat = ImageStat.Stat(diff)
        return round(sum(stat.mean) / 3.0, 2)


def check_frame_integrity(
    img_path: Path,
    expected_w: int = DEFAULT_RENDER_WIDTH,
    expected_h: int = DEFAULT_RENDER_HEIGHT,
) -> tuple[list[str], float, float]:
    issues = []
    with Image.open(img_path) as im:
        w, h = im.size
        if (w, h) != (int(expected_w), int(expected_h)):
            issues.append(f"wrong_resolution:{w}x{h}")
        if h <= 0 or abs((w / float(h)) - (9.0 / 16.0)) > 0.02:
            issues.append(f"wrong_aspect_ratio:{w}x{h}")
        gray = im.convert("L")
        stat = ImageStat.Stat(gray)
        mean_luma = round(float(stat.mean[0]), 1)
        std_luma = round(float(stat.stddev[0]), 1)
        if mean_luma < 14.0:
            issues.append(f"too_dark_luma:{mean_luma:.1f}")
        if std_luma < 12.0:
            issues.append(f"flat_blank_frame:{std_luma:.1f}")
        # Regional 3x3 anti-void monotony check (flags bare solid/purple void backgrounds)
        small = gray.resize((180, 320))
        flat_tiles = 0
        for ry in range(3):
            for rx in range(3):
                crop = small.crop((rx * 60, ry * 106, (rx + 1) * 60, (ry + 1) * 106))
                if float(ImageStat.Stat(crop).stddev[0]) < 5.5:
                    flat_tiles += 1
        if flat_tiles >= 7 and std_luma < 26.0:
            issues.append(f"sparse_monotone_void:tiles={flat_tiles}:std={std_luma:.1f}")
        if mean_luma > 235.0 and std_luma < 22.0:
            issues.append(f"washed_out_overexposed_frame:luma={mean_luma:.1f}:std={std_luma:.1f}")
    return issues, mean_luma, std_luma


def load_learned_visual_rules() -> dict:
    if not LESSONS_PATH.exists():
        return {}
    try:
        raw = LESSONS_PATH.read_text(encoding="utf-8")
        m = re.search(r"<!--\s*LEARNED_RULES_JSON_START\s*(.*?)\s*LEARNED_RULES_JSON_END\s*-->", raw, re.DOTALL)
        if m:
            data = json.loads(m.group(1))
            vis = data.get("visual_enforcements")
            if isinstance(vis, dict):
                return vis
    except Exception:
        pass
    return {}


def check_script_visual_alignment(
    sh: dict,
    motion_delta: float,
    props_manifest: dict,
    visual_rules: dict | None = None,
) -> list[str]:
    """Verify every narration object/action appears visibly and moves cleanly in the rendered shot."""
    gaps: list[str] = []
    vr = visual_rules or {}
    sid = sh["id"]
    text_low = (sh.get("text") or "").lower()
    m_entry = props_manifest.get(sid, {})
    vis_props = set(m_entry.get("visible_props") or sh.get("custom_props") or [])
    hidden_actors = set(m_entry.get("hidden_actors") or [])
    focus = sh.get("focus", "gw")
    exact_act = sh.get("exact_character_action") or {}
    is_freeze = bool(exact_act.get("freeze") or sh.get("camera_move") == "freeze_frame" or sh.get("gw_action") == "freeze_pose")

    # 1. Check required 1:1 physical prop visibility for concrete nouns/verbs
    for pat, req_any in ALIGNMENT_RULES:
        if re.search(pat, text_low):
            if not any(p in vis_props for p in req_any):
                gaps.append(f"missing_prop:{'/'.join(req_any)}")

    # 2. Check main focused speaker & active rig evaluation (hide_viewport = False)
    if props_manifest and focus in hidden_actors:
        gaps.append(f"focus_actor_hidden:{focus}")
    if "rig_evaluated" in m_entry and not m_entry["rig_evaluated"]:
        gaps.append("rig_hidden_in_viewport")
    if not is_freeze and m_entry.get("rig_pose_moving") is False:
        gaps.append("static_frozen_rig")
    if m_entry.get("camera_blockers"):
        gaps.append(f"camera_blocking_geometry:{','.join(m_entry['camera_blockers'])}")
    if m_entry.get("overlap_pairs"):
        gaps.append(f"prop_or_actor_overlap:{','.join(m_entry['overlap_pairs'][:3])}")
    if m_entry.get("floating_doors"):
        gaps.append(f"floating_unwalled_door:{','.join(m_entry['floating_doors'][:3])}")
    if m_entry.get("duplicate_colliding_door"):
        gaps.append("duplicate_colliding_door")
    if re.search(r"\b(?:toast|breakfast|plate|supper)\b", text_low) and m_entry.get("dining_table_valid") is False:
        gaps.append("undersized_or_chairless_dining_table")
    if m_entry.get("grounding_errors"):
        gaps.append(f"ungrounded_floating_prop:{','.join(m_entry['grounding_errors'][:3])}")
    if m_entry and not m_entry.get("hair_textured", True):
        gaps.append("plain_untextured_hair")

    # 2b. Zero floating 3D text, require UV-locked 2D graphic face plates (no protruding 3D eyeballs), enforce dense worlds & PBR textures
    float_objs = list(m_entry.get("floating_text_objects") or [])
    if float_objs or sh.get("num_gw") or sh.get("num_other") or any(str(p).startswith("signboard_") for p in (sh.get("custom_props") or [])):
        gaps.append(f"floating_3d_text:{','.join(float_objs) if float_objs else 'badge_or_signboard'}")
    bad_eyeballs = list(m_entry.get("legacy_3d_eyeballs") or [])
    if bad_eyeballs:
        gaps.append(f"legacy_protruding_3d_eyeballs:{','.join(bad_eyeballs[:3])}")
    if m_entry and not m_entry.get("face_plate_2d", True):
        gaps.append("missing_2d_graphic_face_plate")
    env_cnt = m_entry.get("env_mesh_count")
    if env_cnt is not None:
        sname = str(m_entry.get("set") or sh.get("set") or "")
        min_meshes = 30 if sname in ("town_square", "haunted_park", "gravity_city", "house_exterior") else 18
        if int(env_cnt) < min_meshes:
            gaps.append(f"sparse_void_environment:{sname}:{env_cnt}<{min_meshes}")
    untextured = list(m_entry.get("untextured_flat_materials") or [])
    if untextured:
        gaps.append(f"flat_untextured_materials:{','.join(untextured[:4])}")

    # 3. Check Frame 0 hook rule from LEARNED_LESSONS.md
    if vr.get("always_dutch_hook_frame0") and sid == "01":
        if (sh.get("camera_move") or sh.get("cam")) != "dutch_hook":
            gaps.append("missing_frame0_dutch_hook")

    # 4. Check unplug beat explicitly uses pull_plug/grab_plug/yank and shows visible motion
    min_unplug = float(vr.get("min_unplug_motion_delta", 1.2))
    if re.search(r"\bunplug(?:ged)?\b", text_low):
        act = sh.get("gw_action", "")
        if act not in ("pull_plug", "yank", "grab_plug"):
            gaps.append(f"unplug_missing_action:{act}")
        if motion_delta < min_unplug:
            gaps.append(f"unplug_low_motion:{motion_delta}")

    # 5. Non-freeze beats should show measurable animation/camera movement
    min_motion = float(vr.get("min_motion_delta_non_freeze", 0.7))
    if not is_freeze and motion_delta < min_motion:
        gaps.append(f"static_no_motion:{motion_delta}")

    return gaps


def run_watch_frame_verify(video_path: Path, qa_dir: Path) -> str | None:
    """Optionally invoke watch skill local extractor to produce timestamped watch frames report."""
    watch_py = WATCH_SCRIPTS_DIR / "watch.py"
    if not watch_py.exists() or not video_path.exists():
        return None
    watch_out = qa_dir / "watch_run"
    watch_out.mkdir(parents=True, exist_ok=True)
    proc = subprocess.run(
        [
            sys.executable,
            "-c",
            "import sys, runpy; import win_silent; p = sys.argv[1]; sys.argv = sys.argv[1:]; runpy.run_path(p, run_name='__main__')",
            str(watch_py),
            str(video_path),
            "--engine",
            "local",
            "--detail",
            "efficient",
            "--max-frames",
            "24",
            "--out-dir",
            str(watch_out),
            "--question",
            "Verify script-to-visual action alignment, Shorts safe zone, and prop visibility",
        ],
        cwd=str(BASE_DIR),
        capture_output=True,
        text=True,
        creationflags=(subprocess.CREATE_NO_WINDOW if sys.platform == "win32" else 0),
    )
    rep = qa_dir / "watch_report.md"
    rep.write_text(proc.stdout or proc.stderr, encoding="utf-8")
    return str(rep)


def verify_video_and_timeline_sync(
    timeline: dict,
    video_path: Path | None,
    expected_fps: float | None,
    ffmpeg_bin: str | None = None,
    expected_w: int = DEFAULT_RENDER_WIDTH,
    expected_h: int = DEFAULT_RENDER_HEIGHT,
) -> list[str]:
    """Verify timeline FPS, rendered video stream FPS, 9:16 resolution, duration sync, and audio presence."""
    errors: list[str] = []
    tl_fps = float(timeline.get("fps") or 0.0)
    target_fps = float(expected_fps if expected_fps is not None else tl_fps or DEFAULT_RENDER_FPS)
    if abs(tl_fps - target_fps) > 0.05:
        errors.append(f"timeline_fps_mismatch:{tl_fps}!=expected:{target_fps}")
    if len(timeline.get("shots") or []) == 0:
        errors.append("missing_timeline_shots")
    else:
        from story_generator import validate_story_coherence

        coherence_src = dict(timeline)
        ep_p = WORK_DIR / "episode_script.json"
        if not coherence_src.get("title") and ep_p.exists():
            try:
                ep_j = json.loads(ep_p.read_text(encoding="utf-8"))
                if ep_j.get("episode_number") == timeline.get("episode_number"):
                    coherence_src["title"] = ep_j.get("title", "")
            except Exception:
                pass
        for iss in validate_story_coherence(coherence_src):
            errors.append(f"story_incoherent:{iss}")

    gag_cfg_tl = timeline.get("end_gag") or {}
    total_expected_tl = float(timeline.get("total_duration") or 0.0) + (
        float(gag_cfg_tl.get("duration_sec") or 0.0) if gag_cfg_tl.get("enabled") else 0.0
    )
    if len(timeline.get("shots") or []) >= 12 and total_expected_tl > 0.0:
        if total_expected_tl < 62.0 or total_expected_tl > 90.0:
            errors.append(f"duration_out_of_65_85s_target:{total_expected_tl:.2f}s")

    if video_path and video_path.exists() and ffmpeg_bin:
        probe = subprocess.run(
            [ffmpeg_bin, "-i", str(video_path)],
            capture_output=True,
            text=True,
            creationflags=(subprocess.CREATE_NO_WINDOW if sys.platform == "win32" else 0),
        )
        err_txt = probe.stderr or ""
        if "Audio:" not in err_txt:
            errors.append("missing_audio_stream")
        vid_line = next((line for line in err_txt.splitlines() if "Video:" in line), "")
        m_res = re.search(r",\s*(\d{3,4})x(\d{3,4})\b", vid_line)
        m_fps = re.search(r",\s*(\d+(?:\.\d+)?)\s+fps\b", vid_line)
        if not vid_line or not m_res or not m_fps:
            errors.append("unreadable_video_stream")
        else:
            w, h, vfps = int(m_res.group(1)), int(m_res.group(2)), float(m_fps.group(1))
            if (w, h) != (int(expected_w), int(expected_h)):
                errors.append(f"wrong_video_resolution:{w}x{h}!=expected:{expected_w}x{expected_h}")
            if abs(vfps - target_fps) > 0.5:
                errors.append(f"video_fps_mismatch:{vfps}!=expected:{target_fps}")
        m_dur = re.search(r"Duration:\s*(\d+):(\d+):(\d+(?:\.\d+)?)", err_txt)
        if m_dur:
            vid_sec = int(m_dur.group(1)) * 3600 + int(m_dur.group(2)) * 60 + float(m_dur.group(3))
            tl_sec = float(timeline.get("total_duration") or 0.0)
            gag_cfg = timeline.get("end_gag") or {}
            if gag_cfg.get("enabled"):
                tl_sec += float(gag_cfg.get("duration_sec") or 0.0)
            if tl_sec > 0 and abs(vid_sec - tl_sec) > 1.5:
                errors.append(f"audio_video_duration_desync:{vid_sec:.2f}s!={tl_sec:.2f}s")
    return errors


def build_contact_sheet_and_html(
    items: list[dict],
    timeline: dict,
    qa_dir: Path,
    props_manifest: dict,
    visual_rules: dict | None = None,
    sync_errors: list[str] | None = None,
    missing_checks: list[str] | None = None,
    expected_w: int = DEFAULT_RENDER_WIDTH,
    expected_h: int = DEFAULT_RENDER_HEIGHT,
) -> tuple[Path, Path, dict]:
    qa_dir.mkdir(parents=True, exist_ok=True)
    visual_rules = visual_rules if visual_rules is not None else load_learned_visual_rules()

    cols = 5
    tw, th = 270, 480
    rows = max(1, (len(items) + cols - 1) // cols)
    sheet = Image.new("RGB", (cols * tw, rows * th), (18, 20, 26))

    cards_html = []
    report = []
    flagged_ids = []

    for idx, entry in enumerate(items):
        sh = entry["shot"]
        sid = sh["id"]
        mid_p = entry["mid"]
        issues, mean_luma, std_luma = check_frame_integrity(mid_p, expected_w=expected_w, expected_h=expected_h)
        motion_delta = compute_motion_delta(entry["start"], entry["end"])
        align_gaps = check_script_visual_alignment(sh, motion_delta, props_manifest, visual_rules=visual_rules)
        all_flags = issues + align_gaps
        if all_flags:
            flagged_ids.append(sid)

        report.append({
            "shot": sid,
            "file": mid_p.name,
            "set": sh.get("set"),
            "cam": sh.get("camera_move") or sh.get("cam"),
            "gw_action": sh.get("gw_action"),
            "props": sh.get("custom_props", []),
            "mean_luma": mean_luma,
            "std_luma": std_luma,
            "motion_delta": motion_delta,
            "issues": all_flags,
        })

        with Image.open(mid_p) as raw:
            thumb = raw.convert("RGB").resize((tw, th), Image.Resampling.LANCZOS)
        d = ImageDraw.Draw(thumb)
        box_col = (0, 240, 140) if not all_flags else (255, 70, 80)
        d.rectangle([int(75 * 0.25), int(190 * 0.25), int(885 * 0.25), int(1460 * 0.25)], outline=box_col, width=2)
        d.text((8, 8), f"#{sid} {sh.get('set','')} ({motion_delta:.1f})", fill=(255, 255, 255))

        r, c = divmod(idx, cols)
        sheet.paste(thumb, (c * tw, r * th))

        rel_src = mid_p.resolve().as_uri()
        badge_cls = "ok" if not all_flags else "warn"
        flag_line = f"<div style='color:#ff7b86;font-size:11px'>FLAGS: {html.escape(', '.join(all_flags))}</div>" if all_flags else ""
        props_str = ", ".join(sh.get("custom_props") or []) or "-"
        cards_html.append(
            f"<div class='card {badge_cls}'>"
            f"<div class='stage'><img src='{rel_src}' alt='Shot {sid}'/>"
            f"<div class='safe'></div><div class='rail'>LIKE/CMT</div><div class='btm'>TITLE/HANDLE</div></div>"
            f"<div class='meta'><b>Shot {sid}</b> · {html.escape(str(sh.get('set','')))} · {html.escape(str(sh.get('camera_move') or sh.get('cam','')))}<br/>"
            f"<small>{html.escape(str(sh.get('gw_action','')))} | props: {html.escape(props_str)} | d={motion_delta}</small>"
            f"{flag_line}</div>"
            f"</div>"
        )

    sheet_path = qa_dir / "qa_contact_sheet.jpg"
    sheet.save(sheet_path, quality=92)

    html_doc = f"""<!doctype html>
<html><head><meta charset="utf-8"><title>Greyish-wolf Shorts 9:16 Safe-Zone & Alignment QA</title>
<style>
body {{ font-family: system-ui, sans-serif; background:#11141b; color:#eef2f8; margin:20px; }}
.grid {{ display:grid; grid-template-columns:repeat(auto-fill, minmax(220px, 1fr)); gap:14px; }}
.card {{ background:#1b202b; border-radius:10px; padding:8px; border:2px solid #2b3344; }}
.card.warn {{ border-color:#ff4d5a; }}
.stage {{ position:relative; width:216px; height:384px; overflow:hidden; border-radius:6px; margin:auto; }}
.stage img {{ width:100%; height:100%; object-fit:cover; display:block; }}
.safe {{ position:absolute; left:15px; top:38px; width:162px; height:254px; border:2px dashed #22e58a; pointer-events:none; }}
.rail {{ position:absolute; right:0; top:160px; width:39px; height:140px; background:rgba(255,60,80,0.28); font-size:9px; color:#fff; display:flex; align-items:center; justify-content:center; writing-mode:vertical-rl; }}
.btm {{ position:absolute; left:0; right:0; bottom:0; height:92px; background:rgba(255,60,80,0.28); font-size:10px; color:#fff; display:flex; align-items:center; justify-content:center; }}
.meta {{ font-size:12px; margin-top:8px; line-height:1.35; }}
</style></head>
<body>
<h2>Greyish-wolf Gneef-Grade 9:16 Safe-Zone &amp; Alignment QA ({len(items)} shots, {len(flagged_ids)} flagged)</h2>
<div class="grid">{''.join(cards_html)}</div>
</body></html>"""
    html_path = qa_dir / "qa_review.html"
    html_path.write_text(html_doc, encoding="utf-8")

    sync_errs = list(sync_errors or [])
    miss_errs = list(missing_checks or [])
    summary = {
        "total_shots": len(items),
        "flagged_count": len(flagged_ids),
        "auto_revise_shots": flagged_ids,
        "sync_errors": sync_errs,
        "missing_visual_checks": miss_errs,
        "all_ok": (len(flagged_ids) == 0 and not sync_errs and not miss_errs),
        "learned_rules_checked": sorted(visual_rules.keys()),
        "shots": report,
    }
    (qa_dir / "qa_report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    (qa_dir / "qa_alignment_report.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(f"Saved QA contact sheet  -> {sheet_path}")
    print(f"Saved QA HTML board     -> {html_path}")
    print(
        f"Script-to-Visual QA     -> {len(items) - len(flagged_ids)}/{len(items)} clean, "
        f"flagged={flagged_ids}, sync_errors={sync_errs}, missing_checks={miss_errs}"
    )
    return sheet_path, html_path, summary


def capture_playwright_qa(html_path: Path, out_png: Path):
    """Webapp-Testing pattern: render qa_review.html in headless Chromium and verify DOM/screenshot."""
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        print("[review_frames] Playwright not installed; skipping HTML screenshot check.")
        return

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page(viewport={"width": 1440, "height": 900})
        page.goto(html_path.resolve().as_uri())
        page.wait_for_load_state("networkidle")
        page.screenshot(path=str(out_png), full_page=True)
        cards = page.locator(".card").count()
        warns = page.locator(".card.warn").count()
        browser.close()
        print(f"Playwright QA verified {cards} shot cards ({warns} warnings) -> {out_png}")


def main():
    parser = argparse.ArgumentParser(description="Greyish-wolf Watch + Webapp-Testing Alignment QA Inspector")
    parser.add_argument("--video", type=Path, default=None, help="Optional rendered .mp4 to inspect")
    parser.add_argument("--timeline", type=Path, default=WORK_DIR / "timeline.json")
    parser.add_argument("--frames-dir", type=Path, default=WORK_DIR / "tmp_frames")
    parser.add_argument("--qa-dir", type=Path, default=WORK_DIR / "qa")
    parser.add_argument("--playwright", action="store_true", help="Capture Playwright visual inspection screenshot")
    parser.add_argument("--watch-verify", action="store_true", help="Also run watch local frame report")
    parser.add_argument("--auto-revise", action="store_true", help="Automatically re-render and re-mux flagged shots")
    parser.add_argument("--width", type=int, default=DEFAULT_RENDER_WIDTH, help="Expected 9:16 width")
    parser.add_argument("--height", type=int, default=DEFAULT_RENDER_HEIGHT, help="Expected 9:16 height")
    parser.add_argument("--fps", type=float, default=None, help="Expected FPS (defaults to RENDER_FPS env or timeline fps)")
    parser.add_argument("--strict", action="store_true", help="Exit non-zero if any visual, rig, blocker, sync, or manifest check fails")
    args = parser.parse_args()

    if not args.timeline.exists():
        raise FileNotFoundError(f"Timeline missing: {args.timeline}")
    timeline = json.loads(args.timeline.read_text(encoding="utf-8"))
    props_manifest_p = WORK_DIR / "props_manifest.json"
    missing_checks: list[str] = []
    if props_manifest_p.exists():
        props_manifest = json.loads(props_manifest_p.read_text(encoding="utf-8"))
    else:
        props_manifest = {}
        missing_checks.append("missing_props_manifest")

    ffmpeg_bin = None
    if args.video:
        from audio_and_captions import find_ffmpeg

        ffmpeg_bin = find_ffmpeg()
        items = extract_frames_from_video(args.video, timeline, args.qa_dir / "shots", ffmpeg_bin)
        if args.watch_verify:
            w_rep = run_watch_frame_verify(args.video, args.qa_dir)
            if w_rep:
                print(f"Watch local report -> {w_rep}")
    else:
        items = collect_frames_from_cache(timeline, args.frames_dir)

    if not items:
        raise RuntimeError("No frames found to inspect (pass --video or ensure work/tmp_frames exists).")

    expected_fps = args.fps if args.fps is not None else float(timeline.get("fps") or DEFAULT_RENDER_FPS)
    sync_errors = verify_video_and_timeline_sync(
        timeline, args.video, expected_fps, ffmpeg_bin, expected_w=args.width, expected_h=args.height
    )

    _, html_path, summary = build_contact_sheet_and_html(
        items,
        timeline,
        args.qa_dir,
        props_manifest,
        sync_errors=sync_errors,
        missing_checks=missing_checks,
        expected_w=args.width,
        expected_h=args.height,
    )

    if args.auto_revise and summary["auto_revise_shots"] and args.video:
        rev_ids = ",".join(summary["auto_revise_shots"])
        print(f"AUTO-REVISE triggered for shots: {rev_ids}")
        subprocess.run(
            [
                sys.executable,
                str(BASE_DIR / "run_pipeline.py"),
                "--revise-shots",
                rev_ids,
                "--width",
                str(args.width),
                "--height",
                str(args.height),
                "--fps",
                str(int(round(expected_fps))),
                "--out-name",
                args.video.name,
                "--skip-upload",
                "--keep-temp",
            ],
            check=True,
            creationflags=(subprocess.CREATE_NO_WINDOW if sys.platform == "win32" else 0),
        )
        items = extract_frames_from_video(args.video, timeline, args.qa_dir / "shots", ffmpeg_bin)
        sync_errors = verify_video_and_timeline_sync(
            timeline, args.video, expected_fps, ffmpeg_bin, expected_w=args.width, expected_h=args.height
        )
        _, html_path, summary = build_contact_sheet_and_html(
            items,
            timeline,
            args.qa_dir,
            props_manifest,
            sync_errors=sync_errors,
            missing_checks=missing_checks,
            expected_w=args.width,
            expected_h=args.height,
        )

    if args.playwright:
        capture_playwright_qa(html_path, args.qa_dir / "qa_safezone_check.png")

    if args.strict and not summary["all_ok"]:
        print(
            f"[review_frames] STRICT QA FAILED: flagged={summary['auto_revise_shots']} "
            f"sync_errors={summary['sync_errors']} missing_checks={summary['missing_visual_checks']}",
            file=sys.stderr,
        )
        sys.exit(2)


if __name__ == "__main__":
    main()
