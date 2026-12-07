"""Frame-by-frame Watch + Webapp-Testing visual QA & Shorts Safe-Zone checker (9:16 1080x1920)."""

from __future__ import annotations

import argparse
import html
import json
import subprocess
import sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageStat

BASE_DIR = Path(__file__).resolve().parent
WORK_DIR = BASE_DIR / "work"


def extract_frames_from_video(video_path: Path, timeline: dict, out_dir: Path, ffmpeg_bin: str) -> list[tuple[str, Path]]:
    out_dir.mkdir(parents=True, exist_ok=True)
    items = []
    for sh in timeline["shots"]:
        sid = sh["id"]
        mid_t = 0.5 * (float(sh["shot_start"]) + float(sh["shot_end"]))
        out_jpg = out_dir / f"qa_shot_{sid}.jpg"
        subprocess.run(
            [ffmpeg_bin, "-y", "-ss", f"{mid_t:.3f}", "-i", str(video_path), "-frames:v", "1", "-update", "1", str(out_jpg)],
            check=True,
            capture_output=True,
        )
        items.append((sid, out_jpg))
    return items


def collect_frames_from_cache(timeline: dict, frames_dir: Path) -> list[tuple[str, Path]]:
    items = []
    for sh in timeline["shots"]:
        sid = sh["id"]
        f_mid = (int(sh["frame_start"]) + int(sh["frame_end"])) // 2
        cand = frames_dir / f"frame_{f_mid:04d}.jpg"
        if cand.exists():
            items.append((sid, cand))
    return items


def check_frame_integrity(img_path: Path) -> list[str]:
    issues = []
    with Image.open(img_path) as im:
        w, h = im.size
        if (w, h) != (1080, 1920):
            issues.append(f"wrong_resolution:{w}x{h}")
        mean_luma = sum(ImageStat.Stat(im.convert("L")).mean)
        if mean_luma < 12.0:
            issues.append(f"too_dark_luma:{mean_luma:.1f}")
    return issues


def build_contact_sheet_and_html(items: list[tuple[str, Path]], timeline: dict, qa_dir: Path) -> tuple[Path, Path]:
    qa_dir.mkdir(parents=True, exist_ok=True)
    shots_by_id = {s["id"]: s for s in timeline["shots"]}

    # 5-column vertical contact sheet with Shorts safe-zone box drawn on each frame
    cols = 5
    tw, th = 270, 480
    rows = max(1, (len(items) + cols - 1) // cols)
    sheet = Image.new("RGB", (cols * tw, rows * th), (18, 20, 26))

    cards_html = []
    report = []
    for idx, (sid, img_p) in enumerate(items):
        sh = shots_by_id.get(sid, {})
        issues = check_frame_integrity(img_p)
        report.append({"shot": sid, "file": img_p.name, "issues": issues})

        with Image.open(img_p) as raw:
            thumb = raw.convert("RGB").resize((tw, th), Image.Resampling.LANCZOS)
        d = ImageDraw.Draw(thumb)
        # Overlay Shorts safe-zone rectangle (scaled 0.25x of 1080x1920)
        # Safe box: left=75, top=190, right=885, bottom=1460
        d.rectangle([int(75 * 0.25), int(190 * 0.25), int(885 * 0.25), int(1460 * 0.25)], outline=(0, 240, 140), width=2)
        d.text((8, 8), f"Shot {sid} ({sh.get('set','')})", fill=(255, 255, 255))

        r, c = divmod(idx, cols)
        sheet.paste(thumb, (c * tw, r * th))

        rel_src = img_p.resolve().as_uri()
        badge_cls = "ok" if not issues else "warn"
        cards_html.append(
            f"<div class='card {badge_cls}'>"
            f"<div class='stage'><img src='{rel_src}' alt='Shot {sid}'/>"
            f"<div class='safe'></div><div class='rail'>LIKE/CMT</div><div class='btm'>TITLE/HANDLE</div></div>"
            f"<div class='meta'><b>Shot {sid}</b> · {html.escape(str(sh.get('set','')))} · {html.escape(str(sh.get('cam','')))}<br/>"
            f"<small>{html.escape(str(sh.get('gw_action','')))} | {html.escape(str(sh.get('gw_expr','')))}</small></div>"
            f"</div>"
        )

    sheet_path = qa_dir / "qa_contact_sheet.jpg"
    sheet.save(sheet_path, quality=92)

    html_doc = f"""<!doctype html>
<html><head><meta charset="utf-8"><title>Greyish-wolf Shorts 9:16 Safe-Zone QA</title>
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
<h2>Greyish-wolf 9:16 Shorts Safe-Zone QA ({len(items)} shots)</h2>
<div class="grid">{''.join(cards_html)}</div>
</body></html>"""
    html_path = qa_dir / "qa_review.html"
    html_path.write_text(html_doc, encoding="utf-8")
    (qa_dir / "qa_report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(f"Saved QA contact sheet -> {sheet_path}")
    print(f"Saved QA HTML board    -> {html_path}")
    return sheet_path, html_path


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
    parser = argparse.ArgumentParser(description="Greyish-wolf Watch + Webapp-Testing QA Inspector")
    parser.add_argument("--video", type=Path, default=None, help="Optional rendered .mp4 to inspect")
    parser.add_argument("--timeline", type=Path, default=WORK_DIR / "timeline.json")
    parser.add_argument("--frames-dir", type=Path, default=WORK_DIR / "tmp_frames")
    parser.add_argument("--qa-dir", type=Path, default=WORK_DIR / "qa")
    parser.add_argument("--playwright", action="store_true", help="Capture Playwright visual inspection screenshot")
    args = parser.parse_args()

    if not args.timeline.exists():
        raise FileNotFoundError(f"Timeline missing: {args.timeline}")
    timeline = json.loads(args.timeline.read_text(encoding="utf-8"))

    if args.video:
        from audio_and_captions import find_ffmpeg

        items = extract_frames_from_video(args.video, timeline, args.qa_dir / "shots", find_ffmpeg())
    else:
        items = collect_frames_from_cache(timeline, args.frames_dir)

    if not items:
        raise RuntimeError("No frames found to inspect (pass --video or ensure work/tmp_frames exists).")

    _, html_path = build_contact_sheet_and_html(items, timeline, args.qa_dir)
    if args.playwright:
        capture_playwright_qa(html_path, args.qa_dir / "qa_safezone_check.png")


if __name__ == "__main__":
    main()
