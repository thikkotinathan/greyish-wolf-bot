"""Generate crisp Roblox clothing, Greyish-wolf outfit, and environment textures."""

from __future__ import annotations

import math
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

BASE_DIR = Path(__file__).resolve().parent
TEX_DIR = BASE_DIR / "textures"

CELL = 512


def _font(size: int):
    fonts_dir = BASE_DIR / "fonts"
    for name in ("Montserrat-Black.ttf", "Montserrat-ExtraBold.ttf"):
        p = fonts_dir / name
        if p.exists():
            return ImageFont.truetype(str(p), size)
    for win_name in ("C:/Windows/Fonts/ariblk.ttf", "C:/Windows/Fonts/arialbd.ttf"):
        if Path(win_name).exists():
            return ImageFont.truetype(win_name, size)
    return ImageFont.load_default()


def _paste_cell(atlas: Image.Image, cell_img: Image.Image, col: int, row: int):
    atlas.paste(cell_img, (col * CELL, row * CELL))


def make_greyish_wolf_torso() -> Path:
    """3x2 box face atlas (1536x1024): (0,0)=Front, (1,0)=Back, (2,0)=Left, (0,1)=Right, (1,1)=Top, (2,1)=Bottom."""
    atlas = Image.new("RGBA", (CELL * 3, CELL * 2), (20, 21, 26, 255))
    black = (20, 21, 26, 255)
    black_shade = (12, 13, 17, 255)
    white = (242, 244, 248, 255)
    white_shade = (218, 222, 228, 255)
    zip_silver = (195, 200, 210, 255)

    def base_panel(is_front=False, is_back=False):
        img = Image.new("RGBA", (CELL, CELL), black)
        d = ImageDraw.Draw(img)
        # Clean white upper-shoulder panels wrapping top shoulders cleanly
        if is_front:
            # Sporty curved/angled shoulder panels leaving center collar sleek
            d.polygon([(0, 0), (195, 0), (168, 138), (0, 148)], fill=white)
            d.polygon([(CELL, 0), (CELL - 195, 0), (CELL - 168, 138), (CELL, 148)], fill=white)
            d.line([(0, 148), (168, 138), (195, 0)], fill=white_shade, width=8)
            d.line([(CELL, 148), (CELL - 168, 138), (CELL - 195, 0)], fill=white_shade, width=8)
        else:
            d.rectangle([0, 0, CELL, 142], fill=white)
            d.rectangle([0, 136, CELL, 146], fill=white_shade)
            d.rectangle([0, 146, CELL, 154], fill=black_shade)

        if is_front:
            # Center zipper & collar placket
            d.rectangle([244, 0, 268, CELL], fill=black_shade)
            d.rectangle([251, 8, 261, CELL - 12], fill=zip_silver)
            for zy in range(24, CELL - 24, 24):
                d.rectangle([249, zy, 263, zy + 8], fill=(230, 234, 242, 255))
            # Zipper pull near collar
            d.rounded_rectangle([246, 155, 266, 184], radius=4, fill=(232, 236, 244, 255), outline=black_shade, width=2)
            # Jacket hem & subtle pocket seams
            d.rectangle([0, CELL - 42, CELL, CELL], fill=(14, 15, 19, 255))
            d.line([(55, 360), (165, 430)], fill=(38, 40, 48, 255), width=8)
            d.line([(CELL - 55, 360), (CELL - 165, 430)], fill=(38, 40, 48, 255), width=8)

            # Small white lightning/scribble emblem on anatomical LEFT chest (+X => u in [0.60..0.85])
            bolt = [
                (364, 184),
                (346, 220),
                (370, 219),
                (352, 258),
                (394, 212),
                (372, 212),
                (390, 182),
            ]
            d.polygon(bolt, fill=white)
            d.line([(338, 250), (394, 236)], fill=white, width=5)

        elif is_back:
            d.rectangle([0, 0, CELL, 156], fill=white)
            d.rectangle([0, 152, CELL, 162], fill=white_shade)
            d.rectangle([0, CELL - 42, CELL, CELL], fill=(14, 15, 19, 255))
        return img

    _paste_cell(atlas, base_panel(is_front=True), 0, 0)
    _paste_cell(atlas, base_panel(is_back=True), 1, 0)
    _paste_cell(atlas, base_panel(), 2, 0)
    _paste_cell(atlas, base_panel(), 0, 1)

    top_img = Image.new("RGBA", (CELL, CELL), white)
    _paste_cell(atlas, top_img, 1, 1)
    bot_img = Image.new("RGBA", (CELL, CELL), black_shade)
    _paste_cell(atlas, bot_img, 2, 1)

    out = TEX_DIR / "gw_torso.png"
    atlas.save(out)
    return out


def make_greyish_wolf_arm(is_left: bool) -> Path:
    """3x2 box face atlas for Greyish-wolf arms: white upper-arm panel, black sleeve, bold black '7' on outer left (+X)."""
    atlas = Image.new("RGBA", (CELL * 3, CELL * 2), (20, 21, 26, 255))
    black = (20, 21, 26, 255)
    black_shade = (12, 13, 17, 255)
    white = (242, 244, 248, 255)
    white_shade = (218, 222, 228, 255)
    skin = (242, 199, 168, 255)

    def sleeve_face(draw_seven: bool = False):
        img = Image.new("RGBA", (CELL, CELL), black)
        d = ImageDraw.Draw(img)
        # Upper half white shoulder/arm panel
        d.rectangle([0, 0, CELL, 232], fill=white)
        d.rectangle([0, 224, CELL, 236], fill=white_shade)
        # Ribbed cuff near wrist, skin hand at very bottom
        d.rectangle([0, 396, CELL, 434], fill=black_shade)
        d.rectangle([0, 434, CELL, CELL], fill=skin)

        if draw_seven:
            fnt = _font(185)
            txt = "7"
            bbox = d.textbbox((0, 0), txt, font=fnt)
            tw = bbox[2] - bbox[0]
            th = bbox[3] - bbox[1]
            tx = (CELL - tw) // 2 - bbox[0]
            ty = (224 - th) // 2 - bbox[1] - 4
            d.text((tx, ty), txt, font=fnt, fill=(14, 15, 19, 255))
        return img

    # (0,0)=Front(-Y), (1,0)=Back(+Y), (2,0)=Left(+X outer for left arm!), (0,1)=Right(-X)
    _paste_cell(atlas, sleeve_face(False), 0, 0)
    _paste_cell(atlas, sleeve_face(False), 1, 0)
    _paste_cell(atlas, sleeve_face(draw_seven=is_left), 2, 0)
    _paste_cell(atlas, sleeve_face(False), 0, 1)
    _paste_cell(atlas, Image.new("RGBA", (CELL, CELL), white), 1, 1)
    _paste_cell(atlas, Image.new("RGBA", (CELL, CELL), skin), 2, 1)

    out = TEX_DIR / ("gw_arm_left.png" if is_left else "gw_arm_right.png")
    atlas.save(out)
    return out


def make_greyish_wolf_leg() -> Path:
    """Dark grey/black plaid shorts/waistband on top, light-grey/white legs below, clean sneakers at bottom."""
    img = Image.new("RGBA", (CELL, CELL), (226, 229, 236, 255))
    d = ImageDraw.Draw(img)

    # Shorts/waistband zone: top 45% (y = 0..230)
    shorts_h = 230
    d.rectangle([0, 0, CELL, shorts_h], fill=(42, 45, 54, 255))
    # Tartan plaid grid
    for x in range(0, CELL, 64):
        d.rectangle([x, 0, x + 22, shorts_h], fill=(22, 24, 30, 255))
        d.rectangle([x + 36, 0, x + 44, shorts_h], fill=(74, 79, 92, 255))
    for y in range(0, shorts_h, 64):
        d.rectangle([0, y, CELL, y + 20], fill=(22, 24, 30, 175))
        d.rectangle([0, y + 36, CELL, y + 42], fill=(82, 88, 102, 165))
    # Waistband top trim + shorts hem
    d.rectangle([0, 0, CELL, 34], fill=(16, 17, 22, 255))
    d.rectangle([0, shorts_h - 10, CELL, shorts_h], fill=(18, 19, 24, 255))

    # Light-grey/white legs (y = 230..425)
    d.rectangle([0, shorts_h, CELL, 425], fill=(224, 227, 234, 255))

    # Crisp dark-charcoal & white sneakers at bottom (y = 425..512)
    d.rectangle([0, 425, CELL, 478], fill=(32, 34, 42, 255))
    d.rectangle([0, 478, CELL, CELL], fill=(246, 247, 250, 255))
    d.rectangle([0, 450, CELL, 460], fill=(235, 238, 244, 255))

    out = TEX_DIR / "gw_leg.png"
    img.save(out)
    return out


def make_supporting_clothing():
    # 1. Black puffer jacket (torso with zipper + plain quilted sleeve)
    def draw_puffer(with_zipper: bool):
        pimg = Image.new("RGBA", (CELL, CELL), (24, 26, 32, 255))
        pd = ImageDraw.Draw(pimg)
        for y in range(0, CELL, 72):
            pd.rectangle([0, y, CELL, y + 66], fill=(32, 35, 43, 255))
            pd.rectangle([0, y + 4, CELL, y + 24], fill=(46, 50, 60, 255))
            pd.rectangle([0, y + 64, CELL, y + 72], fill=(12, 13, 17, 255))
        if with_zipper:
            pd.rectangle([248, 0, 264, CELL], fill=(14, 15, 19, 255))
            pd.rectangle([253, 0, 259, CELL], fill=(165, 172, 184, 255))
        return pimg

    draw_puffer(True).save(TEX_DIR / "puffer_black.png")
    draw_puffer(False).save(TEX_DIR / "puffer_black_sleeve.png")

    # 2. Grey plaid pants with white sneakers
    img = Image.new("RGBA", (CELL, CELL), (138, 144, 156, 255))
    d = ImageDraw.Draw(img)
    for x in range(0, CELL, 64):
        d.rectangle([x, 0, x + 20, 435], fill=(92, 97, 108, 255))
        d.rectangle([x + 36, 0, x + 42, 435], fill=(176, 182, 194, 255))
    for y in range(0, 435, 64):
        d.rectangle([0, y, CELL, y + 18], fill=(92, 97, 108, 160))
        d.rectangle([0, y + 36, CELL, y + 42], fill=(186, 192, 204, 150))
    d.rectangle([0, 435, CELL, CELL], fill=(246, 248, 252, 255))
    d.rectangle([0, 435, CELL, 446], fill=(210, 214, 222, 255))
    img.save(TEX_DIR / "plaid_grey.png")

    # 3. Pink bathrobe (torso with V-lapel + plain belted sleeve)
    img = Image.new("RGBA", (CELL, CELL), (245, 166, 196, 255))
    d = ImageDraw.Draw(img)
    d.polygon([(140, 0), (256, 225), (372, 0), (310, 0), (256, 145), (202, 0)], fill=(252, 206, 224, 255))
    d.rectangle([0, 275, CELL, 330], fill=(224, 120, 162, 255))
    d.rounded_rectangle([225, 265, 287, 345], radius=14, fill=(236, 134, 175, 255))
    img.save(TEX_DIR / "bathrobe_pink.png")

    s_img = Image.new("RGBA", (CELL, CELL), (245, 166, 196, 255))
    sd = ImageDraw.Draw(s_img)
    sd.rectangle([0, CELL - 58, CELL, CELL], fill=(252, 206, 224, 255))
    s_img.save(TEX_DIR / "bathrobe_pink_sleeve.png")

    # 4. Red-and-black flannel pajamas
    img = Image.new("RGBA", (CELL, CELL), (196, 30, 38, 255))
    d = ImageDraw.Draw(img)
    for x in range(0, CELL, 80):
        d.rectangle([x, 0, x + 36, CELL], fill=(24, 20, 24, 255))
    for y in range(0, CELL, 80):
        d.rectangle([0, y, CELL, y + 36], fill=(24, 20, 24, 175))
    img.save(TEX_DIR / "flannel_red.png")

    # 5. Formal black suit with tie (3x2 atlas: front gets white V-shirt & red tie!)
    atlas = Image.new("RGBA", (CELL * 3, CELL * 2), (24, 25, 30, 255))
    f_img = Image.new("RGBA", (CELL, CELL), (24, 25, 30, 255))
    fd = ImageDraw.Draw(f_img)
    fd.polygon([(168, 0), (344, 0), (256, 230)], fill=(248, 249, 252, 255))
    fd.polygon([(236, 0), (276, 0), (274, 185), (256, 225), (238, 185)], fill=(208, 34, 42, 255))
    fd.polygon([(148, 0), (178, 0), (256, 235), (225, 245)], fill=(38, 40, 48, 255))
    fd.polygon([(364, 0), (334, 0), (256, 235), (287, 245)], fill=(38, 40, 48, 255))
    fd.ellipse([246, 290, 266, 310], fill=(70, 74, 84, 255))
    fd.ellipse([246, 365, 266, 385], fill=(70, 74, 84, 255))
    _paste_cell(atlas, f_img, 0, 0)
    atlas.save(TEX_DIR / "suit_black.png")

    # Plain charcoal suit sleeve with crisp white shirt cuff
    ss_img = Image.new("RGBA", (CELL, CELL), (24, 25, 30, 255))
    ssd = ImageDraw.Draw(ss_img)
    ssd.rectangle([0, 412, CELL, 434], fill=(246, 248, 252, 255))
    ss_img.save(TEX_DIR / "suit_sleeve.png")

    # 5b. Lawyer Charcoal-Navy Pinstripe Suit + Gold/Blue Tie (3x2 atlas) & Matching Cuff
    latlas = Image.new("RGBA", (CELL * 3, CELL * 2), (28, 36, 56, 255))
    l_panel = Image.new("RGBA", (CELL, CELL), (28, 36, 56, 255))
    lpd = ImageDraw.Draw(l_panel)
    for px in range(16, CELL, 34):
        lpd.line([(px, 0), (px, CELL)], fill=(48, 60, 88, 255), width=2)
    for col, row in [(1, 0), (2, 0), (0, 1), (1, 1), (2, 1)]:
        _paste_cell(latlas, l_panel, col, row)
    lf = l_panel.copy()
    lfd = ImageDraw.Draw(lf)
    lfd.polygon([(170, 0), (342, 0), (256, 232)], fill=(248, 250, 254, 255))
    lfd.polygon([(236, 0), (276, 0), (272, 185), (256, 224), (240, 185)], fill=(26, 98, 186, 255))
    lfd.line([(244, 65), (274, 95)], fill=(238, 194, 68, 255), width=6)
    lfd.line([(240, 130), (272, 160)], fill=(238, 194, 68, 255), width=6)
    lfd.polygon([(148, 0), (178, 0), (256, 236), (225, 246)], fill=(42, 54, 82, 255))
    lfd.polygon([(364, 0), (334, 0), (256, 236), (287, 246)], fill=(42, 54, 82, 255))
    lfd.ellipse([246, 290, 266, 310], fill=(220, 185, 76, 255))
    _paste_cell(latlas, lf, 0, 0)
    latlas.save(TEX_DIR / "lawyer_suit.png")

    ls_img = Image.new("RGBA", (CELL, CELL), (28, 36, 56, 255))
    lsd = ImageDraw.Draw(ls_img)
    lsd.rectangle([0, 412, CELL, 434], fill=(248, 250, 254, 255))
    ls_img.save(TEX_DIR / "lawyer_sleeve.png")

    # 5c. Vibrant Bread Dudes Classmate & Town Hoodies (saturated colors, contrast zippers & pockets)
    for hname, rgb, trim in [
        ("hoodie_navy", (37, 99, 235), (248, 250, 252)),       # Vibrant Cobalt #2563EB
        ("hoodie_emerald", (56, 201, 126), (248, 250, 252)),   # Bright Mint-Emerald #38C97E
        ("hoodie_coral", (255, 90, 82), (248, 250, 252)),      # Electric Coral-Red #FF5A52
        ("hoodie_cobalt", (37, 99, 235), (255, 208, 38)),      # Cobalt w/ Yellow trim
        ("hoodie_yellow", (255, 208, 38), (35, 39, 48)),       # Sunny Yellow #FFD026
        ("hoodie_orange", (242, 107, 33), (248, 250, 252)),    # Terracotta Orange #F26B21
    ]:
        himg = Image.new("RGBA", (CELL, CELL), (*rgb, 255))
        hd = ImageDraw.Draw(himg)
        hd.line([(256, 0), (256, CELL)], fill=(22, 26, 34, 255), width=8)
        hd.line([(232, 16), (232, 175)], fill=(*trim, 255), width=10)
        hd.line([(280, 16), (280, 175)], fill=(*trim, 255), width=10)
        hd.rectangle([156, 310, 356, 462], fill=(max(0, rgb[0] - 24), max(0, rgb[1] - 24), max(0, rgb[2] - 24), 255))
        hd.rectangle([0, CELL - 38, CELL, CELL], fill=(*trim, 255))
        himg.save(TEX_DIR / f"{hname}.png")
        hs = Image.new("RGBA", (CELL, CELL), (*rgb, 255))
        ImageDraw.Draw(hs).rectangle([0, CELL - 46, CELL, CELL], fill=(*trim, 255))
        hs.save(TEX_DIR / f"{hname}_sleeve.png")

    # 6. Bright popping tees + cargo/denim pants with two-tone sneakers
    for cname, rgb in [
        ("tee_yellow", (255, 208, 38)),
        ("tee_blue", (37, 99, 235)),
        ("tee_mint", (56, 201, 126)),
        ("tee_coral", (255, 90, 82)),
    ]:
        timg = Image.new("RGBA", (CELL, CELL), (*rgb, 255))
        td = ImageDraw.Draw(timg)
        collar = tuple(max(0, int(c * 0.78)) for c in rgb)
        td.arc([160, -45, 352, 95], 0, 180, fill=(*collar, 255), width=22)
        td.rectangle([0, CELL - 32, CELL, CELL], fill=(*collar, 255))
        timg.save(TEX_DIR / f"{cname}.png")

    for pname, rgb, shoe_top, shoe_acc in [
        ("pants_denim", (54, 102, 204), (255, 90, 82), (248, 250, 252)),
        ("pants_dark", (36, 40, 50), (37, 99, 235), (248, 250, 252)),
        ("pants_cargo", (142, 118, 86), (242, 107, 33), (248, 250, 252)),
    ]:
        pimg = Image.new("RGBA", (CELL, CELL), (*rgb, 255))
        pd = ImageDraw.Draw(pimg)
        if pname == "pants_cargo":
            pd.rectangle([72, 140, 224, 285], fill=(118, 96, 68, 255), outline=(88, 70, 48, 255), width=6)
            pd.rectangle([288, 140, 440, 285], fill=(118, 96, 68, 255), outline=(88, 70, 48, 255), width=6)
            pd.rectangle([0, 0, CELL, 34], fill=(42, 34, 28, 255))
        # Crisp two-tone sneakers (vibrant color upper + white tongue stripe + bright white sole)
        pd.rectangle([0, 422, CELL, 474], fill=(*shoe_top, 255))
        pd.rectangle([168, 426, 344, 448], fill=(*shoe_acc, 255))
        pd.rectangle([0, 474, CELL, CELL], fill=(248, 250, 252, 255))
        pd.rectangle([0, 470, CELL, 478], fill=(28, 30, 36, 255))
        pimg.save(TEX_DIR / f"{pname}.png")


def make_environment_textures():
    # Cobblestone plaza tile
    img = Image.new("RGBA", (CELL, CELL), (182, 184, 190, 255))
    d = ImageDraw.Draw(img)
    for row in range(4):
        off = 64 if row % 2 else 0
        for col in range(-1, 5):
            x0 = col * 128 + off + 6
            y0 = row * 128 + 6
            shade = 192 + ((row * 3 + col * 5) % 4) * 8
            d.rounded_rectangle([x0, y0, x0 + 114, y0 + 114], radius=16, fill=(shade, shade - 2, shade - 4, 255), outline=(132, 134, 140, 255), width=4)
    img.save(TEX_DIR / "cobblestone.png")

    # Kitchen checkered floor
    img = Image.new("RGBA", (CELL, CELL), (245, 243, 238, 255))
    d = ImageDraw.Draw(img)
    for r in range(4):
        for c in range(4):
            col = (246, 244, 238, 255) if (r + c) % 2 == 0 else (178, 212, 226, 255)
            d.rectangle([c * 128, r * 128, (c + 1) * 128, (r + 1) * 128], fill=col, outline=(210, 214, 220, 255), width=2)
    img.save(TEX_DIR / "kitchen_tile.png")

    # School hallway tile
    img = Image.new("RGBA", (CELL, CELL), (228, 232, 240, 255))
    d = ImageDraw.Draw(img)
    for r in range(4):
        for c in range(4):
            col = (232, 236, 242, 255) if (r + c) % 2 == 0 else (206, 216, 232, 255)
            d.rectangle([c * 128, r * 128, (c + 1) * 128, (r + 1) * 128], fill=col, outline=(185, 192, 206, 255), width=2)
    img.save(TEX_DIR / "school_tile.png")

    # Grass studs (bright lime-green fallback matching Bread Dudes #65D92E)
    img = Image.new("RGBA", (CELL, CELL), (101, 217, 46, 255))
    d = ImageDraw.Draw(img)
    for r in range(4):
        for c in range(4):
            cx = c * 128 + 64
            cy = r * 128 + 64
            d.ellipse([cx - 32, cy - 32, cx + 32, cy + 32], fill=(86, 198, 92, 255), outline=(62, 164, 68, 255), width=4)
    img.save(TEX_DIR / "grass_studs.png")

    # Clock face
    img = Image.new("RGBA", (CELL, CELL), (250, 248, 240, 255))
    d = ImageDraw.Draw(img)
    d.ellipse([18, 18, CELL - 18, CELL - 18], fill=(252, 251, 246, 255), outline=(36, 38, 44, 255), width=18)
    for i in range(12):
        ang = math.radians(i * 30 - 90)
        x0 = 256 + math.cos(ang) * 185
        y0 = 256 + math.sin(ang) * 185
        x1 = 256 + math.cos(ang) * 212
        y1 = 256 + math.sin(ang) * 212
        d.line([(x0, y0), (x1, y1)], fill=(32, 34, 40, 255), width=10 if i % 3 == 0 else 5)
    # Hands (static backup; real 3D clock hands also animate!)
    d.ellipse([240, 240, 272, 272], fill=(32, 34, 40, 255))
    img.save(TEX_DIR / "clock_face.png")


def generate_all_textures():
    TEX_DIR.mkdir(parents=True, exist_ok=True)
    make_greyish_wolf_torso()
    make_greyish_wolf_arm(is_left=True)
    make_greyish_wolf_arm(is_left=False)
    make_greyish_wolf_leg()
    make_supporting_clothing()
    make_environment_textures()
    print(f"Generated clothing and environment textures -> {TEX_DIR}")


if __name__ == "__main__":
    generate_all_textures()
