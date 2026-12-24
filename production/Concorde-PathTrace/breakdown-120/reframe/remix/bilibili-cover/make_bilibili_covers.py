"""Generate Bilibili 16:9 and 4:3 big-type covers plus feed preview sheet
for Concorde-Remix-4K.mp4 (协和逐日 · 观测窗 Remix).

Uses native 6K exploded Concorde keyart (straight alpha) and 8K procedural
eclipse corona plate from breakdown-120 without touching any upstream files.
"""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path
import math

import numpy as np
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont


HERO_PATH = Path(r"D:\Claude\Concorde-PathTrace\breakdown-120\blueprint\keyart\final\straight.png")
SUN_PATH = Path(r"D:\Claude\Concorde-PathTrace\breakdown-120\sun\clean\F1440-wide.png")
OUT_DIR = Path(r"D:\Claude\Concorde-PathTrace\breakdown-120\reframe\remix\bilibili-cover")

FONT_DIR = Path(r"C:\Windows\Fonts")
FONT_MAP = {
    "serif": FONT_DIR / "NotoSerifSC-VF.ttf",
    "sans": FONT_DIR / "NotoSansSC-VF.ttf",
    "en": FONT_DIR / "bahnschrift.ttf",
}

# Verified 8K corona source geometry from breakdown-120/keyart.py
SUN_SRC_CX = 5094.0
SUN_SRC_CY = 1165.14
SUN_SRC_R = 894.0

# Palette
SPACE_DARK = (4, 8, 15)
CREAM = (255, 248, 236)       # #FFF8EC
WHITE = (255, 255, 255)
SILVER = (221, 232, 240)      # #DDE8F0
ORANGE_BADGE = (255, 132, 31) # #FF841F
ORANGE_TEXT = (255, 149, 51)  # #FF9533
ORANGE_DOT = (255, 138, 38)   # #FF8A26
BADGE_INK = (7, 11, 18)       # #070B12


@lru_cache(maxsize=64)
def load_font(family: str, size: int, weight: int, width: int = 100) -> ImageFont.FreeTypeFont:
    font = ImageFont.truetype(str(FONT_MAP[family]), size=size)
    if family == "en":
        font.set_variation_by_axes([weight, width])
    else:
        font.set_variation_by_axes([weight])
    return font


@lru_cache(maxsize=1)
def load_sun() -> Image.Image:
    return Image.open(SUN_PATH).convert("RGB")


@lru_cache(maxsize=1)
def load_hero_enhanced() -> Image.Image:
    """Load 6K straight-alpha Concorde render and apply crisp restrained grading."""
    raw = Image.open(HERO_PATH).convert("RGBA")
    r, g, b, a = raw.split()
    rgb = Image.merge("RGB", (r, g, b))
    rgb = ImageEnhance.Contrast(rgb).enhance(1.10)
    rgb = ImageEnhance.Brightness(rgb).enhance(1.06)
    rgb = ImageEnhance.Color(rgb).enhance(1.14)
    er, eg, eb = rgb.split()
    return Image.merge("RGBA", (er, eg, eb, a))


def build_corona_background(
    w: int,
    h: int,
    sun_cx: float,
    sun_cy: float,
    sun_r: float,
    brightness: float = 0.96,
    scrim_mode: str = "left",
) -> Image.Image:
    """Sample 8K procedural corona into (w, h) with wide smoothstep edge feathering
    and subtle directional dark scrim for high-contrast typography."""
    src = load_sun()
    fac = SUN_SRC_R / sun_r

    # Destination-to-source mapping
    tx = SUN_SRC_CX - sun_cx * fac
    ty = SUN_SRC_CY - sun_cy * fac
    bx = tx + w * fac
    by = ty + h * fac

    left = max(0, round(-tx / fac))
    top = max(0, round(-ty / fac))
    right = min(w, round((src.width - tx) / fac))
    bottom = min(h, round((src.height - ty) / fac))

    dst = Image.new("RGB", (w, h), SPACE_DARK)

    if right > left and bottom > top:
        src_box = (
            max(0.0, tx),
            max(0.0, ty),
            min(float(src.width), bx),
            min(float(src.height), by),
        )
        pw = right - left
        ph = bottom - top
        patch = src.resize((pw, ph), Image.Resampling.LANCZOS, box=src_box)

        # Slightly boost corona silk contrast while keeping black moon disc neutral
        patch_arr = np.asarray(patch, dtype=np.float32) / 255.0
        # Gentle luminance lift in mid-high corona, deep blacks stay pinned near zero
        patch_arr = np.clip((patch_arr ** 0.94) * brightness, 0.0, 1.0)
        patch = Image.fromarray(np.uint8(np.round(patch_arr * 255.0)))

        # Wide smoothstep feather wherever the source plate ends inside the frame
        feather_x = max(180.0, w * 0.16)
        feather_y = max(180.0, h * 0.18)
        alpha = np.ones((ph, pw), dtype=np.float32)
        if left > 0:
            ramp = np.clip(np.arange(pw, dtype=np.float32) / feather_x, 0.0, 1.0)
            alpha *= (ramp * ramp * (3.0 - 2.0 * ramp))[None, :]
        if right < w:
            ramp = np.clip(np.arange(pw - 1, -1, -1, dtype=np.float32) / feather_x, 0.0, 1.0)
            alpha *= (ramp * ramp * (3.0 - 2.0 * ramp))[None, :]
        if top > 0:
            ramp = np.clip(np.arange(ph, dtype=np.float32) / feather_y, 0.0, 1.0)
            alpha *= (ramp * ramp * (3.0 - 2.0 * ramp))[:, None]
        if bottom < h:
            ramp = np.clip(np.arange(ph - 1, -1, -1, dtype=np.float32) / feather_y, 0.0, 1.0)
            alpha *= (ramp * ramp * (3.0 - 2.0 * ramp))[:, None]

        # Also gently feather the outer extreme edge if the corona hits top/bottom heavily
        # so transition into SPACE_DARK feels like infinite deep space
        mask_im = Image.fromarray(np.uint8(np.round(alpha * 255.0)))
        dst.paste(patch, (left, top), mask_im)

    # Low-res gradient pass for atmospheric depth + typography legibility scrim
    gw, gh = 320, max(180, round(320 * h / w))
    yy, xx = np.mgrid[0:gh, 0:gw].astype(np.float32)
    nx = xx / (gw - 1)
    ny = yy / (gh - 1)

    if scrim_mode == "left":
        # Rich deep space blue-slate ambient behind aircraft + darker left column for text
        ambient = np.exp(-(((nx - 0.56) ** 2) / 0.24 + ((ny - 0.62) ** 2) / 0.22))
        amber_hint = np.exp(-(((nx - 0.42) ** 2) / 0.14 + ((ny - 0.72) ** 2) / 0.14))
        under_rgb = np.stack(
            [
                3.0 + ambient * 10.0 + amber_hint * 8.0,
                7.0 + ambient * 18.0 + amber_hint * 4.0,
                14.0 + ambient * 30.0,
            ],
            axis=2,
        )
        # Smooth scrim darkening left 42% for >10:1 text contrast
        t = np.clip((nx - 0.05) / 0.46, 0.0, 1.0)
        scrim_strength = 0.80 * ((1.0 - t) ** 1.75)
        # Subtle bottom-right corner vignette for Bilibili duration badge clarity
        br = np.clip((nx - 0.74) / 0.26, 0.0, 1.0) * np.clip((ny - 0.76) / 0.24, 0.0, 1.0)
        scrim_strength = np.clip(scrim_strength + 0.42 * (br ** 1.5), 0.0, 0.90)
    else:
        # 4:3 mode: top-left calm dark zone for giant horizontal headline
        ambient = np.exp(-(((nx - 0.58) ** 2) / 0.28 + ((ny - 0.66) ** 2) / 0.22))
        amber_hint = np.exp(-(((nx - 0.28) ** 2) / 0.20 + ((ny - 0.80) ** 2) / 0.16))
        under_rgb = np.stack(
            [
                3.0 + ambient * 11.0 + amber_hint * 7.0,
                7.0 + ambient * 18.0 + amber_hint * 3.0,
                14.0 + ambient * 30.0,
            ],
            axis=2,
        )
        # Top-biased gradient scrim so Row 1/2/3 pop sharply
        ty_scrim = np.clip((ny - 0.04) / 0.52, 0.0, 1.0)
        tx_scrim = np.clip((nx - 0.48) / 0.52, 0.0, 1.0)
        top_dark = 0.80 * ((1.0 - ty_scrim) ** 1.65) * (1.0 - 0.35 * (tx_scrim ** 1.4))
        left_dark = 0.38 * ((1.0 - np.clip(nx / 0.36, 0.0, 1.0)) ** 1.7)
        br = np.clip((nx - 0.68) / 0.32, 0.0, 1.0) * np.clip((ny - 0.80) / 0.20, 0.0, 1.0)
        scrim_strength = np.clip(np.maximum(top_dark, left_dark) + 0.45 * (br ** 1.4), 0.0, 0.88)

    under = Image.fromarray(np.uint8(np.clip(under_rgb, 0, 255))).resize((w, h), Image.Resampling.BICUBIC)
    scrim_mask = Image.fromarray(np.uint8(np.round(scrim_strength * 255.0))).resize((w, h), Image.Resampling.BICUBIC)
    return Image.composite(under, dst, scrim_mask)


def paste_hero_premultiplied(dst: Image.Image, target_w: int, x: int, y: int) -> tuple[int, int, int, int]:
    """Scale straight-alpha 6K Concorde in premultiplied RGBa space for halo-free edges,
    composite two-layer soft shadows, and paste onto dst."""
    hero = load_hero_enhanced()
    target_h = round(target_w * hero.height / hero.width)

    # Premultiplied resize eliminates dark fringing around bright wing edges
    premult = hero.convert("RGBa").resize((target_w, target_h), Image.Resampling.LANCZOS)
    layer = premult.convert("RGBA")
    alpha = layer.getchannel("A")

    # Tight contact shadow + broad ambient separation shadow over the bright corona
    pad = max(80, round(target_w * 0.05))
    sh_canvas = Image.new("L", (target_w + pad * 2, target_h + pad * 2), 0)
    sh_canvas.paste(alpha, (pad, pad))

    wide_sh = sh_canvas.filter(ImageFilter.GaussianBlur(radius=max(10, target_w * 0.014)))
    wide_sh = wide_sh.point(lambda v: round(v * 0.50))
    tight_sh = sh_canvas.filter(ImageFilter.GaussianBlur(radius=max(3, target_w * 0.004)))
    tight_sh = tight_sh.point(lambda v: round(v * 0.42))

    # Composite shadows safely even when hero extends slightly outside canvas bounds
    dark_patch = Image.new("RGB", wide_sh.size, (1, 3, 7))
    dst.paste(dark_patch, (x - pad, y - pad + round(target_w * 0.004)), wide_sh)
    dst.paste(dark_patch, (x - pad, y - pad + round(target_w * 0.0015)), tight_sh)
    dst.paste(layer, (x, y), alpha)

    # Actual visible aircraft bbox in canvas coordinates
    a_arr = np.asarray(alpha)
    ys, xs = np.where(a_arr > 20)
    return (x + int(xs.min()), y + int(ys.min()), x + int(xs.max()), y + int(ys.max()))


def measure_tracked_text(text: str, font: ImageFont.FreeTypeFont, tracking: int) -> tuple[int, int, int, int]:
    """Return tight ink bounding box (x0, y0, x1, y1) relative to origin (0, 0) using anchor='lt'."""
    dummy = Image.new("L", (4, 4), 0)
    draw = ImageDraw.Draw(dummy)
    cursor = 0.0
    min_x, min_y = math.inf, math.inf
    max_x, max_y = -math.inf, -math.inf
    for i, ch in enumerate(text):
        bb = draw.textbbox((cursor, 0), ch, font=font, anchor="lt")
        min_x = min(min_x, bb[0])
        min_y = min(min_y, bb[1])
        max_x = max(max_x, bb[2])
        max_y = max(max_y, bb[3])
        adv = draw.textlength(ch, font=font)
        cursor += adv + (tracking if i < len(text) - 1 else 0)
    return (round(min_x), round(min_y), round(max_x), round(max_y))


def render_tracked_text_layer(
    text: str,
    font: ImageFont.FreeTypeFont,
    color: tuple[int, int, int],
    tracking: int = 0,
    shadow_radius: float = 18.0,
    shadow_alpha: float = 0.85,
    shadow_offset: tuple[int, int] = (0, 10),
) -> tuple[Image.Image, tuple[int, int, int, int]]:
    """Render tracked text into a padded RGBA layer with soft deep outer shadow (no hard stroke).
    Returns (layer, ink_bbox_inside_layer)."""
    bx0, by0, bx1, by1 = measure_tracked_text(text, font, tracking)
    ink_w = bx1 - bx0
    ink_h = by1 - by0
    pad = math.ceil(shadow_radius * 3.0) + max(abs(shadow_offset[0]), abs(shadow_offset[1])) + 16
    lw = ink_w + pad * 2
    lh = ink_h + pad * 2

    mask = Image.new("L", (lw, lh), 0)
    md = ImageDraw.Draw(mask)
    cursor = float(pad - bx0)
    origin_y = float(pad - by0)
    for i, ch in enumerate(text):
        md.text((cursor, origin_y), ch, font=font, fill=255, anchor="lt")
        cursor += md.textlength(ch, font=font) + (tracking if i < len(text) - 1 else 0)

    # Double-layer soft shadow: broad atmospheric lift + tight edge separation
    out = Image.new("RGBA", (lw, lh), (0, 0, 0, 0))
    sh_wide = mask.filter(ImageFilter.GaussianBlur(radius=shadow_radius))
    sh_wide = sh_wide.point(lambda v: round(v * shadow_alpha * 0.72))
    sh_tight = mask.filter(ImageFilter.GaussianBlur(radius=max(2.0, shadow_radius * 0.28)))
    sh_tight = sh_tight.point(lambda v: round(v * shadow_alpha * 0.85))

    wide_layer = Image.new("RGBA", (lw, lh), (2, 5, 11, 0))
    wide_layer.putalpha(sh_wide)
    out.alpha_composite(wide_layer, dest=shadow_offset)

    tight_layer = Image.new("RGBA", (lw, lh), (2, 5, 11, 0))
    tight_layer.putalpha(sh_tight)
    out.alpha_composite(tight_layer, dest=(round(shadow_offset[0] * 0.35), round(shadow_offset[1] * 0.35)))

    fg = Image.new("RGBA", (lw, lh), (*color, 0))
    fg.putalpha(mask)
    out.alpha_composite(fg)

    return out, (pad, pad, pad + ink_w, pad + ink_h)


def render_4k_badge_layer(
    badge_h: int,
    pad_x_ratio: float = 0.28,
    radius_ratio: float = 0.16,
    shadow_radius: float = 14.0,
) -> tuple[Image.Image, tuple[int, int, int, int]]:
    """Draw a 2x supersampled rounded orange '4K' badge with exact visual ink centering."""
    ss = 2
    bh = badge_h * ss
    # Choose font size so '4K' cap height fills ~62% of badge height
    font_size = round(bh * 0.80)
    font = load_font("en", font_size, 700, 100)
    tx0, ty0, tx1, ty1 = measure_tracked_text("4K", font, round(font_size * 0.02))
    tw = tx1 - tx0
    th = ty1 - ty0
    bw = round(tw + bh * pad_x_ratio * 2)
    corner_r = round(bh * radius_ratio)

    # Render sharp badge at 2x
    badge = Image.new("RGBA", (bw, bh), (0, 0, 0, 0))
    bd = ImageDraw.Draw(badge)
    bd.rounded_rectangle((0, 0, bw - 1, bh - 1), radius=corner_r, fill=(*ORANGE_BADGE, 255))

    # Subtle top sheen highlight for refined tactile finish
    sheen = Image.new("RGBA", (bw, bh), (0, 0, 0, 0))
    sd = ImageDraw.Draw(sheen)
    sd.rounded_rectangle((2, 2, bw - 3, bh // 2), radius=corner_r, fill=(255, 224, 175, 24))
    badge.alpha_composite(sheen)

    # Center text using true pixel ink bounding box
    draw_x = (bw - tw) / 2.0 - tx0
    draw_y = (bh - th) / 2.0 - ty0
    tracking = round(font_size * 0.02)
    cursor = draw_x
    for i, ch in enumerate("4K"):
        bd.text((cursor, draw_y), ch, font=font, fill=(*BADGE_INK, 255), anchor="lt")
        cursor += bd.textlength(ch, font=font) + (tracking if i == 0 else 0)

    # Downsample to 1x using premultiplied LANCZOS
    w1 = round(bw / ss)
    h1 = round(bh / ss)
    badge_1x = badge.convert("RGBa").resize((w1, h1), Image.Resampling.LANCZOS).convert("RGBA")

    # Add soft drop shadow around badge
    pad = math.ceil(shadow_radius * 3.0) + 16
    out = Image.new("RGBA", (w1 + pad * 2, h1 + pad * 2), (0, 0, 0, 0))
    sh_mask = Image.new("L", out.size, 0)
    sh_mask.paste(badge_1x.getchannel("A"), (pad, pad))
    sh_mask = sh_mask.filter(ImageFilter.GaussianBlur(radius=shadow_radius)).point(lambda v: round(v * 0.72))
    sh_layer = Image.new("RGBA", out.size, (2, 5, 11, 0))
    sh_layer.putalpha(sh_mask)
    out.alpha_composite(sh_layer, dest=(0, round(shadow_radius * 0.6)))
    out.alpha_composite(badge_1x, dest=(pad, pad))

    return out, (pad, pad, pad + w1, pad + h1)


def render_data_hook_layer(
    size_cn: int,
    size_num: int,
    tracking_cn: int = 4,
    shadow_radius: float = 12.0,
) -> tuple[Image.Image, tuple[int, int, int, int]]:
    """Render '112万面 · 805部件' with bright white Bahnschrift numerals, silver Noto Sans SC units,
    and an amber separator dot aligned to the visual midline."""
    f_num = load_font("en", size_num, 700, 96)
    f_cn = load_font("sans", size_cn, 800)

    segments = [
        ("112", f_num, WHITE, round(size_num * 0.015)),
        ("万面", f_cn, SILVER, tracking_cn),
        (" · ", f_cn, ORANGE_DOT, 0),
        ("805", f_num, WHITE, round(size_num * 0.015)),
        ("部件", f_cn, SILVER, tracking_cn),
    ]

    # Measure each segment tightly and align all along a common vertical midline
    dummy = Image.new("L", (4, 4), 0)
    dd = ImageDraw.Draw(dummy)
    measured = []
    max_h = 0
    for txt, font, color, trk in segments:
        if txt == " · ":
            # Draw crisp circular dot explicitly instead of font glyph
            dot_gap = round(size_cn * 0.36)
            dot_d = max(14, round(size_cn * 0.16))
            measured.append(("DOT", None, color, dot_gap * 2 + dot_d, dot_d, 0, 0, 0))
            max_h = max(max_h, dot_d)
        else:
            x0, y0, x1, y1 = measure_tracked_text(txt, font, trk)
            w = x1 - x0
            h = y1 - y0
            measured.append((txt, font, color, w, h, x0, y0, trk))
            max_h = max(max_h, h)

    # Slight visual gap between numerals and CJK units
    inter_gaps = [round(size_cn * 0.08), 0, 0, round(size_cn * 0.08), 0]
    total_w = sum(m[3] for m in measured) + sum(inter_gaps[:-1])

    pad = math.ceil(shadow_radius * 3.0) + 16
    lw = total_w + pad * 2
    lh = max_h + pad * 2
    mid_y = pad + max_h / 2.0

    fg = Image.new("RGBA", (lw, lh), (0, 0, 0, 0))
    fd = ImageDraw.Draw(fg)
    cursor_x = float(pad)
    for idx, (txt, font, color, w, h, x0, y0, trk) in enumerate(measured):
        if txt == "DOT":
            dot_d = h
            cx = cursor_x + w / 2.0
            fd.ellipse(
                (cx - dot_d / 2.0, mid_y - dot_d / 2.0, cx + dot_d / 2.0, mid_y + dot_d / 2.0),
                fill=(*color, 255),
            )
            cursor_x += w
        else:
            # Anchor numerals slightly closer to CJK bottom baseline
            if font is f_num:
                y_pos = mid_y - h / 2.0 - y0 + round(size_cn * 0.02)
            else:
                y_pos = mid_y - h / 2.0 - y0
            cx = cursor_x - x0
            for j, ch in enumerate(txt):
                fd.text((cx, y_pos), ch, font=font, fill=(*color, 255), anchor="lt")
                cx += fd.textlength(ch, font=font) + (trk if j < len(txt) - 1 else 0)
            cursor_x += w
        if idx < len(measured) - 1:
            cursor_x += inter_gaps[idx]

    alpha_mask = fg.getchannel("A")
    out = Image.new("RGBA", (lw, lh), (0, 0, 0, 0))
    sh = alpha_mask.filter(ImageFilter.GaussianBlur(radius=shadow_radius)).point(lambda v: round(v * 0.85))
    sh_layer = Image.new("RGBA", (lw, lh), (2, 5, 11, 0))
    sh_layer.putalpha(sh)
    out.alpha_composite(sh_layer, dest=(0, round(shadow_radius * 0.5)))
    out.alpha_composite(fg)

    return out, (pad, pad, pad + total_w, pad + max_h)


def paste_by_ink_origin(canvas: Image.Image, layer: Image.Image, ink_bbox: tuple[int, int, int, int], target_x: int, target_y: int) -> tuple[int, int, int, int]:
    """Composite RGBA layer onto RGB canvas so ink_bbox[0:2] lands exactly at (target_x, target_y)."""
    ox = target_x - ink_bbox[0]
    oy = target_y - ink_bbox[1]
    base = canvas.convert("RGBA")
    base.alpha_composite(layer, dest=(ox, oy))
    canvas.paste(base.convert("RGB"))
    return (
        target_x,
        target_y,
        target_x + (ink_bbox[2] - ink_bbox[0]),
        target_y + (ink_bbox[3] - ink_bbox[1]),
    )


def draw_accent_bar(canvas: Image.Image, x: int, y: int, w: int, h: int, color: tuple[int, int, int] = ORANGE_BADGE) -> None:
    """Draw a crisp rounded accent rule."""
    ss = 2
    im = Image.new("RGBA", (w * ss, h * ss), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((0, 0, w * ss - 1, h * ss - 1), radius=(h * ss) // 2, fill=(*color, 255))
    im1 = im.convert("RGBa").resize((w, h), Image.Resampling.LANCZOS).convert("RGBA")
    base = canvas.convert("RGBA")
    base.alpha_composite(im1, dest=(x, y))
    canvas.paste(base.convert("RGB"))


def make_16x9_cover() -> Image.Image:
    W, H = 3840, 2160
    canvas = build_corona_background(
        W, H,
        sun_cx=2880,
        sun_cy=940,
        sun_r=760,
        brightness=0.98,
        scrim_mode="left",
    )

    # 6K exploded Concorde shifted slightly right so nose has breathing room and tail frames text cleanly
    hero_bbox = paste_hero_premultiplied(canvas, target_w=2740, x=1160, y=395)
    print(f"[16:9] hero visible bbox: {hero_bbox}")

    # Clean left monument typography with breathing room beside tail
    f_main = load_font("serif", 536, 900)
    f_sub = load_font("sans", 210, 900)

    l_top, b_top = render_tracked_text_layer("协和", f_main, CREAM, tracking=40, shadow_radius=24, shadow_alpha=0.90, shadow_offset=(0, 14))
    l_bot, b_bot = render_tracked_text_layer("逐日", f_main, CREAM, tracking=40, shadow_radius=24, shadow_alpha=0.90, shadow_offset=(0, 14))
    l_badge, b_badge = render_4k_badge_layer(badge_h=198, pad_x_ratio=0.25, radius_ratio=0.17, shadow_radius=16)
    l_sub, b_sub = render_tracked_text_layer("特效拆解", f_sub, ORANGE_TEXT, tracking=14, shadow_radius=18, shadow_alpha=0.90, shadow_offset=(0, 10))
    l_hook, b_hook = render_data_hook_layer(size_cn=110, size_num=120, tracking_cn=4, shadow_radius=14)

    tx = 162
    y_top = 212
    line_gap = 78
    sub_gap = 128
    bar_gap = 64
    hook_gap = 56

    bb_top = paste_by_ink_origin(canvas, l_top, b_top, tx, y_top)
    bb_bot = paste_by_ink_origin(canvas, l_bot, b_bot, tx, bb_top[3] + line_gap)

    # Row 3: 4K badge + 特效拆解 vertically centered to each other
    row3_y = bb_bot[3] + sub_gap
    badge_h = b_badge[3] - b_badge[1]
    sub_h = b_sub[3] - b_sub[1]
    row3_h = max(badge_h, sub_h)
    bb_badge = paste_by_ink_origin(canvas, l_badge, b_badge, tx + 6, row3_y + (row3_h - badge_h) // 2)
    bb_sub = paste_by_ink_origin(canvas, l_sub, b_sub, bb_badge[2] + 36, row3_y + (row3_h - sub_h) // 2)

    # Short orange divider bar
    bar_y = max(bb_badge[3], bb_sub[3]) + bar_gap
    draw_accent_bar(canvas, tx + 8, bar_y, 136, 12, ORANGE_BADGE)

    # Row 4: Data hook
    bb_hook = paste_by_ink_origin(canvas, l_hook, b_hook, tx + 8, bar_y + 12 + hook_gap)

    print(f"[16:9] text bboxes: top={bb_top}, bot={bb_bot}, badge={bb_badge}, sub={bb_sub}, hook={bb_hook}")
    return canvas


def make_4x3_cover() -> Image.Image:
    W, H = 2400, 1800
    canvas = build_corona_background(
        W, H,
        sun_cx=1835,
        sun_cy=950,
        sun_r=545,
        brightness=0.98,
        scrim_mode="top",
    )

    # Exploded Concorde sweeps diagonally across the middle-lower canvas, leaving the top text band clean
    hero_bbox = paste_hero_premultiplied(canvas, target_w=2280, x=95, y=600)
    print(f"[4:3] hero visible bbox: {hero_bbox}")

    # Giant horizontal headline safely in top band (far above bottom 15% y>1530 Bilibili overlay zone)
    f_main = load_font("serif", 412, 900)
    f_sub = load_font("sans", 184, 900)

    l_main, b_main = render_tracked_text_layer("协和逐日", f_main, CREAM, tracking=30, shadow_radius=22, shadow_alpha=0.92, shadow_offset=(0, 12))
    l_badge, b_badge = render_4k_badge_layer(badge_h=176, pad_x_ratio=0.25, radius_ratio=0.17, shadow_radius=14)
    l_sub, b_sub = render_tracked_text_layer("特效拆解", f_sub, ORANGE_TEXT, tracking=14, shadow_radius=16, shadow_alpha=0.92, shadow_offset=(0, 9))
    l_hook, b_hook = render_data_hook_layer(size_cn=84, size_num=92, tracking_cn=3, shadow_radius=12)

    tx = 112
    y_main = 84
    bb_main = paste_by_ink_origin(canvas, l_main, b_main, tx, y_main)

    row2_y = bb_main[3] + 64
    badge_h = b_badge[3] - b_badge[1]
    sub_h = b_sub[3] - b_sub[1]
    row2_h = max(badge_h, sub_h)
    bb_badge = paste_by_ink_origin(canvas, l_badge, b_badge, tx + 6, row2_y + (row2_h - badge_h) // 2)
    bb_sub = paste_by_ink_origin(canvas, l_sub, b_sub, bb_badge[2] + 32, row2_y + (row2_h - sub_h) // 2)

    bar_y = max(bb_badge[3], bb_sub[3]) + 40
    draw_accent_bar(canvas, tx + 8, bar_y, 112, 10, ORANGE_BADGE)
    bb_hook = paste_by_ink_origin(canvas, l_hook, b_hook, tx + 8, bar_y + 10 + 34)

    print(f"[4:3] text bboxes: main={bb_main}, badge={bb_badge}, sub={bb_sub}, hook={bb_hook}")
    return canvas


def draw_rounded_card(
    canvas: Image.Image,
    img: Image.Image,
    x: int,
    y: int,
    card_w: int,
    radius: int,
    overlay_style: str = "4x3",
    duration: str = "02:01",
    views: str = "12.4万",
    danmaku: str = "863",
) -> None:
    """Paste a simulated Bilibili feed card with bottom gradient scrim, stats, and duration badge."""
    card_h = round(card_w * img.height / img.width)
    resized = img.resize((card_w, card_h), Image.Resampling.LANCZOS).convert("RGBA")

    # Add Bilibili bottom dark gradient overlay
    scrim = Image.new("RGBA", (card_w, card_h), (0, 0, 0, 0))
    scrim_h = round(card_h * (0.28 if overlay_style == "4x3" else 0.30))
    arr = np.zeros((scrim_h, card_w, 4), dtype=np.uint8)
    for row in range(scrim_h):
        t = row / max(1, scrim_h - 1)
        arr[row, :, 3] = round(170 * (t ** 1.6))
    scrim.paste(Image.fromarray(arr, mode="RGBA"), (0, card_h - scrim_h))
    resized.alpha_composite(scrim)

    # Stats & duration text scaled proportionally
    fs = max(10, round(card_w * 0.036))
    f_stat = load_font("sans", fs, 500)
    d = ImageDraw.Draw(resized)
    pad_x = max(5, round(card_w * 0.025))
    pad_y = max(4, round(card_h * 0.028))

    if overlay_style == "4x3":
        d.text((pad_x, card_h - pad_y), f"▶ {views}  弹幕 {danmaku}", font=f_stat, fill=(255, 255, 255, 238), anchor="lb")
        d.text((card_w - pad_x, card_h - pad_y), duration, font=f_stat, fill=(255, 255, 255, 245), anchor="rb")
    else:
        # 16:9 web/list style dark pill duration badge at bottom-right
        tb = d.textbbox((0, 0), duration, font=f_stat, anchor="lt")
        tw, th = tb[2] - tb[0], tb[3] - tb[1]
        bx1 = card_w - pad_x
        by1 = card_h - pad_y
        bx0 = bx1 - tw - round(fs * 0.7)
        by0 = by1 - th - round(fs * 0.4)
        d.rounded_rectangle((bx0, by0, bx1, by1), radius=max(3, round(fs * 0.25)), fill=(0, 0, 0, 175))
        d.text(((bx0 + bx1) / 2 - tb[0] - tw / 2, (by0 + by1) / 2 - tb[1] - th / 2), duration, font=f_stat, fill=(255, 255, 255, 245), anchor="lt")

    # Round card corners
    mask = Image.new("L", (card_w * 2, card_h * 2), 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, card_w * 2 - 1, card_h * 2 - 1), radius=radius * 2, fill=255)
    mask = mask.resize((card_w, card_h), Image.Resampling.LANCZOS)
    canvas.paste(resized.convert("RGB"), (x, y), mask)


def make_feed_preview(cov_16x9: Image.Image, cov_4x3: Image.Image) -> Image.Image:
    """Create a realistic Bilibili feed preview sheet testing 16:9, 4:3, 360px & 180px readability."""
    PW, PH = 2160, 1480
    sheet = Image.new("RGB", (PW, PH), (241, 242, 245))
    d = ImageDraw.Draw(sheet)

    f_hdr = load_font("sans", 28, 700)
    f_lbl = load_font("sans", 20, 600)
    f_title = load_font("sans", 16, 500)
    f_sub = load_font("sans", 13, 400)

    ink = (24, 25, 28)
    muted = (118, 124, 134)

    # Header band
    d.rectangle((0, 0, PW, 78), fill=(255, 255, 255))
    d.text((48, 39), "B站封面真机信息流模拟校验板 · 协和逐日（观测窗 Remix 4K）", font=f_hdr, fill=ink, anchor="lm")
    d.text((PW - 48, 39), "模拟遮挡：底部播放量 / 弹幕 / 02:01 时长角标", font=f_lbl, fill=muted, anchor="rm")
    d.line((0, 78, PW, 78), fill=(224, 226, 232), width=2)

    # Top row: large side-by-side comparison
    d.text((48, 108), "16:9 主封面（PC端 / 搜索 / 动态 / 分享）", font=f_lbl, fill=ink, anchor="lt")
    draw_rounded_card(sheet, cov_16x9, 48, 142, 1180, radius=14, overlay_style="16x9")

    d.text((1276, 108), "4:3 专版封面（手机双列首页推荐）", font=f_lbl, fill=ink, anchor="lt")
    draw_rounded_card(sheet, cov_4x3, 1276, 142, 836, radius=14, overlay_style="4x3")

    # Divider
    d.line((48, 834, PW - 48, 834), fill=(214, 218, 226), width=2)

    # Bottom section: Mobile cards at realistic display sizes
    d.text((48, 862), "手机端双列推荐模拟 · 4:3（360px 宽）", font=f_lbl, fill=ink, anchor="lt")
    c1_x, c1_y = 48, 898
    d.rounded_rectangle((c1_x - 8, c1_y - 8, c1_x + 368, c1_y + 365), radius=12, fill=(255, 255, 255))
    draw_rounded_card(sheet, cov_4x3, c1_x, c1_y, 360, radius=8, overlay_style="4x3")
    d.text((c1_x + 6, c1_y + 282), "把112万面协和号彻底拆穿！4K自写光追", font=f_title, fill=ink, anchor="lt")
    d.text((c1_x + 6, c1_y + 306), "特效拆解：拍日全食的相机藏在哪？", font=f_title, fill=ink, anchor="lt")
    d.text((c1_x + 6, c1_y + 335), "UP主名称 · 刚刚发布", font=f_sub, fill=muted, anchor="lt")

    # Tiny 180px stress test (both 4:3 and 16:9)
    d.text((480, 862), "极限小图压测 · 4:3（180px 宽）", font=f_lbl, fill=ink, anchor="lt")
    c2_x, c2_y = 480, 898
    d.rounded_rectangle((c2_x - 6, c2_y - 6, c2_x + 186, c2_y + 195), radius=10, fill=(255, 255, 255))
    draw_rounded_card(sheet, cov_4x3, c2_x, c2_y, 180, radius=6, overlay_style="4x3")
    d.text((c2_x + 4, c2_y + 144), "把112万面协和号...", font=f_sub, fill=ink, anchor="lt")
    d.text((c2_x + 4, c2_y + 165), "12.4万播放", font=load_font("sans", 11, 400), fill=muted, anchor="lt")

    d.text((480, 1126), "极限小图压测 · 16:9（180px 宽）", font=f_lbl, fill=ink, anchor="lt")
    c3_x, c3_y = 480, 1162
    d.rounded_rectangle((c3_x - 6, c3_y - 6, c3_x + 186, c3_y + 150), radius=10, fill=(255, 255, 255))
    draw_rounded_card(sheet, cov_16x9, c3_x, c3_y, 180, radius=6, overlay_style="16x9")
    d.text((c3_x + 4, c3_y + 110), "把112万面协和号...", font=f_sub, fill=ink, anchor="lt")

    # 16:9 list card (320px wide)
    d.text((860, 862), "搜索 / 侧边栏列表模拟 · 16:9（320px 宽）", font=f_lbl, fill=ink, anchor="lt")
    c4_x, c4_y = 860, 898
    d.rounded_rectangle((c4_x - 10, c4_y - 10, c4_x + 760, c4_y + 190), radius=12, fill=(255, 255, 255))
    draw_rounded_card(sheet, cov_16x9, c4_x, c4_y, 320, radius=8, overlay_style="16x9")
    d.text((c4_x + 340, c4_y + 14), "把112万面协和号彻底拆穿！4K自写光追特效拆解：", font=load_font("sans", 20, 600), fill=ink, anchor="lt")
    d.text((c4_x + 340, c4_y + 44), "拍日全食的相机藏在哪？【协和逐日】", font=load_font("sans", 20, 600), fill=ink, anchor="lt")
    d.text((c4_x + 340, c4_y + 92), "UP主名称 · 12.4万观看 · 2小时前", font=load_font("sans", 15, 400), fill=muted, anchor="lt")
    d.text((c4_x + 340, c4_y + 122), "4K  ·  24fps  ·  C++ BVH光追  ·  程序化日冕", font=load_font("sans", 14, 500), fill=ORANGE_BADGE, anchor="lt")

    # Dark mode preview strip on bottom right
    d.text((860, 1126), "深色模式双列模拟 · 4:3（280px 宽）+ 16:9（320px 宽）", font=f_lbl, fill=ink, anchor="lt")
    dm_x, dm_y = 860, 1162
    d.rounded_rectangle((dm_x - 10, dm_y - 10, dm_x + 1252, dm_y + 266), radius=14, fill=(23, 24, 28))
    draw_rounded_card(sheet, cov_4x3, dm_x + 12, dm_y + 12, 280, radius=8, overlay_style="4x3")
    d.text((dm_x + 16, dm_y + 230), "把112万面协和号彻底拆穿！", font=f_title, fill=(232, 234, 238), anchor="lt")
    draw_rounded_card(sheet, cov_16x9, dm_x + 332, dm_y + 24, 340, radius=8, overlay_style="16x9")
    d.text((dm_x + 336, dm_y + 226), "把112万面协和号彻底拆穿！4K光追", font=f_title, fill=(232, 234, 238), anchor="lt")

    # Checklist note in dark strip right side
    note_x = dm_x + 716
    f_note_t = load_font("sans", 19, 700)
    f_note = load_font("sans", 16, 400)
    d.text((note_x, dm_y + 26), "排版自检基准", font=f_note_t, fill=ORANGE_TEXT, anchor="lt")
    lines = [
        "• 4:3 核心文字全部位于上部安全区，零遮挡",
        "• 16:9 左侧 40% 暗空压字，避开右下角时长",
        "• 主标思源宋体 900 + 副标思源黑体 900",
        "• 6K 透明底爆炸机 × 8K 程序化日冕直出",
        "• 无锯齿预乘缩放，双层柔影非硬描边",
    ]
    for i, line in enumerate(lines):
        d.text((note_x, dm_y + 66 + i * 32), line, font=f_note, fill=(208, 214, 224), anchor="lt")

    return sheet


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)

    cov_16x9_4k = make_16x9_cover()
    p_16x9_png = OUT_DIR / "Concorde-Remix-Cover-16x9-4K.png"
    p_16x9_jpg = OUT_DIR / "Concorde-Remix-Cover-16x9-Bilibili.jpg"
    cov_16x9_4k.save(p_16x9_png, compress_level=4)
    cov_16x9_bili = cov_16x9_4k.resize((1920, 1080), Image.Resampling.LANCZOS)
    cov_16x9_bili.save(p_16x9_jpg, quality=95, subsampling=0, optimize=True)

    cov_4x3_uhd = make_4x3_cover()
    p_4x3_png = OUT_DIR / "Concorde-Remix-Cover-4x3-UHD.png"
    p_4x3_jpg = OUT_DIR / "Concorde-Remix-Cover-4x3-Bilibili.jpg"
    cov_4x3_uhd.save(p_4x3_png, compress_level=4)
    cov_4x3_bili = cov_4x3_uhd.resize((1600, 1200), Image.Resampling.LANCZOS)
    cov_4x3_bili.save(p_4x3_jpg, quality=95, subsampling=0, optimize=True)

    sheet = make_feed_preview(cov_16x9_bili, cov_4x3_bili)
    p_sheet = OUT_DIR / "Bilibili-Feed-Preview.png"
    sheet.save(p_sheet, compress_level=4)

    for p in (p_16x9_png, p_16x9_jpg, p_4x3_png, p_4x3_jpg, p_sheet):
        with Image.open(p) as im:
            print(f"SAVED {p.name}: {im.size} {im.mode} {p.stat().st_size / 1024:.1f} KiB")


if __name__ == "__main__":
    main()
