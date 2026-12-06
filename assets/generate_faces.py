"""Generate crisp 512x512 Roblox-style 2D transparent PNG face decals and atlas."""

from __future__ import annotations

import json
import math
from pathlib import Path
from PIL import Image, ImageDraw

BASE_DIR = Path(__file__).resolve().parent
FACES_DIR = BASE_DIR / "faces"

HI = 2048  # 4x supersampling -> crisp 512x512 output
OUT = 512

EXPRESSIONS = [
    "neutral",
    "happy_grin",
    "wide_eyed_shock",
    "panicked_scream",
    "scared_side_glance",
    "sad_frown",
    "crying",
    "angry_furrowed",
    "smirk",
    "blink_closed",
    "talking_open",
]

BLACK = (16, 16, 20, 255)
WHITE = (252, 253, 255, 255)
MOUTH_DARK = (48, 18, 22, 255)
TONGUE_PINK = (238, 112, 130, 255)
TEAR_BLUE = (72, 186, 255, 235)
TEAR_HI = (225, 248, 255, 250)
BLUSH_PINK = (255, 148, 158, 120)


def _new_canvas() -> tuple[Image.Image, ImageDraw.ImageDraw]:
    img = Image.new("RGBA", (HI, HI), (0, 0, 0, 0))
    return img, ImageDraw.Draw(img)


def _circle(draw: ImageDraw.ImageDraw, cx: float, cy: float, rx: float, ry: float, fill, outline=None, width: int = 0):
    draw.ellipse([cx - rx, cy - ry, cx + rx, cy + ry], fill=fill, outline=outline, width=width)


def _arc_stroke(draw: ImageDraw.ImageDraw, cx: float, cy: float, rx: float, ry: float, a0: float, a1: float, width: int, color=BLACK, steps: int = 40):
    pts = []
    for i in range(steps + 1):
        t = math.radians(a0 + (a1 - a0) * (i / steps))
        pts.append((cx + rx * math.cos(t), cy + ry * math.sin(t)))
    draw.line(pts, fill=color, width=width, joint="curve")
    r = width * 0.48
    for px, py in (pts[0], pts[-1]):
        draw.ellipse([px - r, py - r, px + r, py + r], fill=color)


def _thick_line(draw: ImageDraw.ImageDraw, p0: tuple[float, float], p1: tuple[float, float], width: int, color=BLACK):
    draw.line([p0, p1], fill=color, width=width)
    r = width * 0.48
    for px, py in (p0, p1):
        draw.ellipse([px - r, py - r, px + r, py + r], fill=color)


def _quad_curve(draw: ImageDraw.ImageDraw, p0, p1, p2, width: int, color=BLACK, steps: int = 36):
    pts = []
    for i in range(steps + 1):
        t = i / steps
        mt = 1.0 - t
        x = mt * mt * p0[0] + 2 * mt * t * p1[0] + t * t * p2[0]
        y = mt * mt * p0[1] + 2 * mt * t * p1[1] + t * t * p2[1]
        pts.append((x, y))
    draw.line(pts, fill=color, width=width, joint="curve")
    r = width * 0.48
    for px, py in (pts[0], pts[-1]):
        draw.ellipse([px - r, py - r, px + r, py + r], fill=color)


def _draw_sweat_drop(draw: ImageDraw.ImageDraw, cx: float, cy: float, scale: float = 1.0):
    tip = (cx, cy - 115 * scale)
    r = 68 * scale
    pts = [
        tip,
        (cx + r * 0.95, cy + 12 * scale),
        (cx + r, cy + 48 * scale),
        (cx, cy + 108 * scale),
        (cx - r, cy + 48 * scale),
        (cx - r * 0.95, cy + 12 * scale),
    ]
    draw.polygon(pts, fill=TEAR_BLUE)
    _circle(draw, cx, cy + 40 * scale, r, r * 0.95, TEAR_BLUE, outline=BLACK, width=int(18 * scale))
    # Redraw interior fill over outline top arc
    draw.polygon(
        [
            (cx, cy - 100 * scale),
            (cx + r * 0.78, cy + 15 * scale),
            (cx, cy + 80 * scale),
            (cx - r * 0.78, cy + 15 * scale),
        ],
        fill=TEAR_BLUE,
    )
    draw.line([tip, (cx + r * 0.92, cy + 25 * scale)], fill=BLACK, width=int(18 * scale))
    draw.line([tip, (cx - r * 0.92, cy + 25 * scale)], fill=BLACK, width=int(18 * scale))
    _circle(draw, cx - 22 * scale, cy + 25 * scale, 18 * scale, 26 * scale, TEAR_HI)


def _draw_roblox_eye(draw: ImageDraw.ImageDraw, cx: float, cy: float, rx: float = 82, ry: float = 118, pupil_dx: float = 0, pupil_dy: float = 0, wide_sclera: bool = False):
    if wide_sclera:
        _circle(draw, cx, cy, rx * 1.45, ry * 1.25, WHITE, outline=BLACK, width=26)
        _circle(draw, cx + pupil_dx, cy + pupil_dy, rx * 0.56, ry * 0.50, BLACK)
        _circle(draw, cx + pupil_dx - 16, cy + pupil_dy - 22, 18, 22, WHITE)
    else:
        _circle(draw, cx, cy, rx, ry, BLACK)
        _circle(draw, cx - rx * 0.28 + pupil_dx * 0.3, cy - ry * 0.34 + pupil_dy * 0.3, rx * 0.32, ry * 0.28, WHITE)
        _circle(draw, cx + rx * 0.22, cy + ry * 0.25, rx * 0.14, ry * 0.12, WHITE)


def _draw_open_d_mouth(draw: ImageDraw.ImageDraw, cx: float, cy: float, w: float, h: float, inverted: bool = False):
    pts = []
    steps = 40
    if not inverted:
        # Flat/slightly curved upper lip, deep round bottom
        for i in range(steps + 1):
            t = i / steps
            x = cx - w + 2 * w * t
            y = cy - h * 0.25 + math.sin(math.pi * t) * h * 0.08
            pts.append((x, y))
        for i in range(steps + 1):
            a = math.pi * (i / steps)
            x = cx + w * math.cos(a)
            y = cy - h * 0.25 + math.sin(a) * h
            pts.append((x, y))
    else:
        # Screaming/crying inverted D
        for i in range(steps + 1):
            a = math.pi + math.pi * (i / steps)
            x = cx + w * math.cos(a)
            y = cy + h * 0.28 + math.sin(a) * h
            pts.append((x, y))
        for i in range(steps + 1):
            t = i / steps
            x = cx + w - 2 * w * t
            y = cy + h * 0.28 - math.sin(math.pi * t) * h * 0.08
            pts.append((x, y))

    draw.polygon(pts, fill=MOUTH_DARK)
    # Tongue inside bottom
    _circle(draw, cx, cy + h * (0.40 if not inverted else 0.12), w * 0.56, h * 0.36, TONGUE_PINK)
    # Teeth bar on top
    if not inverted:
        draw.polygon(
            [
                (cx - w * 0.85, cy - h * 0.22),
                (cx + w * 0.85, cy - h * 0.22),
                (cx + w * 0.72, cy + h * 0.06),
                (cx - w * 0.72, cy + h * 0.06),
            ],
            fill=WHITE,
        )
    draw.line(pts + [pts[0]], fill=BLACK, width=26, joint="curve")


def draw_expression(expr: str) -> Image.Image:
    img, draw = _new_canvas()
    # Face layout within 2048x2048 (with generous safety margin for cylindrical wrap)
    lx, rx = 740, 1308
    ey = 890
    by = 675
    my = 1365

    if expr == "neutral":
        _draw_roblox_eye(draw, lx, ey, 84, 122)
        _draw_roblox_eye(draw, rx, ey, 84, 122)
        _quad_curve(draw, (lx - 115, by + 25), (lx, by - 25), (lx + 115, by + 10), 28)
        _quad_curve(draw, (rx - 115, by + 10), (rx, by - 25), (rx + 115, by + 25), 28)
        _quad_curve(draw, (860, my - 20), (1024, my + 85), (1188, my - 20), 30)

    elif expr == "happy_grin":
        _circle(draw, lx - 140, ey + 155, 95, 55, BLUSH_PINK)
        _circle(draw, rx + 140, ey + 155, 95, 55, BLUSH_PINK)
        _draw_roblox_eye(draw, lx, ey - 10, 88, 128)
        _draw_roblox_eye(draw, rx, ey - 10, 88, 128)
        _quad_curve(draw, (lx - 125, by - 10), (lx, by - 75), (lx + 115, by - 15), 28)
        _quad_curve(draw, (rx - 115, by - 15), (rx, by - 75), (rx + 125, by - 10), 28)
        _draw_open_d_mouth(draw, 1024, my - 10, 235, 195, inverted=False)

    elif expr == "wide_eyed_shock":
        _draw_roblox_eye(draw, lx, ey, 95, 132, wide_sclera=True)
        _draw_roblox_eye(draw, rx, ey, 95, 132, wide_sclera=True)
        _quad_curve(draw, (lx - 130, by - 35), (lx - 10, by - 115), (lx + 110, by - 75), 28)
        _quad_curve(draw, (rx - 110, by - 75), (rx + 10, by - 115), (rx + 130, by - 35), 28)
        _circle(draw, 1024, my + 10, 88, 104, MOUTH_DARK, outline=BLACK, width=28)
        _circle(draw, 1024, my + 55, 45, 32, TONGUE_PINK)
        _draw_sweat_drop(draw, 1545, 760, scale=0.85)

    elif expr == "panicked_scream":
        _draw_roblox_eye(draw, lx, ey - 20, 105, 145, pupil_dx=8, wide_sclera=True)
        _draw_roblox_eye(draw, rx, ey - 20, 105, 145, pupil_dx=-8, wide_sclera=True)
        _quad_curve(draw, (lx - 140, by - 55), (lx, by - 145), (lx + 120, by - 85), 30)
        _quad_curve(draw, (rx - 120, by - 85), (rx, by - 145), (rx + 140, by - 55), 30)
        _draw_open_d_mouth(draw, 1024, my + 20, 250, 260, inverted=True)
        _draw_sweat_drop(draw, 1550, 720, scale=1.0)
        _draw_sweat_drop(draw, 490, 960, scale=0.8)

    elif expr == "scared_side_glance":
        _draw_roblox_eye(draw, lx, ey, 95, 128, pupil_dx=48, pupil_dy=8, wide_sclera=True)
        _draw_roblox_eye(draw, rx, ey, 95, 128, pupil_dx=48, pupil_dy=8, wide_sclera=True)
        _quad_curve(draw, (lx - 120, by - 15), (lx, by - 65), (lx + 110, by - 45), 28)
        _quad_curve(draw, (rx - 110, by - 45), (rx, by - 65), (rx + 120, by - 15), 28)
        # Wavy nervous mouth
        pts = []
        for i in range(36):
            t = i / 35.0
            x = 810 + 428 * t
            y = my + 20 + math.sin(t * math.pi * 3.0) * 32
            pts.append((x, y))
        draw.line(pts, fill=BLACK, width=30, joint="curve")
        _draw_sweat_drop(draw, 490, 770, scale=0.95)

    elif expr == "sad_frown":
        _draw_roblox_eye(draw, lx, ey + 20, 92, 125)
        _draw_roblox_eye(draw, rx, ey + 20, 92, 125)
        # Extra cute puppy shine
        _circle(draw, lx + 18, ey + 55, 22, 22, WHITE)
        _circle(draw, rx + 18, ey + 55, 22, 22, WHITE)
        # Slanted sad brows
        _quad_curve(draw, (lx - 120, by + 55), (lx, by + 20), (lx + 115, by - 45), 28)
        _quad_curve(draw, (rx - 115, by - 45), (rx, by + 20), (rx + 120, by + 55), 28)
        _quad_curve(draw, (845, my + 75), (1024, my - 65), (1203, my + 75), 30)

    elif expr == "crying":
        # Twin tear streams down cheeks
        for tx in (lx, rx):
            draw.rounded_rectangle([tx - 48, ey + 40, tx + 48, 1520], radius=44, fill=TEAR_BLUE, outline=BLACK, width=16)
            draw.line([(tx - 16, ey + 110), (tx - 16, 1430)], fill=TEAR_HI, width=16)
        # Squeezed shut curved crying eyes (> <)
        _quad_curve(draw, (lx - 110, ey - 60), (lx + 90, ey), (lx - 110, ey + 60), 34)
        _quad_curve(draw, (rx + 110, ey - 60), (rx - 90, ey), (rx + 110, ey + 60), 34)
        _quad_curve(draw, (lx - 115, by + 30), (lx, by + 5), (lx + 105, by - 55), 28)
        _quad_curve(draw, (rx - 105, by - 55), (rx, by + 5), (rx + 115, by + 30), 28)
        _draw_open_d_mouth(draw, 1024, my + 20, 195, 165, inverted=True)

    elif expr == "angry_furrowed":
        _draw_roblox_eye(draw, lx, ey + 15, 86, 118, pupil_dy=10)
        _draw_roblox_eye(draw, rx, ey + 15, 86, 118, pupil_dy=10)
        # Heavy angled furrowed eyebrows cutting over eyes
        _thick_line(draw, (lx - 130, by - 45), (lx + 140, by + 85), 38)
        _thick_line(draw, (rx + 130, by - 45), (rx - 140, by + 85), 38)
        # Fierce scowling mouth
        _quad_curve(draw, (820, my + 65), (1024, my - 70), (1228, my + 65), 32)

    elif expr == "smirk":
        _draw_roblox_eye(draw, lx, ey, 84, 112)
        _draw_roblox_eye(draw, rx, ey, 84, 112)
        # One brow cocked high, one flat cool
        _quad_curve(draw, (lx - 115, by + 5), (lx, by - 5), (lx + 115, by + 15), 28)
        _quad_curve(draw, (rx - 115, by - 15), (rx, by - 85), (rx + 125, by - 35), 28)
        # Crooked smirk up on viewer-right
        _quad_curve(draw, (860, my + 25), (1055, my + 55), (1235, my - 60), 30)

    elif expr == "blink_closed":
        _quad_curve(draw, (lx - 115, ey + 5), (lx, ey + 65), (lx + 115, ey + 5), 34)
        _quad_curve(draw, (rx - 115, ey + 5), (rx, ey + 65), (rx + 115, ey + 5), 34)
        _quad_curve(draw, (lx - 110, by + 15), (lx, by - 20), (lx + 110, by + 10), 26)
        _quad_curve(draw, (rx - 110, by + 10), (rx, by - 20), (rx + 110, by + 15), 26)
        _quad_curve(draw, (875, my - 15), (1024, my + 60), (1173, my - 15), 28)

    elif expr == "talking_open":
        _draw_roblox_eye(draw, lx, ey, 86, 124)
        _draw_roblox_eye(draw, rx, ey, 86, 124)
        _quad_curve(draw, (lx - 115, by + 5), (lx, by - 45), (lx + 115, by - 5), 28)
        _quad_curve(draw, (rx - 115, by - 5), (rx, by - 45), (rx + 115, by + 5), 28)
        # Clean rounded talking open mouth
        _circle(draw, 1024, my + 10, 142, 118, MOUTH_DARK, outline=BLACK, width=28)
        _circle(draw, 1024, my + 65, 85, 48, TONGUE_PINK)
        draw.chord([910, my - 98, 1138, my - 25], start=180, end=360, fill=WHITE, outline=BLACK, width=16)

    else:
        raise ValueError(f"Unknown expression: {expr}")

    return img.resize((OUT, OUT), Image.Resampling.LANCZOS)


def generate_all_faces() -> dict:
    FACES_DIR.mkdir(parents=True, exist_ok=True)
    cols, rows = 4, 3
    atlas = Image.new("RGBA", (cols * OUT, rows * OUT), (0, 0, 0, 0))
    layout = {"cols": cols, "rows": rows, "cell_px": OUT, "expressions": {}}

    for idx, expr in enumerate(EXPRESSIONS):
        face_img = draw_expression(expr)
        face_path = FACES_DIR / f"{expr}.png"
        face_img.save(face_path)

        c = idx % cols
        r = idx // cols
        atlas.paste(face_img, (c * OUT, r * OUT))
        # Blender UV origin is bottom-left; PIL row 0 is top row (v in [2/3, 1])
        layout["expressions"][expr] = {
            "col": c,
            "row": r,
            "u_offset": c / float(cols),
            "v_offset": (rows - 1 - r) / float(rows),
            "u_scale": 1.0 / float(cols),
            "v_scale": 1.0 / float(rows),
        }

    atlas_path = FACES_DIR / "face_atlas.png"
    atlas.save(atlas_path)

    meta_path = FACES_DIR / "face_atlas.json"
    meta_path.write_text(json.dumps(layout, indent=2), encoding="utf-8")
    print(f"Generated {len(EXPRESSIONS)} 512x512 face decals + atlas -> {FACES_DIR}")
    return layout


if __name__ == "__main__":
    generate_all_faces()
