#!/usr/bin/env python3
"""
Parameter-driven asset & .fprj generator for the GTA 6 Xiaomi Smart Band 9 Pro (336x480) watchface.
Reads layout, colors, and data bindings from theme.json, generates 4x supersampled PNG sprites
into build/src/images/ and build/src/AOD/images/, emits .fprj XMLs, compiles build/output/GTA6_Draft.bin
via build_watchface.py, and renders build/output/draft_composite_check.png for visual inspection.
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
from build_watchface import compile_fprj

SS = 4  # 4x supersampling for crisp anti-aliased sprites


def hex_rgba(h: str, alpha: int = 255) -> tuple[int, int, int, int]:
    h = h.lstrip("#")
    return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16), alpha)


def find_font(candidates: list[str], size: int, variation_axes: list[float] | None = None) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    fonts_dir = Path(r"C:\Windows\Fonts")
    for name in candidates:
        p = fonts_dir / name
        if p.is_file():
            try:
                font = ImageFont.truetype(str(p), size)
                if variation_axes and hasattr(font, "set_variation_by_axes"):
                    try:
                        font.set_variation_by_axes(variation_axes)
                    except Exception:
                        pass
                return font
            except Exception:
                pass
    return ImageFont.load_default()


def draw_star_poly(cx: float, cy: float, r_out: float, r_in: float) -> list[tuple[float, float]]:
    pts = []
    for i in range(10):
        ang = math.radians(-90 + i * 36)
        r = r_out if i % 2 == 0 else r_in
        pts.append((cx + r * math.cos(ang), cy + r * math.sin(ang)))
    return pts


def draw_heart(dr: ImageDraw.ImageDraw, cx: float, cy: float, s: float, fill: tuple[int, int, int, int]):
    pts = []
    for deg in range(0, 360, 12):
        t = math.radians(deg)
        x = 16 * (math.sin(t) ** 3)
        y = -(13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t))
        pts.append((cx + x * s / 17.0, cy + y * s / 17.0))
    dr.polygon(pts, fill=fill)


def draw_bolt(dr: ImageDraw.ImageDraw, cx: float, cy: float, s: float, fill: tuple[int, int, int, int]):
    raw = [(0.14, -0.95), (-0.65, 0.12), (-0.05, 0.12), (-0.18, 0.95), (0.65, -0.14), (0.05, -0.14)]
    dr.polygon([(cx + x * s, cy + y * s) for x, y in raw], fill=fill)


def draw_eye(dr: ImageDraw.ImageDraw, cx: float, cy: float, s: float, color: tuple[int, int, int, int]):
    # Almond eye outline + pupil
    top = [(cx - s * 0.95, cy), (cx - s * 0.45, cy - s * 0.58), (cx, cy - s * 0.68), (cx + s * 0.45, cy - s * 0.58), (cx + s * 0.95, cy)]
    bot = [(cx + s * 0.95, cy), (cx + s * 0.45, cy + s * 0.58), (cx, cy + s * 0.68), (cx - s * 0.45, cy + s * 0.58), (cx - s * 0.95, cy)]
    dr.line(top + bot[1:], fill=color, width=max(1, int(s * 0.34)), joint="curve")
    pr = s * 0.32
    dr.ellipse((cx - pr, cy - pr, cx + pr, cy + pr), fill=color)


def make_digit_sprites(out_dir: Path, prefix: str, w: int, h: int, font_candidates: list[str], font_px: int, color: tuple[int, int, int, int], shadow: bool = True, outline_only: bool = False, variation_axes: list[float] | None = None) -> list[str]:
    files = []
    font = find_font(font_candidates, font_px * SS, variation_axes=variation_axes)
    for d in range(10):
        fname = f"{prefix}_{d}.png"
        im = Image.new("RGBA", (w * SS, h * SS), (0, 0, 0, 0))
        dr = ImageDraw.Draw(im)
        ch = str(d)
        bbox = dr.textbbox((0, 0), ch, font=font)
        tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
        tx = (w * SS - tw) / 2 - bbox[0]
        ty = (h * SS - th) / 2 - bbox[1]
        if shadow and not outline_only:
            dr.text((tx, ty + 2 * SS), ch, font=font, fill=(0, 0, 0, 230))
        if outline_only:
            dr.text((tx, ty), ch, font=font, fill=(0, 0, 0, 0), stroke_width=max(2, int(1.4 * SS)), stroke_fill=color)
        else:
            dr.text((tx, ty), ch, font=font, fill=color)
        im.resize((w, h), Image.Resampling.LANCZOS).save(out_dir / fname)
        files.append(fname)
    return files


def make_colon_sprite(out_dir: Path, fname: str, w: int, h: int, font_candidates: list[str], font_px: int, color: tuple[int, int, int, int], shadow: bool = True, y_nudge: float = -2.0, variation_axes: list[float] | None = None) -> None:
    font = find_font(font_candidates, font_px * SS, variation_axes=variation_axes)
    im = Image.new("RGBA", (w * SS, h * SS), (0, 0, 0, 0))
    dr = ImageDraw.Draw(im)
    bbox = dr.textbbox((0, 0), ":", font=font)
    tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
    tx = (w * SS - tw) / 2 - bbox[0]
    ty = (h * SS - th) / 2 - bbox[1] + y_nudge * SS
    if shadow:
        dr.text((tx, ty + 2 * SS), ":", font=font, fill=(0, 0, 0, 230))
    dr.text((tx, ty), ":", font=font, fill=color)
    im.resize((w, h), Image.Resampling.LANCZOS).save(out_dir / fname)


def make_vitals_sprites(out_dir: Path, cfg: dict) -> dict[str, list[tuple[int, str]]]:
    v = cfg["layout"]["vitals"]
    pal = cfg["palette"]
    step = v["step_pct"]
    bd = v["badge_d"]
    gap = v["gap_x"]
    bh = v["bar_h"]
    badge_bg = hex_rgba(pal["badge_dark"])
    badge_bd = hex_rgba(pal["badge_dark_border"])
    trough_bg = hex_rgba(pal["trough_bg"], 235)
    trough_bd = hex_rgba(pal["trough_border"])
    white = (255, 255, 255, 255)

    specs = [
        ("health", v["health_w"], hex_rgba(pal["health_pink"]), hex_rgba(pal["health_low"]), True),
        ("stamina", v["stamina_w"], hex_rgba(pal["stamina_mint"]), hex_rgba(pal["stamina_mint"]), False),
        ("focus", v["focus_w"], hex_rgba(pal["focus_purple"]), hex_rgba(pal["focus_purple"]), False),
    ]
    out: dict[str, list[tuple[int, str]]] = {}

    for kind, bar_w, color, low_color, has_split in specs:
        total_w = bd + gap + bar_w
        total_h = bd
        entries = []
        for pct in range(0, 101, step):
            fname = f"vital_{kind}_{pct}.png"
            im = Image.new("RGBA", (total_w * SS, total_h * SS), (0, 0, 0, 0))
            dr = ImageDraw.Draw(im)
            is_low_hp = kind == "health" and pct <= 20
            is_low_stam = kind == "stamina" and pct <= 15
            is_zero_focus = kind == "focus" and pct == 0

            cur_badge_bg = badge_bg
            cur_badge_bd = badge_bd
            cur_badge_w = SS
            cur_trough_bg = trough_bg
            cur_trough_bd = trough_bd
            cur_trough_w = int(1.5 * SS)
            icon_c = color

            if is_low_hp:
                # Real GTA 6 low-health (<20%): crimson track, red border, red-bordered dark crimson badge
                cur_badge_bg = (69, 10, 10, 235)
                cur_badge_bd = low_color
                cur_badge_w = max(2, int(1.2 * SS))
                cur_trough_bg = (127, 29, 29, 145)
                cur_trough_bd = low_color
                icon_c = low_color
            elif is_low_stam:
                # Real GTA 6 low/depleted stamina (<=15%): muted teal-gray track + crisp light-gray outline
                cur_badge_bd = (226, 232, 240, 115)
                cur_badge_w = max(2, int(1.2 * SS))
                cur_trough_bg = (18, 42, 44, 200)
                cur_trough_bd = (226, 232, 240, 108)
            elif is_zero_focus:
                # Real GTA 6 depleted focus (0%): dimmed muted purple-gray track + dimmed eye badge
                cur_badge_bg = (28, 26, 38, 130)
                cur_badge_bd = (148, 163, 184, 56)
                cur_trough_bg = (36, 30, 52, 135)
                cur_trough_bd = (148, 163, 184, 42)
                icon_c = (157, 132, 246, 122)

            # Circular icon badge
            dr.ellipse((0, 0, bd * SS - 1, bd * SS - 1), fill=cur_badge_bg, outline=cur_badge_bd, width=cur_badge_w)
            cx, cy = (bd * SS) / 2, (bd * SS) / 2
            if kind == "health":
                draw_heart(dr, cx, cy + 0.4 * SS, 4.4 * SS, icon_c)
            elif kind == "stamina":
                draw_bolt(dr, cx, cy, 4.8 * SS, icon_c)
            else:
                draw_eye(dr, cx, cy, 4.8 * SS, icon_c)

            # Sharp-cornered bar trough (1.5px radius) centered vertically
            bx0 = (bd + gap) * SS
            by0 = int(((total_h - bh) / 2) * SS)
            bx1 = total_w * SS - 1
            by1 = by0 + bh * SS - 1
            dr.rounded_rectangle((bx0, by0, bx1, by1), radius=int(1.5 * SS), fill=cur_trough_bg, outline=cur_trough_bd, width=cur_trough_w)

            # Inner fill
            inset = int(1.5 * SS)
            inner_w = (bx1 - bx0 - 2 * inset)
            fill_w = int(round(inner_w * pct / 100.0))
            if fill_w > 0:
                dr.rectangle((bx0 + inset, by0 + inset, bx0 + inset + fill_w, by1 - inset), fill=color)

            # 50% vertical divider notch (ONLY Health bar: pure white normally, red when <=20%; Stamina & Focus have ZERO divider)
            if has_split:
                mid_x = int((bx0 + bx1) / 2)
                notch_half = max(2, int(0.75 * SS))
                notch_col = low_color if is_low_hp else white
                dr.rectangle((mid_x - notch_half, by0 + inset, mid_x + notch_half, by1 - inset), fill=notch_col)

            im.resize((total_w, total_h), Image.Resampling.LANCZOS).save(out_dir / fname)
            entries.append((pct, fname))
        out[kind] = entries
    return out


def make_wanted_stars_sprites(out_dir: Path, cfg: dict) -> list[tuple[int, str]]:
    wcfg = cfg["layout"]["wanted"]
    pal = cfg["palette"]
    sz = wcfg["star_size"]
    gap = wcfg["star_gap"]
    total_w = 6 * sz + 5 * gap
    thresholds = wcfg["hr_thresholds"]
    entries = []

    for count, thr in enumerate(thresholds):
        fname = f"wanted_{count}.png"
        im = Image.new("RGBA", (total_w * SS, sz * SS), (0, 0, 0, 0))
        dr = ImageDraw.Draw(im)
        # Strict star color rule: white in blue_circles (1-2*) and red_circles (3-4*); red in red_zone 5*;
        # 6* ONLY appears as SOLID WHITE (never red, never hollow).
        is_red = count == 5
        lit_col = hex_rgba(pal["star_red"]) if is_red else hex_rgba(pal["star_white"])
        dim_outline = hex_rgba(pal["star_dim"], 90)

        for i in range(6):
            cx = (i * (sz + gap) + sz / 2) * SS
            cy = (sz / 2) * SS + 0.5 * SS
            pts = draw_star_poly(cx, cy, (sz * 0.48) * SS, (sz * 0.21) * SS)
            if i < count:
                dr.polygon(pts, fill=lit_col)
            else:
                dr.polygon(pts, fill=(0, 0, 0, 110), outline=dim_outline, width=max(1, int(1.1 * SS)))
        im.resize((total_w, sz), Image.Resampling.LANCZOS).save(out_dir / fname)
        entries.append((thr, fname))
    return entries


def make_heat_badges(out_dir: Path, cfg: dict) -> dict[str, list[tuple[int, str]]]:
    d = cfg["layout"]["wanted"]["heat_d"]
    pal = cfg["palette"]
    on_fill = hex_rgba(pal["heat_red_fill"])
    on_rim = hex_rgba(pal["heat_red_rim"])
    off_fill = hex_rgba(pal["heat_dim_fill"], 150)
    off_rim = (255, 255, 255, 32)
    out = {}

    for kind in ("hanger", "witness", "car"):
        entries = []
        for idx, on in ((0, False), (1, True)):
            fname = f"heat_{kind}_{idx}.png"
            im = Image.new("RGBA", (d * SS, d * SS), (0, 0, 0, 0))
            dr = ImageDraw.Draw(im)
            dr.ellipse((0, 0, d * SS - 1, d * SS - 1), fill=on_fill if on else off_fill, outline=on_rim if on else off_rim, width=SS)
            fg = (255, 255, 255, 255) if on else (255, 255, 255, 65)
            cut = on_fill if on else off_fill
            c = d * SS / 2

            if kind == "hanger":
                dr.arc((c - 1.5 * SS, c - 4.2 * SS, c + 1.5 * SS, c - 1.2 * SS), 160, 40, fill=fg, width=max(2, int(1.3 * SS)))
                dr.polygon([(c, c - 1.0 * SS), (c - 4.8 * SS, c + 2.8 * SS), (c + 4.8 * SS, c + 2.8 * SS)], outline=fg, width=max(2, int(1.3 * SS)))
            elif kind == "witness":
                dr.ellipse((c - 2.1 * SS, c - 4.4 * SS, c + 2.1 * SS, c - 0.2 * SS), fill=fg)
                dr.chord((c - 4.3 * SS, c + 0.5 * SS, c + 4.3 * SS, c + 6.5 * SS), 180, 360, fill=fg)
            else:
                # Front-view sedan
                dr.rounded_rectangle((c - 4.6 * SS, c - 1.4 * SS, c + 4.6 * SS, c + 3.2 * SS), radius=1.2 * SS, fill=fg)
                dr.polygon([(c - 3.6 * SS, c - 1.2 * SS), (c - 2.4 * SS, c - 3.8 * SS), (c + 2.4 * SS, c - 3.8 * SS), (c + 3.6 * SS, c - 1.2 * SS)], fill=fg)
                dr.polygon([(c - 2.8 * SS, c - 1.3 * SS), (c - 1.9 * SS, c - 3.0 * SS), (c + 1.9 * SS, c - 3.0 * SS), (c + 2.8 * SS, c - 1.3 * SS)], fill=cut)
                dr.rectangle((c - 3.8 * SS, c - 0.1 * SS, c - 2.2 * SS, c + 1.0 * SS), fill=cut)
                dr.rectangle((c + 2.2 * SS, c - 0.1 * SS, c + 3.8 * SS, c + 1.0 * SS), fill=cut)
                dr.rectangle((c - 1.5 * SS, c + 0.3 * SS, c + 1.5 * SS, c + 1.1 * SS), fill=cut)

            im.resize((d, d), Image.Resampling.LANCZOS).save(out_dir / fname)
            entries.append((idx, fname))
        out[kind] = entries
    return out


def make_arc_gauge_sprites(out_dir: Path, name: str, d: int, arc_color: tuple[int, int, int, int], icon_kind: str, step_pct: int = 10) -> list[tuple[int, str]]:
    entries = []
    is_tel = icon_kind in ("buckme", "wallet")
    for pct in range(0, 101, step_pct):
        fname = f"gauge_{name}_{pct}.png"
        im = Image.new("RGBA", (d * SS, d * SS), (0, 0, 0, 0))
        dr = ImageDraw.Draw(im)
        c = d * SS / 2
        disc_r = (d * 0.47) * SS
        disc_fill = (16, 18, 25, 242)
        dr.ellipse((c - disc_r, c - disc_r, c + disc_r, c + disc_r), fill=disc_fill, outline=(255, 255, 255, 20), width=max(1, int(0.6 * SS)))

        ring_r = (d * 0.425) * SS
        track_c = (arc_color[0], arc_color[1], arc_color[2], 26 if is_tel else 32)
        w = max(2, int(1.55 * SS))
        dr.ellipse((c - ring_r, c - ring_r, c + ring_r, c + ring_r), outline=track_c, width=w)
        if pct > 0:
            end_deg = -90 + (360.0 * max(5, pct) / 100.0)
            dr.arc((c - ring_r, c - ring_r, c + ring_r, c + ring_r), start=-90, end=end_deg, fill=arc_color, width=w)

        # Center icons (crisp solid geometric silhouettes with clean negative cutouts)
        if icon_kind == "buckme":
            dr.rectangle((c - 2.4 * SS, c - 4.4 * SS, c - 0.7 * SS, c + 3.4 * SS), fill=arc_color)
            dr.rectangle((c - 3.6 * SS, c - 4.2 * SS, c - 2.2 * SS, c - 2.8 * SS), fill=arc_color)
            dr.ellipse((c - 2.2 * SS, c - 1.5 * SS, c + 3.2 * SS, c + 3.6 * SS), fill=arc_color)
            dr.ellipse((c - 0.4 * SS, c, c + 1.8 * SS, c + 2.2 * SS), fill=disc_fill)
        elif icon_kind == "wallet":
            wc = (110, 231, 183, 255)
            dr.rounded_rectangle((c - 3.9 * SS, c - 1.7 * SS, c + 3.9 * SS, c + 3.3 * SS), radius=0.8 * SS, fill=wc)
            dr.rectangle((c - 3.4 * SS, c - 3.1 * SS, c + 3.2 * SS, c - 1.9 * SS), fill=(110, 231, 183, 215))
            dr.rounded_rectangle((c + 1.1 * SS, c - 0.1 * SS, c + 4.1 * SS, c + 1.7 * SS), radius=0.7 * SS, fill=disc_fill)
            dr.ellipse((c + 1.7 * SS, c + 0.4 * SS, c + 2.6 * SS, c + 1.3 * SS), fill=wc)
        elif icon_kind == "engine":
            dr.rounded_rectangle((c - 2.2 * SS, c - 4.4 * SS, c + 2.2 * SS, c - 3.1 * SS), radius=0.3 * SS, fill=arc_color)
            dr.rectangle((c - 0.7 * SS, c - 3.1 * SS, c + 0.7 * SS, c - 1.9 * SS), fill=arc_color)
            dr.polygon([
                (c - 3.5 * SS, c - 1.9 * SS), (c + 2.5 * SS, c - 1.9 * SS),
                (c + 3.5 * SS, c - 0.8 * SS), (c + 3.5 * SS, c + 2.3 * SS),
                (c + 2.2 * SS, c + 3.5 * SS), (c - 1.8 * SS, c + 3.5 * SS),
                (c - 3.0 * SS, c + 2.4 * SS), (c - 3.8 * SS, c + 2.4 * SS),
                (c - 3.8 * SS, c - 1.2 * SS),
            ], fill=arc_color)
            dr.rounded_rectangle((c - 5.2 * SS, c - 1.0 * SS, c - 4.1 * SS, c + 2.2 * SS), radius=0.3 * SS, fill=arc_color)
            dr.rounded_rectangle((c + 4.0 * SS, c - 0.6 * SS, c + 5.2 * SS, c + 2.0 * SS), radius=0.3 * SS, fill=arc_color)
            dr.rounded_rectangle((c - 1.5 * SS, c - 0.2 * SS, c + 1.6 * SS, c + 1.4 * SS), radius=0.3 * SS, fill=disc_fill)
        elif icon_kind == "fuel":
            dr.rounded_rectangle((c - 4.0 * SS, c - 4.4 * SS, c + 1.6 * SS, c + 4.2 * SS), radius=0.8 * SS, fill=arc_color)
            dr.rounded_rectangle((c - 2.9 * SS, c - 3.2 * SS, c + 0.5 * SS, c - 0.7 * SS), radius=0.3 * SS, fill=disc_fill)
            dr.rounded_rectangle((c - 4.6 * SS, c + 3.5 * SS, c + 2.2 * SS, c + 4.6 * SS), radius=0.3 * SS, fill=arc_color)
            dr.line([(c + 1.6 * SS, c - 2.1 * SS), (c + 3.2 * SS, c - 2.1 * SS), (c + 3.8 * SS, c - 1.3 * SS), (c + 3.8 * SS, c + 2.5 * SS), (c + 2.4 * SS, c + 2.5 * SS), (c + 2.4 * SS, c + 0.2 * SS), (c + 1.6 * SS, c + 0.2 * SS)], fill=arc_color, width=max(2, int(1.15 * SS)), joint="curve")
        elif icon_kind == "boost":
            for dy in (-1.3 * SS, 1.8 * SS):
                dr.line([(c - 3.0 * SS, c + dy + 1.3 * SS), (c, c + dy - 1.3 * SS), (c + 3.0 * SS, c + dy + 1.3 * SS)], fill=(255, 255, 255, 255), width=max(2, int(1.55 * SS)), joint="curve")

        im.resize((d, d), Image.Resampling.LANCZOS).save(out_dir / fname)
        entries.append((pct, fname))
    return entries


def make_header_card(out_dir: Path, cfg: dict) -> str:
    hc = cfg["layout"]["header_card"]
    w, h, bh = hc["w"], hc["h"], hc["band_h"]
    fname = "header_card.png"
    im = Image.new("RGBA", (w * SS, h * SS), (0, 0, 0, 0))
    dr = ImageDraw.Draw(im)

    dr.rounded_rectangle((0, 0, w * SS - 1, h * SS - 1), radius=2 * SS, fill=(24, 27, 34, 232), outline=(255, 255, 255, 28), width=SS)
    # Dark bottom strip for 3 circular gauges
    dr.rectangle((SS, (h - bh) * SS, w * SS - SS, h * SS - SS), fill=(8, 10, 14, 195))
    dr.line((SS, (h - bh) * SS, w * SS - SS, (h - bh) * SS), fill=(255, 255, 255, 22), width=SS)

    # Faint centered GTA 6 "VI" gray-white silhouette watermark
    cx = (w / 2) * SS
    wy = ((h - bh) * 0.50) * SS
    vx0 = cx - 30 * SS
    vy0 = wy - 16 * SS
    # Bold geometric "V" + "I"
    v_poly = [
        (vx0 + 4 * SS, vy0 + 2 * SS), (vx0 + 14 * SS, vy0 + 2 * SS),
        (vx0 + 22 * SS, vy0 + 21 * SS), (vx0 + 30 * SS, vy0 + 2 * SS),
        (vx0 + 40 * SS, vy0 + 2 * SS), (vx0 + 26 * SS, vy0 + 31 * SS),
        (vx0 + 18 * SS, vy0 + 31 * SS),
    ]
    i_poly = [
        (vx0 + 43 * SS, vy0 + 2 * SS), (vx0 + 55 * SS, vy0 + 2 * SS),
        (vx0 + 55 * SS, vy0 + 7 * SS), (vx0 + 52.5 * SS, vy0 + 7 * SS),
        (vx0 + 52.5 * SS, vy0 + 26 * SS), (vx0 + 55 * SS, vy0 + 26 * SS),
        (vx0 + 55 * SS, vy0 + 31 * SS), (vx0 + 43 * SS, vy0 + 31 * SS),
        (vx0 + 43 * SS, vy0 + 26 * SS), (vx0 + 45.5 * SS, vy0 + 26 * SS),
        (vx0 + 45.5 * SS, vy0 + 7 * SS), (vx0 + 43 * SS, vy0 + 7 * SS),
    ]
    vi_col = (226, 232, 240, 34)
    dr.polygon(v_poly, fill=vi_col)
    dr.polygon(i_poly, fill=vi_col)

    f1 = find_font(["segoeui.ttf", "arial.ttf"], 10 * SS)
    f2 = find_font(["segoeuib.ttf", "arialbd.ttf"], 13 * SS)
    l1 = cfg["meta"]["region_line1"]
    l2 = cfg["meta"]["region_line2"]
    b1 = dr.textbbox((0, 0), l1, font=f1)
    b2 = dr.textbbox((0, 0), l2, font=f2)
    dr.text((cx - (b1[2] - b1[0]) / 2 - b1[0], 7 * SS - b1[1]), l1, font=f1, fill=(255, 255, 255, 195))
    dr.text((cx - (b2[2] - b2[0]) / 2 - b2[0], 22 * SS - b2[1]), l2, font=f2, fill=(255, 255, 255, 255))

    im.resize((w, h), Image.Resampling.LANCZOS).save(out_dir / fname)
    return fname


def make_minimap_assets(out_dir: Path, cfg: dict) -> tuple[str, list[tuple[int, str]], str]:
    mc = cfg["layout"]["minimap"]
    w, h, rad = mc["w"], mc["h"], mc["radius"]
    sy = h / 148.0

    # 1. Base matte dark-charcoal Vice City vector street map (v8 crisp radar + sleek ocean causeway)
    base_name = "minimap_base.png"
    im = Image.new("RGBA", (w * SS, h * SS), (0, 0, 0, 0))

    # Rounded mask
    mask = Image.new("L", (w * SS, h * SS), 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, w * SS - 1, h * SS - 1), radius=rad * SS, fill=255)

    canvas = Image.new("RGBA", (w * SS, h * SS), (27, 35, 48, 255))
    cd = ImageDraw.Draw(canvas)
    # Deep water trench
    cd.polygon([(236 * SS, 0), (w * SS, 0), (w * SS, h * SS), (252 * SS, h * SS), (240 * SS, 65 * sy * SS)], fill=(20, 27, 37, 255))
    # Beachfront sand + landmass
    cd.polygon([(0, 0), (195 * SS, 0), (189 * SS, 68 * sy * SS), (187 * SS, h * SS), (0, h * SS)], fill=(53, 58, 68, 255))
    cd.polygon([(0, 0), (185 * SS, 0), (180 * SS, 68 * sy * SS), (178 * SS, h * SS), (0, h * SS)], fill=(43, 47, 55, 255))
    # Park & East pier
    cd.rounded_rectangle((148 * SS, 122 * sy * SS, 174 * SS, 142 * sy * SS), radius=3 * SS, fill=(38, 51, 47, 255))
    cd.rounded_rectangle((194 * SS, 102 * sy * SS, 238 * SS, 140 * sy * SS), radius=3 * SS, fill=(43, 47, 55, 255))
    for py in (110, 120, 130):
        cd.rectangle((236 * SS, py * sy * SS, 256 * SS, (py * sy + 3.5) * SS), fill=(43, 47, 55, 255))

    buildings = [
        (152, 22, 16, 20), (150, 48, 18, 22), (148, 76, 17, 18), (147, 100, 18, 20), (146, 126, 16, 16),
        (112, 18, 24, 16), (110, 40, 26, 20), (108, 66, 24, 18), (108, 92, 24, 22), (106, 120, 25, 22),
        (68, 16, 26, 18), (72, 40, 22, 16), (66, 62, 24, 20), (74, 90, 20, 18), (70, 114, 24, 22),
        (28, 14, 24, 16), (22, 36, 30, 18), (32, 60, 20, 16), (20, 82, 28, 20), (34, 108, 22, 18),
        (204, 108, 18, 10), (208, 124, 14, 12),
    ]
    for bx, by, bw, bh in buildings:
        cd.rounded_rectangle((bx * SS, by * sy * SS, (bx + bw) * SS, (by + bh) * sy * SS), radius=1.5 * SS, fill=(59, 64, 75, 255), outline=(71, 77, 89, 255), width=max(1, int(0.7 * SS)))

    side_streets = [[(16, 36), (186, 34)], [(12, 60), (184, 58)], [(18, 86), (182, 86)], [(14, 114), (180, 114)], [(48, 0), (44, 148)], [(98, 0), (96, 148)], [(138, 0), (136, 148)]]
    arterials = [[(178, 0), (176, 42), (173, 86), (172, 122), (170, 148)], [(142, 0), (140, 58), (139, 102), (138, 148)], [(0, 62), (102, 62)], [(0, 116), (172, 116)]]
    highways = [[(0, 32), (176, 32), (228, 46), (296, 56)]]

    def draw_paths(paths, width, col):
        for pts in paths:
            cd.line([(x * SS, y * sy * SS) for x, y in pts], fill=col, width=int(width * SS), joint="curve")

    # Pass 1: dark casing; Pass 2: clean road fills + sleek modern dual-lane causeway (zero railroad-tie crossbars)
    draw_paths(side_streets, 4.2, (25, 28, 34, 255))
    draw_paths(arterials, 6.4, (25, 28, 34, 255))
    draw_paths(highways, 8.6, (25, 28, 34, 255))
    cd.ellipse(((104 - 10) * SS, (56 * sy - 10) * SS, (104 + 10) * SS, (56 * sy + 10) * SS), outline=(25, 28, 34, 255), width=int(6.4 * SS))

    draw_paths(side_streets, 2.3, (67, 72, 84, 255))
    draw_paths(arterials, 4.3, (90, 96, 110, 255))
    draw_paths(highways, 6.6, (72, 80, 95, 255))
    draw_paths(highways, 5.0, (112, 119, 135, 255))
    cd.ellipse(((104 - 10) * SS, (56 * sy - 10) * SS, (104 + 10) * SS, (56 * sy + 10) * SS), outline=(90, 96, 110, 255), width=int(4.3 * SS))
    cd.ellipse(((104 - 6.8) * SS, (56 * sy - 6.8) * SS, (104 + 6.8) * SS, (56 * sy + 6.8) * SS), fill=(38, 51, 47, 255))
    draw_paths(highways, 0.95, (29, 34, 44, 255))

    # Orange diamond + player chevron on clean base map
    ox, oy = 66 * SS, 86 * sy * SS
    cd.polygon([(ox, oy - 5 * SS), (ox + 5 * SS, oy), (ox, oy + 5 * SS), (ox - 5 * SS, oy)], fill=hex_rgba(cfg["palette"]["blip_diamond"]), outline=(11, 13, 18, 255), width=int(1.2 * SS))

    px, py = 139 * SS, 116 * sy * SS
    cd.ellipse((px - 7 * SS, py - 7 * SS, px + 7 * SS, py + 7 * SS), fill=(12, 14, 20, 235), outline=(255, 255, 255, 255), width=int(1.5 * SS))
    cd.polygon([(px, py - 4.3 * SS), (px + 3.5 * SS, py + 3.5 * SS), (px, py + 1.6 * SS), (px - 3.5 * SS, py + 3.5 * SS)], fill=(255, 255, 255, 255))

    im.paste(canvas, (0, 0), mask)
    im.resize((w, h), Image.Resampling.LANCZOS).save(out_dir / base_name)

    # 1b. Day/Night Static Solid GPS Routes (06:00-18:59 Pink+BD; 19:00-05:59 Cyan #36F2D9 + GunShop pin; BOTH on land OUTSIDE wanted circles & red_zone)
    route_entries = []
    gps_pink = [(139, 106), (139, 62), (114, 62), (104, 46), (97, 32), (47, 32), (46, 62), (20, 62)]
    gps_cyan = [(139, 106), (139, 62), (97, 62), (96, 116), (20, 116)]
    for key_hr, r_name, is_cyan in ((0, "night_cyan", True), (6, "day_pink", False), (19, "night_cyan", True)):
        fname = f"minimap_route_{r_name}.png"
        if key_hr in (0, 6) or not (out_dir / fname).exists():
            rt = Image.new("RGBA", (w * SS, h * SS), (0, 0, 0, 0))
            rd = ImageDraw.Draw(rt)
            gps_pts = gps_cyan if is_cyan else gps_pink
            pts_scaled = [(x * SS, y * sy * SS) for x, y in gps_pts]
            dx, dy = gps_pts[-1][0] * SS, gps_pts[-1][1] * sy * SS

            # Stem fade from top edge of player chevron up to first turn
            stem = Image.new("RGBA", (w * SS, h * SS), (0, 0, 0, 0))
            sd = ImageDraw.Draw(stem)
            col = (54, 242, 217, 255) if is_cyan else hex_rgba(cfg["palette"]["gps_pink"])
            sd.line(pts_scaled[:2], fill=(0, 0, 0, 185), width=int(4.4 * SS), joint="curve")
            sd.line(pts_scaled[:2], fill=col, width=int(2.6 * SS), joint="curve")
            stem_a = stem.split()[3]
            ramp = Image.new("L", (w * SS, h * SS), 255)
            rp = ramp.load()
            y0_fade, y1_fade = int(106 * sy * SS), int(84 * sy * SS)
            for yy in range(y1_fade, min(h * SS, y0_fade + 1)):
                t = max(0.0, min(1.0, (y0_fade - yy) / max(1, y0_fade - y1_fade)))
                val = int(255 * t)
                for xx in range(int(132 * SS), int(146 * SS)):
                    rp[xx, yy] = val
            stem_a = Image.composite(stem_a, Image.new("L", (w * SS, h * SS), 0), ramp)
            stem.putalpha(stem_a)
            rt.alpha_composite(stem)

            # Solid opaque path from first turn into destination marker
            rd.line(pts_scaled[1:], fill=(0, 0, 0, 185), width=int(4.4 * SS), joint="curve")
            rd.line(pts_scaled[1:], fill=col, width=int(2.6 * SS), joint="curve")

            if is_cyan:
                rr = 11.4 * SS
                rcy = dy - 0.5 * SS
                for a0, a1 in ((18, 72), (108, 162), (198, 252), (288, 342)):
                    rd.arc((dx - rr, rcy - rr, dx + rr, rcy + rr), start=a0, end=a1, fill=(54, 242, 217, 255), width=max(2, int(1.5 * SS)))
                # GTA 6 Gun Shop ("威望军火") rounded-square pin w/ bottom pointer
                pw, ph_top, ph_bot, pr = 6.0 * SS, 6.4 * SS, 3.6 * SS, 2.2 * SS
                pin_outline = (20, 24, 32, 255)
                pin_fill = (243, 225, 220, 255)
                rd.rounded_rectangle((dx - pw, dy - ph_top, dx + pw, dy + ph_bot), radius=pr, fill=pin_fill, outline=pin_outline, width=max(2, int(1.2 * SS)))
                rd.polygon([(dx - 2.4 * SS, dy + ph_bot - 0.6 * SS), (dx + 2.4 * SS, dy + ph_bot - 0.6 * SS), (dx, dy + 7.0 * SS)], fill=pin_fill, outline=pin_outline, width=max(2, int(1.2 * SS)))
                rd.polygon([(dx - 2.0 * SS, dy + ph_bot - 1.2 * SS), (dx + 2.0 * SS, dy + ph_bot - 1.2 * SS), (dx, dy + 5.8 * SS)], fill=pin_fill)
                rd.rectangle((dx - 3.6 * SS, dy + ph_bot - 2.2 * SS, dx + 3.6 * SS, dy + ph_bot - 0.5 * SS), fill=pin_fill)

                pistol = [
                    (dx - 3.5 * SS, dy - 3.3 * SS), (dx + 3.8 * SS, dy - 3.3 * SS),
                    (dx + 3.8 * SS, dy - 1.3 * SS), (dx - 0.1 * SS, dy - 1.3 * SS),
                    (dx - 0.9 * SS, dy + 1.9 * SS), (dx - 3.2 * SS, dy + 1.9 * SS),
                    (dx - 2.0 * SS, dy - 1.3 * SS), (dx - 3.5 * SS, dy - 1.3 * SS),
                ]
                rd.polygon(pistol, fill=pin_outline)
                rd.line([(dx - 1.0 * SS, dy - 1.3 * SS), (dx - 0.4 * SS, dy), (dx + 0.8 * SS, dy), (dx + 1.1 * SS, dy - 1.3 * SS)], fill=pin_outline, width=max(1, int(0.85 * SS)))
            else:
                dr_r = 7.2 * SS
                rd.ellipse((dx - dr_r, dy - dr_r, dx + dr_r, dy + dr_r), fill=hex_rgba(cfg["palette"]["blip_bd"]), outline=(13, 15, 20, 255), width=int(1.6 * SS))
                f_bd = find_font(["segoeuib.ttf", "arialbd.ttf"], 7 * SS)
                bb = rd.textbbox((0, 0), "BD", font=f_bd)
                rd.text((dx - (bb[2] - bb[0]) / 2 - bb[0], dy - (bb[3] - bb[1]) / 2 - bb[1]), "BD", font=f_bd, fill=(11, 13, 18, 255))
            rt_clipped = Image.new("RGBA", (w * SS, h * SS), (0, 0, 0, 0))
            rt_clipped.paste(rt, (0, 0), mask)
            rt_clipped.resize((w, h), Image.Resampling.LANCZOS).save(out_dir / fname)
        route_entries.append((key_hr, fname))

    # 2. Exact 4-State GTA 6 Wanted Zone Overlays (keyed to Route 2 HR thresholds)
    overlay_entries = []
    zone_border_col = hex_rgba(cfg["palette"].get("zone_border_red", "#881318"), 255)
    for key_hr, mode_name in ((0, "clean"), (95, "blue_circles"), (120, "red_circles"), (150, "red_zone")):
        fname = f"minimap_wanted_{mode_name}.png"
        ov = Image.new("RGBA", (w * SS, h * SS), (0, 0, 0, 0))
        if mode_name != "clean":
            ov_draw = Image.new("RGBA", (w * SS, h * SS), (0, 0, 0, 0))
            od = ImageDraw.Draw(ov_draw)
            if mode_name == "blue_circles":
                cx, cy = 134 * SS, 72 * sy * SS
                r_out, r_in = 76 * SS, 43 * SS
                od.ellipse((cx - r_out, cy - r_out, cx + r_out, cy + r_out), fill=(26, 128, 242, 87))
                od.ellipse((cx - r_in, cy - r_in, cx + r_in, cy + r_in), fill=(20, 96, 224, 112))
            elif mode_name == "red_circles":
                cx, cy = 134 * SS, 72 * sy * SS
                r_out, r_in = 94 * SS, 53 * SS
                od.ellipse((cx - r_out, cy - r_out, cx + r_out, cy + r_out), fill=(220, 38, 38, 87))
                od.ellipse((cx - r_in, cy - r_in, cx + r_in, cy + r_in), fill=(185, 28, 28, 118))
            else:
                poly_pts = [(px * SS, py * sy * SS) for px, py in ((47, 32), (176, 32), (194, 39), (189, 86), (187, 134), (96, 134), (97, 116), (45, 114))]
                od.polygon(poly_pts, fill=(205, 36, 44, 77))
                od.line(poly_pts + [poly_pts[0]], fill=zone_border_col, width=max(2, int(1.8 * SS)), joint="curve")
            ov.paste(ov_draw, (0, 0), mask)
        ov.resize((w, h), Image.Resampling.LANCZOS).save(out_dir / fname)
        overlay_entries.append((key_hr, fname))

    # 3. Frame overlay (1px crisp border + weather moon circle + top-edge centered 12px black-circle N)
    frame_name = "minimap_frame.png"
    fw, fh = w, h + 6  # +6px top overhang for N badge straddling top border
    fr = Image.new("RGBA", (fw * SS, fh * SS), (0, 0, 0, 0))
    fd = ImageDraw.Draw(fr)
    y0 = 6 * SS
    fd.rounded_rectangle((0, y0, w * SS - 1, fh * SS - 1), radius=rad * SS, outline=(255, 255, 255, 76), width=SS)
    # Top-left weather moon circle (19px disc, bold ~65% crescent moon)
    fd.ellipse((8 * SS, y0 + 8 * SS, 27 * SS, y0 + 27 * SS), fill=(16, 20, 28, 218), outline=(255, 255, 255, 64), width=SS)
    mx, my = 17.5 * SS, y0 + 17.5 * SS
    mr = 5.6 * SS
    moon_im = Image.new("RGBA", (fw * SS, fh * SS), (0, 0, 0, 0))
    md = ImageDraw.Draw(moon_im)
    md.ellipse((mx - mr, my - mr, mx + mr, my + mr), fill=(226, 232, 240, 255))
    md.ellipse((mx - 1.4 * SS, my - mr - 1.8 * SS, mx + mr + 2.8 * SS, my + mr - 2.6 * SS), fill=(0, 0, 0, 0))
    fr.alpha_composite(moon_im)
    # Centered 12px black-circle N straddling top border
    nx, ny, nr = (w / 2) * SS, y0, 6 * SS
    fd.ellipse((nx - nr, ny - nr, nx + nr, ny + nr), fill=(0, 0, 0, 255), outline=(255, 255, 255, 115), width=SS)
    fn = find_font(["segoeuib.ttf", "arialbd.ttf"], 7 * SS)
    nb = fd.textbbox((0, 0), "N", font=fn)
    fd.text((nx - (nb[2] - nb[0]) / 2 - nb[0], ny - (nb[3] - nb[1]) / 2 - nb[1]), "N", font=fn, fill=(255, 255, 255, 255))
    fr.resize((fw, fh), Image.Resampling.LANCZOS).save(out_dir / frame_name)

    return base_name, route_entries, overlay_entries, frame_name


def make_week_and_date_sprites(out_dir: Path) -> list[tuple[int, str]]:
    days = ["SUN", "MON", "TUE", "WED", "THU", "FRI", "SAT"]
    f = find_font(["segoeuib.ttf", "arialbd.ttf"], 10 * SS)
    entries = []
    for idx, label in enumerate(days):
        fname = f"week_{idx}.png"
        im = Image.new("RGBA", (30 * SS, 14 * SS), (0, 0, 0, 0))
        dr = ImageDraw.Draw(im)
        dr.text((0, 1 * SS), label, font=f, fill=(255, 255, 255, 175))
        im.resize((30, 14), Image.Resampling.LANCZOS).save(out_dir / fname)
        entries.append((idx, fname))
    # Static slash/dot separator for date
    sep = Image.new("RGBA", (8 * SS, 14 * SS), (0, 0, 0, 0))
    ImageDraw.Draw(sep).text((2 * SS, 1 * SS), "/", font=f, fill=(255, 255, 255, 175))
    sep.resize((8, 14), Image.Resampling.LANCZOS).save(out_dir / "date_sep.png")
    return entries


def fmt_imagelist(entries: list[tuple[int, str]]) -> str:
    return "|".join(f"({k}):{fn}" for k, fn in entries)


def build_project(cfg: dict) -> tuple[Path, Path, Path]:
    src_dir = ROOT / "build" / "src"
    imgs = src_dir / "images"
    aod_dir = src_dir / "AOD"
    aod_imgs = aod_dir / "images"
    out_dir = ROOT / "build" / "output"
    for d in (imgs, aod_imgs, out_dir):
        d.mkdir(parents=True, exist_ok=True)

    dev = cfg["device"]
    pal = cfg["palette"]
    lay = cfg["layout"]
    src = cfg["sources"]

    # Base OLED background & preview
    Image.new("RGBA", (dev["width"], dev["height"]), hex_rgba(pal["bg"])).save(imgs / "bg.png")
    Image.new("RGBA", (dev["width"], dev["height"]), (0, 0, 0, 255)).save(aod_imgs / "bg_aod.png")

    # Vitals, Wanted stars, Heat badges
    vitals = make_vitals_sprites(imgs, cfg)
    stars = make_wanted_stars_sprites(imgs, cfg)
    heats = make_heat_badges(imgs, cfg)

    # Clock digits + date + mini map clock digits + right telemetry digits
    clk_fonts = ["bahnschrift.ttf", "segoeuib.ttf", "arialbd.ttf"]
    cash_fonts = ["impact.ttf", "bahnschrift.ttf", "ariblk.ttf"]
    map_fonts = ["segoeui.ttf", "arial.ttf"]

    clk_d = make_digit_sprites(imgs, "clk", lay["clock"]["digit_w"], lay["clock"]["digit_h"], clk_fonts, 52, (255, 255, 255, 255), variation_axes=[700, 85])
    make_colon_sprite(imgs, "clk_colon.png", lay["clock"]["colon_w"], lay["clock"]["digit_h"], clk_fonts, 48, (255, 255, 255, 255), variation_axes=[700, 85])
    sec_d = make_digit_sprites(imgs, "sec", lay["clock"]["sec_w"], lay["clock"]["sec_h"], clk_fonts, 16, (255, 255, 255, 185), variation_axes=[700, 85])
    date_d = make_digit_sprites(imgs, "dt", 8, 14, ["segoeuib.ttf", "arialbd.ttf"], 10, (255, 255, 255, 175), shadow=False)
    week_list = make_week_and_date_sprites(imgs)

    cash_d = make_digit_sprites(imgs, "cash", lay["telemetry"]["digit_w"], lay["telemetry"]["digit_h"], cash_fonts, 22, (255, 255, 255, 255))
    map_d = make_digit_sprites(imgs, "mapc", lay["minimap"]["clock_digit_w"], lay["minimap"]["clock_digit_h"], map_fonts, 11, (255, 255, 255, 240), shadow=False)
    make_colon_sprite(imgs, "mapc_colon.png", 4, lay["minimap"]["clock_digit_h"], map_fonts, 11, (255, 255, 255, 240), shadow=False, y_nudge=-0.5)

    # Arc gauges (right telemetry BuckMe/Wallet + 3 header card gauges)
    g_buck = make_arc_gauge_sprites(imgs, "buckme", lay["telemetry"]["badge_d"], hex_rgba(pal["buckme_purple"]), "buckme", lay["telemetry"]["gauge_step_pct"])
    g_wall = make_arc_gauge_sprites(imgs, "wallet", lay["telemetry"]["badge_d"], hex_rgba(pal["wallet_arc"]), "wallet", lay["telemetry"]["gauge_step_pct"])
    g_eng = make_arc_gauge_sprites(imgs, "engine", lay["header_card"]["gauge_d"], hex_rgba(pal["gauge_green"]), "engine", 10)
    g_fuel = make_arc_gauge_sprites(imgs, "fuel", lay["header_card"]["gauge_d"], hex_rgba(pal["gauge_green"]), "fuel", 10)
    g_bst = make_arc_gauge_sprites(imgs, "boost", lay["header_card"]["gauge_d"], hex_rgba(pal["gauge_sky"]), "boost", 10)

    # Header card & Minimap
    hcard_img = make_header_card(imgs, cfg)
    map_base, map_routes, map_wanted, map_frame = make_minimap_assets(imgs, cfg)

    # AOD minimal sprites (<= 8% OPR)
    aod_h_d = make_digit_sprites(aod_imgs, "aod_h", lay["aod"]["digit_w"], lay["aod"]["digit_h"], clk_fonts, 66, (255, 255, 255, 215), shadow=False, outline_only=True)
    aod_m_d = make_digit_sprites(aod_imgs, "aod_m", lay["aod"]["digit_w"], lay["aod"]["digit_h"], clk_fonts, 66, (255, 255, 255, 145), shadow=False, outline_only=True)
    bar_im = Image.new("RGBA", (56, 2), hex_rgba(pal["health_pink"], 210))
    bar_im.save(aod_imgs / "aod_bar.png")

    # Render composite visual check & 230x328 preview.png
    comp = Image.new("RGBA", (dev["width"], dev["height"]), (0, 0, 0, 255))
    vc = lay["vitals"]
    comp.alpha_composite(Image.open(imgs / "vital_health_85.png"), (vc["x"], vc["y"]))
    comp.alpha_composite(Image.open(imgs / "vital_stamina_90.png"), (vc["x"], vc["y"] + vc["badge_d"] + vc["row_gap"]))
    comp.alpha_composite(Image.open(imgs / "vital_focus_75.png"), (vc["x"], vc["y"] + 2 * (vc["badge_d"] + vc["row_gap"])))

    wc = lay["wanted"]
    stars_w = 6 * wc["star_size"] + 5 * wc["star_gap"]
    comp.alpha_composite(Image.open(imgs / "wanted_2.png"), (wc["right_x"] - stars_w, wc["y"]))
    for idx, kind in enumerate(("hanger", "witness", "car")):
        hx = wc["right_x"] - (3 - idx) * wc["heat_d"] - (2 - idx) * wc["heat_gap"]
        comp.alpha_composite(Image.open(imgs / f"heat_{kind}_1.png"), (hx, wc["heat_y"]))

    cc = lay["clock"]
    for i, d in enumerate((1, 4)):
        comp.alpha_composite(Image.open(imgs / f"clk_{d}.png"), (cc["x"] + i * cc["digit_w"], cc["y"]))
    comp.alpha_composite(Image.open(imgs / "clk_colon.png"), (cc["x"] + 2 * cc["digit_w"], cc["y"]))
    for i, d in enumerate((3, 9)):
        comp.alpha_composite(Image.open(imgs / f"clk_{d}.png"), (cc["x"] + 2 * cc["digit_w"] + cc["colon_w"] + i * cc["digit_w"], cc["y"]))
    sec_x = cc["x"] + 4 * cc["digit_w"] + cc["colon_w"] + 5
    for i, d in enumerate((5, 8)):
        comp.alpha_composite(Image.open(imgs / f"sec_{d}.png"), (sec_x + i * cc["sec_w"], cc["y"] + cc["digit_h"] - cc["sec_h"] - 2))
    comp.alpha_composite(Image.open(imgs / "week_2.png"), (cc["x"], cc["date_y"]))
    comp.alpha_composite(Image.open(imgs / "dt_1.png"), (cc["x"] + 34, cc["date_y"]))
    comp.alpha_composite(Image.open(imgs / "dt_2.png"), (cc["x"] + 42, cc["date_y"]))
    comp.alpha_composite(Image.open(imgs / "date_sep.png"), (cc["x"] + 50, cc["date_y"]))
    comp.alpha_composite(Image.open(imgs / "dt_2.png"), (cc["x"] + 58, cc["date_y"]))
    comp.alpha_composite(Image.open(imgs / "dt_9.png"), (cc["x"] + 66, cc["date_y"]))

    tc = lay["telemetry"]
    comp.alpha_composite(Image.open(imgs / "gauge_buckme_90.png"), (tc["right_x"] - tc["badge_d"], tc["row1_y"]))
    for i, d in enumerate((8, 7, 4, 0)):
        comp.alpha_composite(Image.open(imgs / f"cash_{d}.png"), (tc["right_x"] - tc["badge_d"] - tc["gap_x"] - (4 - i) * tc["digit_w"], tc["row1_y"]))
    comp.alpha_composite(Image.open(imgs / "gauge_wallet_80.png"), (tc["right_x"] - tc["badge_d"], tc["row2_y"]))
    for i, d in enumerate((1, 0, 8)):
        comp.alpha_composite(Image.open(imgs / f"cash_{d}.png"), (tc["right_x"] - tc["badge_d"] - tc["gap_x"] - (3 - i) * tc["digit_w"], tc["row2_y"]))

    hc = lay["header_card"]
    comp.alpha_composite(Image.open(imgs / hcard_img), (hc["x"], hc["y"]))
    g_start = hc["x"] + (hc["w"] - (3 * hc["gauge_d"] + 2 * hc["gauge_gap"])) // 2
    g_y = hc["y"] + (hc["h"] - hc["band_h"]) + (hc["band_h"] - hc["gauge_d"]) // 2
    comp.alpha_composite(Image.open(imgs / "gauge_engine_80.png"), (g_start, g_y))
    comp.alpha_composite(Image.open(imgs / "gauge_fuel_90.png"), (g_start + hc["gauge_d"] + hc["gauge_gap"], g_y))
    comp.alpha_composite(Image.open(imgs / "gauge_boost_80.png"), (g_start + 2 * (hc["gauge_d"] + hc["gauge_gap"]), g_y))

    mc = lay["minimap"]
    comp.alpha_composite(Image.open(imgs / map_base), (mc["x"], mc["y"]))
    comp.alpha_composite(Image.open(imgs / "minimap_route_day_pink.png"), (mc["x"], mc["y"]))
    comp.alpha_composite(Image.open(imgs / "minimap_wanted_blue_circles.png"), (mc["x"], mc["y"]))
    comp.alpha_composite(Image.open(imgs / map_frame), (mc["x"], mc["y"] - 6))
    mc_x = mc["x"] + mc["w"] - 10 - (4 * mc["clock_digit_w"] + 4)
    mc_y = mc["y"] + 8
    comp.alpha_composite(Image.open(imgs / "mapc_1.png"), (mc_x, mc_y))
    comp.alpha_composite(Image.open(imgs / "mapc_4.png"), (mc_x + mc["clock_digit_w"], mc_y))
    comp.alpha_composite(Image.open(imgs / "mapc_colon.png"), (mc_x + 2 * mc["clock_digit_w"], mc_y))
    comp.alpha_composite(Image.open(imgs / "mapc_3.png"), (mc_x + 2 * mc["clock_digit_w"] + 4, mc_y))
    comp.alpha_composite(Image.open(imgs / "mapc_9.png"), (mc_x + 3 * mc["clock_digit_w"] + 4, mc_y))

    comp.save(out_dir / "draft_composite_check.png")
    comp.resize((dev["preview_width"], dev["preview_height"]), Image.Resampling.LANCZOS).save(imgs / "preview.png")

    # Emit .fprj XML
    clk_str = "|".join(clk_d)
    sec_str = "|".join(sec_d)
    date_str = "|".join(date_d)
    cash_str = "|".join(cash_d)
    map_str = "|".join(map_d)

    widgets = [
        f'<Widget Shape="30" Name="bg" Bitmap="bg.png" X="0" Y="0" Width="{dev["width"]}" Height="{dev["height"]}" Alpha="255" Visible_Src="0" />',
        # Vitals
        f'<Widget Shape="31" Name="vital_health" BitmapList="{fmt_imagelist(vitals["health"])}" X="{vc["x"]}" Y="{vc["y"]}" Width="{vc["badge_d"] + vc["gap_x"] + vc["health_w"]}" Height="{vc["badge_d"]}" Alpha="255" Alignment="0" DefaultIndex="16" Index_Src="{src["battery_pct"]}" Spacing="0" Blanking="0" Visible_Src="0" />',
        f'<Widget Shape="31" Name="vital_stamina" BitmapList="{fmt_imagelist(vitals["stamina"])}" X="{vc["x"]}" Y="{vc["y"] + vc["badge_d"] + vc["row_gap"]}" Width="{vc["badge_d"] + vc["gap_x"] + vc["stamina_w"]}" Height="{vc["badge_d"]}" Alpha="255" Alignment="0" DefaultIndex="18" Index_Src="{src["steps_pct"]}" Spacing="0" Blanking="0" Visible_Src="0" />',
        f'<Widget Shape="31" Name="vital_focus" BitmapList="{fmt_imagelist(vitals["focus"])}" X="{vc["x"]}" Y="{vc["y"] + 2 * (vc["badge_d"] + vc["row_gap"])}" Width="{vc["badge_d"] + vc["gap_x"] + vc["focus_w"]}" Height="{vc["badge_d"]}" Alpha="255" Alignment="0" DefaultIndex="15" Index_Src="{src["calories_pct"]}" Spacing="0" Blanking="0" Visible_Src="0" />',
        # Wanted Stars + 3 Heat Badges
        f'<Widget Shape="31" Name="wanted_stars" BitmapList="{fmt_imagelist(stars)}" X="{wc["right_x"] - stars_w}" Y="{wc["y"]}" Width="{stars_w}" Height="{wc["star_size"]}" Alpha="255" Alignment="0" DefaultIndex="2" Index_Src="{src["heart_rate"]}" Spacing="0" Blanking="0" Visible_Src="0" />',
        f'<Widget Shape="31" Name="heat_hanger" BitmapList="{fmt_imagelist(heats["hanger"])}" X="{wc["right_x"] - 3 * wc["heat_d"] - 2 * wc["heat_gap"]}" Y="{wc["heat_y"]}" Width="{wc["heat_d"]}" Height="{wc["heat_d"]}" Alpha="255" Alignment="0" DefaultIndex="0" Index_Src="{src["sleep_dnd"]}" Spacing="0" Blanking="0" Visible_Src="0" />',
        f'<Widget Shape="31" Name="heat_witness" BitmapList="{fmt_imagelist(heats["witness"])}" X="{wc["right_x"] - 2 * wc["heat_d"] - wc["heat_gap"]}" Y="{wc["heat_y"]}" Width="{wc["heat_d"]}" Height="{wc["heat_d"]}" Alpha="255" Alignment="0" DefaultIndex="1" Index_Src="{src["bluetooth"]}" Spacing="0" Blanking="0" Visible_Src="0" />',
        f'<Widget Shape="31" Name="heat_car" BitmapList="{fmt_imagelist(heats["car"])}" X="{wc["right_x"] - wc["heat_d"]}" Y="{wc["heat_y"]}" Width="{wc["heat_d"]}" Height="{wc["heat_d"]}" Alpha="255" Alignment="0" DefaultIndex="0" Index_Src="{src["battery_charge"]}" Spacing="0" Blanking="0" Visible_Src="0" />',
        # Clock + Seconds + Date
        f'<Widget Shape="32" Name="clk_hour" BitmapList="{clk_str}" X="{cc["x"]}" Y="{cc["y"]}" Width="{2 * cc["digit_w"]}" Height="{cc["digit_h"]}" Alpha="255" Visible_Src="0" Digits="2" Alignment="0" Value_Src="{src["hour"]}" Spacing="0" Blanking="0" />',
        f'<Widget Shape="30" Name="clk_colon" Bitmap="clk_colon.png" X="{cc["x"] + 2 * cc["digit_w"]}" Y="{cc["y"]}" Width="{cc["colon_w"]}" Height="{cc["digit_h"]}" Alpha="255" Visible_Src="0" />',
        f'<Widget Shape="32" Name="clk_min" BitmapList="{clk_str}" X="{cc["x"] + 2 * cc["digit_w"] + cc["colon_w"]}" Y="{cc["y"]}" Width="{2 * cc["digit_w"]}" Height="{cc["digit_h"]}" Alpha="255" Visible_Src="0" Digits="2" Alignment="0" Value_Src="{src["minute"]}" Spacing="0" Blanking="0" />',
        f'<Widget Shape="32" Name="clk_sec" BitmapList="{sec_str}" X="{sec_x}" Y="{cc["y"] + cc["digit_h"] - cc["sec_h"] - 2}" Width="{2 * cc["sec_w"]}" Height="{cc["sec_h"]}" Alpha="255" Visible_Src="0" Digits="2" Alignment="0" Value_Src="{src["second"]}" Spacing="0" Blanking="0" />',
        f'<Widget Shape="31" Name="date_week" BitmapList="{fmt_imagelist(week_list)}" X="{cc["x"]}" Y="{cc["date_y"]}" Width="30" Height="14" Alpha="255" Alignment="0" DefaultIndex="2" Index_Src="{src["week"]}" Spacing="0" Blanking="0" Visible_Src="0" />',
        f'<Widget Shape="32" Name="date_month" BitmapList="{date_str}" X="{cc["x"] + 34}" Y="{cc["date_y"]}" Width="16" Height="14" Alpha="255" Visible_Src="0" Digits="2" Alignment="0" Value_Src="{src["month"]}" Spacing="0" Blanking="0" />',
        f'<Widget Shape="30" Name="date_sep" Bitmap="date_sep.png" X="{cc["x"] + 50}" Y="{cc["date_y"]}" Width="8" Height="14" Alpha="255" Visible_Src="0" />',
        f'<Widget Shape="32" Name="date_day" BitmapList="{date_str}" X="{cc["x"] + 58}" Y="{cc["date_y"]}" Width="16" Height="14" Alpha="255" Visible_Src="0" Digits="2" Alignment="0" Value_Src="{src["day"]}" Spacing="0" Blanking="0" />',
        # Right Telemetry (Steps + BuckMe ring, HR + Wallet ring)
        f'<Widget Shape="32" Name="tel_steps" BitmapList="{cash_str}" X="{tc["right_x"] - tc["badge_d"] - tc["gap_x"] - 5 * tc["digit_w"]}" Y="{tc["row1_y"]}" Width="{5 * tc["digit_w"]}" Height="{tc["digit_h"]}" Alpha="255" Visible_Src="0" Digits="5" Alignment="2" Value_Src="{src["steps"]}" Spacing="0" Blanking="1" />',
        f'<Widget Shape="31" Name="tel_buckme" BitmapList="{fmt_imagelist(g_buck)}" X="{tc["right_x"] - tc["badge_d"]}" Y="{tc["row1_y"]}" Width="{tc["badge_d"]}" Height="{tc["badge_d"]}" Alpha="255" Alignment="0" DefaultIndex="9" Index_Src="{src["steps_pct"]}" Spacing="0" Blanking="0" Visible_Src="0" />',
        f'<Widget Shape="32" Name="tel_hr" BitmapList="{cash_str}" X="{tc["right_x"] - tc["badge_d"] - tc["gap_x"] - 3 * tc["digit_w"]}" Y="{tc["row2_y"]}" Width="{3 * tc["digit_w"]}" Height="{tc["digit_h"]}" Alpha="255" Visible_Src="0" Digits="3" Alignment="2" Value_Src="{src["heart_rate"]}" Spacing="0" Blanking="1" />',
        f'<Widget Shape="31" Name="tel_wallet" BitmapList="{fmt_imagelist(g_wall)}" X="{tc["right_x"] - tc["badge_d"]}" Y="{tc["row2_y"]}" Width="{tc["badge_d"]}" Height="{tc["badge_d"]}" Alpha="255" Alignment="0" DefaultIndex="8" Index_Src="{src["battery_pct"]}" Spacing="0" Blanking="0" Visible_Src="0" />',
        # Above-Map Header Card + 3 Circular Gauges
        f'<Widget Shape="30" Name="header_card" Bitmap="{hcard_img}" X="{hc["x"]}" Y="{hc["y"]}" Width="{hc["w"]}" Height="{hc["h"]}" Alpha="255" Visible_Src="0" />',
        f'<Widget Shape="31" Name="gauge_engine" BitmapList="{fmt_imagelist(g_eng)}" X="{g_start}" Y="{g_y}" Width="{hc["gauge_d"]}" Height="{hc["gauge_d"]}" Alpha="255" Alignment="0" DefaultIndex="8" Index_Src="{src["battery_pct"]}" Spacing="0" Blanking="0" Visible_Src="0" />',
        f'<Widget Shape="31" Name="gauge_fuel" BitmapList="{fmt_imagelist(g_fuel)}" X="{g_start + hc["gauge_d"] + hc["gauge_gap"]}" Y="{g_y}" Width="{hc["gauge_d"]}" Height="{hc["gauge_d"]}" Alpha="255" Alignment="0" DefaultIndex="9" Index_Src="{src["steps_pct"]}" Spacing="0" Blanking="0" Visible_Src="0" />',
        f'<Widget Shape="31" Name="gauge_boost" BitmapList="{fmt_imagelist(g_bst)}" X="{g_start + 2 * (hc["gauge_d"] + hc["gauge_gap"])}" Y="{g_y}" Width="{hc["gauge_d"]}" Height="{hc["gauge_d"]}" Alpha="255" Alignment="0" DefaultIndex="7" Index_Src="{src["calories_pct"]}" Spacing="0" Blanking="0" Visible_Src="0" />',
        # Bottom Matte Charcoal Vice City Minimap + Day/Night Static Route + Wanted Overlay + Frame/N + Mini Clock
        f'<Widget Shape="30" Name="minimap_base" Bitmap="{map_base}" X="{mc["x"]}" Y="{mc["y"]}" Width="{mc["w"]}" Height="{mc["h"]}" Alpha="255" Visible_Src="0" />',
        f'<Widget Shape="31" Name="minimap_route" BitmapList="{fmt_imagelist(map_routes)}" X="{mc["x"]}" Y="{mc["y"]}" Width="{mc["w"]}" Height="{mc["h"]}" Alpha="255" Alignment="0" DefaultIndex="1" Index_Src="{src["hour"]}" Spacing="0" Blanking="0" Visible_Src="0" />',
        f'<Widget Shape="31" Name="minimap_wanted" BitmapList="{fmt_imagelist(map_wanted)}" X="{mc["x"]}" Y="{mc["y"]}" Width="{mc["w"]}" Height="{mc["h"]}" Alpha="255" Alignment="0" DefaultIndex="1" Index_Src="{src["heart_rate"]}" Spacing="0" Blanking="0" Visible_Src="0" />',
        f'<Widget Shape="30" Name="minimap_frame" Bitmap="{map_frame}" X="{mc["x"]}" Y="{mc["y"] - 6}" Width="{mc["w"]}" Height="{mc["h"] + 6}" Alpha="255" Visible_Src="0" />',
        f'<Widget Shape="32" Name="map_hour" BitmapList="{map_str}" X="{mc_x}" Y="{mc_y}" Width="{2 * mc["clock_digit_w"]}" Height="{mc["clock_digit_h"]}" Alpha="255" Visible_Src="0" Digits="2" Alignment="0" Value_Src="{src["hour"]}" Spacing="0" Blanking="0" />',
        f'<Widget Shape="30" Name="map_colon" Bitmap="mapc_colon.png" X="{mc_x + 2 * mc["clock_digit_w"]}" Y="{mc_y}" Width="4" Height="{mc["clock_digit_h"]}" Alpha="255" Visible_Src="0" />',
        f'<Widget Shape="32" Name="map_min" BitmapList="{map_str}" X="{mc_x + 2 * mc["clock_digit_w"] + 4}" Y="{mc_y}" Width="{2 * mc["clock_digit_w"]}" Height="{mc["clock_digit_h"]}" Alpha="255" Visible_Src="0" Digits="2" Alignment="0" Value_Src="{src["minute"]}" Spacing="0" Blanking="0" />',
    ]

    fprj_xml = f'''<?xml version="1.0" encoding="utf-8"?>
<FaceProject DeviceType="{dev["device_type"]}" Id="{cfg["meta"]["face_id"]}">
  <Screen Title="{cfg["meta"]["title"]}" Bitmap="preview.png">
    {chr(10) + "    ".join(widgets)}
  </Screen>
</FaceProject>
'''
    fprj_path = src_dir / f"{cfg['meta']['name']}.fprj"
    fprj_path.write_text(fprj_xml, encoding="utf-8")

    # AOD Project (<= 8% OPR)
    ac = lay["aod"]
    aod_h_str = "|".join(aod_h_d)
    aod_m_str = "|".join(aod_m_d)
    ax = (dev["width"] - 2 * ac["digit_w"]) // 2
    aod_widgets = [
        f'<Widget Shape="30" Name="bg_aod" Bitmap="bg_aod.png" X="0" Y="0" Width="{dev["width"]}" Height="{dev["height"]}" Alpha="255" Visible_Src="0" />',
        f'<Widget Shape="32" Name="aod_hour" BitmapList="{aod_h_str}" X="{ax}" Y="{ac["hour_y"]}" Width="{2 * ac["digit_w"]}" Height="{ac["digit_h"]}" Alpha="255" Visible_Src="0" Digits="2" Alignment="0" Value_Src="{src["hour"]}" Spacing="0" Blanking="0" />',
        f'<Widget Shape="30" Name="aod_bar" Bitmap="aod_bar.png" X="{(dev["width"] - 56) // 2}" Y="{ac["bar_y"]}" Width="56" Height="2" Alpha="255" Visible_Src="0" />',
        f'<Widget Shape="32" Name="aod_min" BitmapList="{aod_m_str}" X="{ax}" Y="{ac["min_y"]}" Width="{2 * ac["digit_w"]}" Height="{ac["digit_h"]}" Alpha="255" Visible_Src="0" Digits="2" Alignment="0" Value_Src="{src["minute"]}" Spacing="0" Blanking="0" />',
    ]
    aod_xml = f'''<?xml version="1.0" encoding="utf-8"?>
<FaceProject DeviceType="{dev["device_type"]}" Id="{cfg["meta"]["face_id"]}">
  <Screen Title="AOD" Bitmap="">
    {chr(10) + "    ".join(aod_widgets)}
  </Screen>
</FaceProject>
'''
    (aod_dir / "AOD.fprj").write_text(aod_xml, encoding="utf-8")

    bin_path, info_path = compile_fprj(fprj_path, out_dir=out_dir, out_name=f"{cfg['meta']['name']}.bin", face_id=cfg["meta"]["face_id"])
    return bin_path, info_path, out_dir / "draft_composite_check.png"


def main() -> int:
    cfg = json.loads((ROOT / "theme.json").read_text(encoding="utf-8"))
    bin_path, info_path, comp_path = build_project(cfg)
    max_b = cfg["device"]["max_bin_bytes"]
    sz = bin_path.stat().st_size
    pct = 100.0 * sz / max_b
    print(f"[OK] Compiled {bin_path.name}: {sz:,} / {max_b:,} bytes ({pct:.2f}% of ceiling)")
    print(f"[OK] Info: {info_path.read_text(encoding='utf-8', errors='replace').strip()}")
    print(f"[OK] Composite preview: {comp_path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
