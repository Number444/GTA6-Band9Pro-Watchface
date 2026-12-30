#!/usr/bin/env python3
"""
Parameter-driven asset & .fprj generator for the GTA 6 Xiaomi Smart Band 9 Pro (336x480) watchface.
Reads layout, colors, and data bindings from theme.json, generates 4x supersampled PNG sprites
into build/src/images/ and build/src/AOD/images/, emits .fprj XMLs, compiles build/output/GTA6_ViceCity_Band9Pro_v1.2.1.bin
via build_watchface.py, exports build/release/, and renders build/output/release_composite_check.png for visual inspection.
"""
from __future__ import annotations

import hashlib
import json
import math
import shutil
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


def make_digit_sprites(out_dir: Path, prefix: str, w: int, h: int, font_candidates: list[str], font_px: int, color: tuple[int, int, int, int], shadow: bool = True, outline_only: bool = False, variation_axes: list[float] | None = None, stroke_px: float = 0.0) -> list[str]:
    files = []
    font = find_font(font_candidates, font_px * SS, variation_axes=variation_axes)
    sw = max(0, int(round(stroke_px * SS)))
    for d in range(10):
        fname = f"{prefix}_{d}.png"
        im = Image.new("RGBA", (w * SS, h * SS), (0, 0, 0, 0))
        dr = ImageDraw.Draw(im)
        ch = str(d)
        bbox = dr.textbbox((0, 0), ch, font=font, stroke_width=sw)
        tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
        tx = (w * SS - tw) / 2 - bbox[0]
        ty = (h * SS - th) / 2 - bbox[1]
        if shadow and not outline_only:
            dr.text((tx, ty + 2 * SS), ch, font=font, fill=(0, 0, 0, 230), stroke_width=sw, stroke_fill=(0, 0, 0, 230))
        if outline_only:
            dr.text((tx, ty), ch, font=font, fill=(0, 0, 0, 0), stroke_width=max(2, int(1.4 * SS)), stroke_fill=color)
        else:
            dr.text((tx, ty), ch, font=font, fill=color, stroke_width=sw, stroke_fill=color)
        im.resize((w, h), Image.Resampling.LANCZOS).save(out_dir / fname)
        files.append(fname)
    return files


def make_colon_sprite(out_dir: Path, fname: str, w: int, h: int, font_candidates: list[str], font_px: int, color: tuple[int, int, int, int], shadow: bool = True, y_nudge: float = -2.0, variation_axes: list[float] | None = None, stroke_px: float = 0.0) -> None:
    font = find_font(font_candidates, font_px * SS, variation_axes=variation_axes)
    sw = max(0, int(round(stroke_px * SS)))
    im = Image.new("RGBA", (w * SS, h * SS), (0, 0, 0, 0))
    dr = ImageDraw.Draw(im)
    bbox = dr.textbbox((0, 0), ":", font=font, stroke_width=sw)
    tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
    tx = (w * SS - tw) / 2 - bbox[0]
    ty = (h * SS - th) / 2 - bbox[1] + y_nudge * SS
    if shadow:
        dr.text((tx, ty + 2 * SS), ":", font=font, fill=(0, 0, 0, 230), stroke_width=sw, stroke_fill=(0, 0, 0, 230))
    dr.text((tx, ty), ":", font=font, fill=color, stroke_width=sw, stroke_fill=color)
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
            ic_s = bd / 16.0
            if kind == "health":
                draw_heart(dr, cx, cy + 0.4 * ic_s * SS, 4.4 * ic_s * SS, icon_c)
            elif kind == "stamina":
                draw_bolt(dr, cx, cy, 4.8 * ic_s * SS, icon_c)
            else:
                draw_eye(dr, cx, cy, 4.8 * ic_s * SS, icon_c)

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
        dim_outline = (118, 130, 150, 175)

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
            hs = d / 16.0

            if kind == "hanger":
                dr.arc((c - 1.5 * hs * SS, c - 4.2 * hs * SS, c + 1.5 * hs * SS, c - 1.2 * hs * SS), 160, 40, fill=fg, width=max(2, int(1.3 * hs * SS)))
                dr.polygon([(c, c - 1.0 * hs * SS), (c - 4.8 * hs * SS, c + 2.8 * hs * SS), (c + 4.8 * hs * SS, c + 2.8 * hs * SS)], outline=fg, width=max(2, int(1.3 * hs * SS)))
            elif kind == "witness":
                dr.ellipse((c - 2.1 * hs * SS, c - 4.4 * hs * SS, c + 2.1 * hs * SS, c - 0.2 * hs * SS), fill=fg)
                dr.chord((c - 4.3 * hs * SS, c + 0.5 * hs * SS, c + 4.3 * hs * SS, c + 6.5 * hs * SS), 180, 360, fill=fg)
            else:
                # Front-view sedan
                dr.rounded_rectangle((c - 4.6 * hs * SS, c - 1.4 * hs * SS, c + 4.6 * hs * SS, c + 3.2 * hs * SS), radius=1.2 * hs * SS, fill=fg)
                dr.polygon([(c - 3.6 * hs * SS, c - 1.2 * hs * SS), (c - 2.4 * hs * SS, c - 3.8 * hs * SS), (c + 2.4 * hs * SS, c - 3.8 * hs * SS), (c + 3.6 * hs * SS, c - 1.2 * hs * SS)], fill=fg)
                dr.polygon([(c - 2.8 * hs * SS, c - 1.3 * hs * SS), (c - 1.9 * hs * SS, c - 3.0 * hs * SS), (c + 1.9 * hs * SS, c - 3.0 * hs * SS), (c + 2.8 * hs * SS, c - 1.3 * hs * SS)], fill=cut)
                dr.rectangle((c - 3.8 * hs * SS, c - 0.1 * hs * SS, c - 2.2 * hs * SS, c + 1.0 * hs * SS), fill=cut)
                dr.rectangle((c + 2.2 * hs * SS, c - 0.1 * hs * SS, c + 3.8 * hs * SS, c + 1.0 * hs * SS), fill=cut)
                dr.rectangle((c - 1.5 * hs * SS, c + 0.3 * hs * SS, c + 1.5 * hs * SS, c + 1.1 * hs * SS), fill=cut)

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
        track_c = (arc_color[0], arc_color[1], arc_color[2], 38 if is_tel else 44)
        w = max(2, int(2.35 * SS))
        dr.ellipse((c - ring_r, c - ring_r, c + ring_r, c + ring_r), outline=track_c, width=w)
        if pct > 0:
            end_deg = -90 + (360.0 * max(5, pct) / 100.0)
            dr.arc((c - ring_r, c - ring_r, c + ring_r, c + ring_r), start=-90, end=end_deg, fill=arc_color, width=w)

        # Center icons (proportionally scaled to gauge diameter for crisp 1.74" readability)
        ts = d / 24.0
        gs = d / 21.0
        if icon_kind == "buckme":
            dr.rectangle((c - 2.4 * ts * SS, c - 4.4 * ts * SS, c - 0.7 * ts * SS, c + 3.4 * ts * SS), fill=arc_color)
            dr.rectangle((c - 3.6 * ts * SS, c - 4.2 * ts * SS, c - 2.2 * ts * SS, c - 2.8 * ts * SS), fill=arc_color)
            dr.ellipse((c - 2.2 * ts * SS, c - 1.5 * ts * SS, c + 3.2 * ts * SS, c + 3.6 * ts * SS), fill=arc_color)
            dr.ellipse((c - 0.4 * ts * SS, c, c + 1.8 * ts * SS, c + 2.2 * ts * SS), fill=disc_fill)
        elif icon_kind == "wallet":
            wc = (110, 231, 183, 255)
            dr.rounded_rectangle((c - 3.9 * ts * SS, c - 1.7 * ts * SS, c + 3.9 * ts * SS, c + 3.3 * ts * SS), radius=0.8 * ts * SS, fill=wc)
            dr.rectangle((c - 3.4 * ts * SS, c - 3.1 * ts * SS, c + 3.2 * ts * SS, c - 1.9 * ts * SS), fill=(110, 231, 183, 215))
            dr.rounded_rectangle((c + 1.1 * ts * SS, c - 0.1 * ts * SS, c + 4.1 * ts * SS, c + 1.7 * ts * SS), radius=0.7 * ts * SS, fill=disc_fill)
            dr.ellipse((c + 1.7 * ts * SS, c + 0.4 * ts * SS, c + 2.6 * ts * SS, c + 1.3 * ts * SS), fill=wc)
        elif icon_kind == "engine":
            dr.rounded_rectangle((c - 2.2 * gs * SS, c - 4.4 * gs * SS, c + 2.2 * gs * SS, c - 3.1 * gs * SS), radius=0.3 * gs * SS, fill=arc_color)
            dr.rectangle((c - 0.7 * gs * SS, c - 3.1 * gs * SS, c + 0.7 * gs * SS, c - 1.9 * gs * SS), fill=arc_color)
            dr.polygon([
                (c - 3.5 * gs * SS, c - 1.9 * gs * SS), (c + 2.5 * gs * SS, c - 1.9 * gs * SS),
                (c + 3.5 * gs * SS, c - 0.8 * gs * SS), (c + 3.5 * gs * SS, c + 2.3 * gs * SS),
                (c + 2.2 * gs * SS, c + 3.5 * gs * SS), (c - 1.8 * gs * SS, c + 3.5 * gs * SS),
                (c - 3.0 * gs * SS, c + 2.4 * gs * SS), (c - 3.8 * gs * SS, c + 2.4 * gs * SS),
                (c - 3.8 * gs * SS, c - 1.2 * gs * SS),
            ], fill=arc_color)
            dr.rounded_rectangle((c - 5.2 * gs * SS, c - 1.0 * gs * SS, c - 4.1 * gs * SS, c + 2.2 * gs * SS), radius=0.3 * gs * SS, fill=arc_color)
            dr.rounded_rectangle((c + 4.0 * gs * SS, c - 0.6 * gs * SS, c + 5.2 * gs * SS, c + 2.0 * gs * SS), radius=0.3 * gs * SS, fill=arc_color)
            dr.rounded_rectangle((c - 1.5 * gs * SS, c - 0.2 * gs * SS, c + 1.6 * gs * SS, c + 1.4 * gs * SS), radius=0.3 * gs * SS, fill=disc_fill)
        elif icon_kind == "fuel":
            dr.rounded_rectangle((c - 4.0 * gs * SS, c - 4.4 * gs * SS, c + 1.6 * gs * SS, c + 4.2 * gs * SS), radius=0.8 * gs * SS, fill=arc_color)
            dr.rounded_rectangle((c - 2.9 * gs * SS, c - 3.2 * gs * SS, c + 0.5 * gs * SS, c - 0.7 * gs * SS), radius=0.3 * gs * SS, fill=disc_fill)
            dr.rounded_rectangle((c - 4.6 * gs * SS, c + 3.5 * gs * SS, c + 2.2 * gs * SS, c + 4.6 * gs * SS), radius=0.3 * gs * SS, fill=arc_color)
            dr.line([(c + 1.6 * gs * SS, c - 2.1 * gs * SS), (c + 3.2 * gs * SS, c - 2.1 * gs * SS), (c + 3.8 * gs * SS, c - 1.3 * gs * SS), (c + 3.8 * gs * SS, c + 2.5 * gs * SS), (c + 2.4 * gs * SS, c + 2.5 * gs * SS), (c + 2.4 * gs * SS, c + 0.2 * gs * SS), (c + 1.6 * gs * SS, c + 0.2 * gs * SS)], fill=arc_color, width=max(2, int(1.15 * gs * SS)), joint="curve")
        elif icon_kind == "boost":
            for dy in (-1.3 * gs * SS, 1.8 * gs * SS):
                dr.line([(c - 3.0 * gs * SS, c + dy + 1.3 * gs * SS), (c, c + dy - 1.3 * gs * SS), (c + 3.0 * gs * SS, c + dy + 1.3 * gs * SS)], fill=(255, 255, 255, 255), width=max(2, int(1.55 * gs * SS)), joint="curve")

        im.resize((d, d), Image.Resampling.LANCZOS).save(out_dir / fname)
        entries.append((pct, fname))
    return entries


def make_header_card(out_dir: Path, cfg: dict) -> str:
    hc = cfg["layout"]["header_card"]
    w, h, bh = hc["w"], hc["h"], hc["band_h"]
    fname = "header_card.png"
    im = Image.new("RGBA", (w * SS, h * SS), (0, 0, 0, 0))
    dr = ImageDraw.Draw(im)

    # Top title band: darker charcoal; bottom gauge strip: lighter slate (matches real GTA 6 HUD)
    dr.rounded_rectangle((0, 0, w * SS - 1, h * SS - 1), radius=2 * SS, fill=(15, 18, 24, 240), outline=(255, 255, 255, 32), width=SS)
    # Lighter slate bottom strip for 3 circular gauges
    dr.rectangle((SS, (h - bh) * SS, w * SS - SS, h * SS - SS), fill=(48, 53, 63, 240))
    dr.line((SS, (h - bh) * SS, w * SS - SS, (h - bh) * SS), fill=(255, 255, 255, 32), width=SS)

    # Faint centered GTA 6 "VI" gray-white silhouette watermark (boosted subtly for physical AMOLED readability)
    cx = (w / 2) * SS
    wy = ((h - bh) * 0.50) * SS
    vs = 1.24
    vx0 = cx - 30 * vs * SS
    vy0 = wy - 16 * vs * SS
    # Bold geometric "V" + "I"
    v_poly = [
        (vx0 + 4 * vs * SS, vy0 + 2 * vs * SS), (vx0 + 14 * vs * SS, vy0 + 2 * vs * SS),
        (vx0 + 22 * vs * SS, vy0 + 21 * vs * SS), (vx0 + 30 * vs * SS, vy0 + 2 * vs * SS),
        (vx0 + 40 * vs * SS, vy0 + 2 * vs * SS), (vx0 + 26 * vs * SS, vy0 + 31 * vs * SS),
        (vx0 + 18 * vs * SS, vy0 + 31 * vs * SS),
    ]
    i_poly = [
        (vx0 + 43 * vs * SS, vy0 + 2 * vs * SS), (vx0 + 55 * vs * SS, vy0 + 2 * vs * SS),
        (vx0 + 55 * vs * SS, vy0 + 7 * vs * SS), (vx0 + 52.5 * vs * SS, vy0 + 7 * vs * SS),
        (vx0 + 52.5 * vs * SS, vy0 + 26 * vs * SS), (vx0 + 55 * vs * SS, vy0 + 26 * vs * SS),
        (vx0 + 55 * vs * SS, vy0 + 31 * vs * SS), (vx0 + 43 * vs * SS, vy0 + 31 * vs * SS),
        (vx0 + 43 * vs * SS, vy0 + 26 * vs * SS), (vx0 + 45.5 * vs * SS, vy0 + 26 * vs * SS),
        (vx0 + 45.5 * vs * SS, vy0 + 7 * vs * SS), (vx0 + 43 * vs * SS, vy0 + 7 * vs * SS),
    ]
    vi_col = (226, 232, 240, 78)
    dr.polygon(v_poly, fill=vi_col)
    dr.polygon(i_poly, fill=vi_col)

    def draw_tracked_centered(text: str, font_obj, y_top: float, fill_col, tracking_px: float) -> None:
        widths = [dr.textbbox((0, 0), ch, font=font_obj)[2] - dr.textbbox((0, 0), ch, font=font_obj)[0] for ch in text]
        advances = [dr.textlength(ch, font=font_obj) for ch in text]
        total_w = sum(advances) + tracking_px * max(0, len(text) - 1)
        x_cur = cx - total_w / 2.0
        bb_ref = dr.textbbox((0, 0), text, font=font_obj)
        ty = y_top - bb_ref[1]
        for idx_c, ch in enumerate(text):
            dr.text((x_cur, ty), ch, font=font_obj, fill=fill_col)
            x_cur += advances[idx_c] + tracking_px

    f1 = find_font(["seguisb.ttf", "segoeuib.ttf", "arialbd.ttf"], int(13.5 * SS))
    f2 = find_font(["segoeuib.ttf", "arialbd.ttf"], int(16.5 * SS))
    l1 = cfg["meta"]["region_line1"]
    l2 = cfg["meta"]["region_line2"]
    b1 = dr.textbbox((0, 0), l1, font=f1)
    b2 = dr.textbbox((0, 0), l2, font=f2)
    h1 = b1[3] - b1[1]
    h2 = b2[3] - b2[1]
    line_gap = 6.5 * SS
    top_band_h = (h - bh) * SS
    start_y = (top_band_h - (h1 + line_gap + h2)) / 2
    draw_tracked_centered(l1, f1, start_y, (255, 255, 255, 212), tracking_px=0.55 * SS)
    draw_tracked_centered(l2, f2, start_y + h1 + line_gap, (255, 255, 255, 255), tracking_px=0.45 * SS)

    im.resize((w, h), Image.Resampling.LANCZOS).save(out_dir / fname)
    return fname


def make_minimap_assets(out_dir: Path, cfg: dict) -> tuple[str, list[tuple[int, str]], str]:
    mc = cfg["layout"]["minimap"]
    w, h, rad = mc["w"], mc["h"], mc["radius"]
    wd = mc.get("weather_d", 24)
    nd = mc.get("n_d", 18)
    sx = w / 296.0
    sy = h / 148.0
    icon_s = 1.25  # +25% wrist-readable scale for markers, chevron, strokes

    # 1. Base matte dark-charcoal Vice City vector street map (v1.1 wrist-readable + concentric R=18px + sleek causeway)
    base_name = "minimap_base.png"
    im = Image.new("RGBA", (w * SS, h * SS), (0, 0, 0, 0))

    # Rounded mask
    mask = Image.new("L", (w * SS, h * SS), 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, w * SS - 1, h * SS - 1), radius=rad * SS, fill=255)

    canvas = Image.new("RGBA", (w * SS, h * SS), (27, 35, 48, 255))
    cd = ImageDraw.Draw(canvas)
    # Deep water trench
    cd.polygon([(236 * sx * SS, 0), (w * SS, 0), (w * SS, h * SS), (252 * sx * SS, h * SS), (240 * sx * SS, 65 * sy * SS)], fill=(20, 27, 37, 255))
    # Beachfront sand + landmass
    cd.polygon([(0, 0), (195 * sx * SS, 0), (189 * sx * SS, 68 * sy * SS), (187 * sx * SS, h * SS), (0, h * SS)], fill=(53, 58, 68, 255))
    cd.polygon([(0, 0), (185 * sx * SS, 0), (180 * sx * SS, 68 * sy * SS), (178 * sx * SS, h * SS), (0, h * SS)], fill=(43, 47, 55, 255))
    # Park & East pier
    cd.rounded_rectangle((148 * sx * SS, 122 * sy * SS, 174 * sx * SS, 142 * sy * SS), radius=3 * SS, fill=(38, 51, 47, 255))
    cd.rounded_rectangle((194 * sx * SS, 102 * sy * SS, 238 * sx * SS, 140 * sy * SS), radius=3 * SS, fill=(43, 47, 55, 255))
    for py in (110, 120, 130):
        cd.rectangle((236 * sx * SS, py * sy * SS, 256 * sx * SS, (py * sy + 4.0) * SS), fill=(43, 47, 55, 255))

    buildings = [
        (152, 22, 16, 20), (150, 48, 18, 22), (148, 76, 17, 18), (147, 100, 18, 20), (146, 126, 16, 16),
        (112, 18, 24, 16), (110, 40, 26, 20), (108, 66, 24, 18), (108, 92, 24, 22), (106, 120, 25, 22),
        (68, 16, 26, 18), (72, 40, 22, 16), (66, 62, 24, 20), (74, 90, 20, 18), (70, 114, 24, 22),
        (28, 14, 24, 16), (22, 36, 30, 18), (32, 60, 20, 16), (20, 82, 28, 20), (34, 108, 22, 18),
        (204, 108, 18, 10), (208, 124, 14, 12),
    ]
    for bx, by, bw, bh in buildings:
        cd.rounded_rectangle((bx * sx * SS, by * sy * SS, (bx + bw) * sx * SS, (by + bh) * sy * SS), radius=1.8 * SS, fill=(59, 64, 75, 255), outline=(71, 77, 89, 255), width=max(1, int(0.8 * SS)))

    side_streets = [[(16, 36), (186, 34)], [(12, 60), (184, 58)], [(18, 86), (182, 86)], [(14, 114), (180, 114)], [(48, 0), (44, 148)], [(98, 0), (96, 148)], [(138, 0), (136, 148)]]
    arterials = [[(178, 0), (176, 42), (173, 86), (172, 122), (170, 148)], [(142, 0), (140, 58), (139, 102), (138, 148)], [(0, 62), (102, 62)], [(0, 116), (172, 116)]]
    highways = [[(0, 32), (176, 32), (228, 46), (296, 56)]]

    def draw_paths(paths, width, col):
        for pts in paths:
            cd.line([(x * sx * SS, y * sy * SS) for x, y in pts], fill=col, width=int(width * SS), joint="curve")

    # Pass 1: dark casing; Pass 2: clean road fills + sleek modern dual-lane causeway (zero railroad-tie crossbars)
    draw_paths(side_streets, 4.9, (25, 28, 34, 255))
    draw_paths(arterials, 7.5, (25, 28, 34, 255))
    draw_paths(highways, 10.0, (25, 28, 34, 255))
    cd.ellipse(((104 * sx - 11.5) * SS, (56 * sy - 11.5) * SS, (104 * sx + 11.5) * SS, (56 * sy + 11.5) * SS), outline=(25, 28, 34, 255), width=int(7.5 * SS))

    draw_paths(side_streets, 2.8, (67, 72, 84, 255))
    draw_paths(arterials, 5.1, (90, 96, 110, 255))
    draw_paths(highways, 7.8, (72, 80, 95, 255))
    draw_paths(highways, 6.0, (112, 119, 135, 255))
    cd.ellipse(((104 * sx - 11.5) * SS, (56 * sy - 11.5) * SS, (104 * sx + 11.5) * SS, (56 * sy + 11.5) * SS), outline=(90, 96, 110, 255), width=int(5.1 * SS))
    cd.ellipse(((104 * sx - 7.8) * SS, (56 * sy - 7.8) * SS, (104 * sx + 7.8) * SS, (56 * sy + 7.8) * SS), fill=(38, 51, 47, 255))
    draw_paths(highways, 1.15, (29, 34, 44, 255))

    # Orange diamond + player chevron (+25% enlarged)
    ox, oy = 66 * sx * SS, 86 * sy * SS
    ds = 6.4 * SS
    cd.polygon([(ox, oy - ds), (ox + ds, oy), (ox, oy + ds), (ox - ds, oy)], fill=hex_rgba(cfg["palette"]["blip_diamond"]), outline=(11, 13, 18, 255), width=int(1.5 * SS))

    px, py = 139 * sx * SS, 116 * sy * SS
    pr_c = 8.8 * SS
    cd.ellipse((px - pr_c, py - pr_c, px + pr_c, py + pr_c), fill=(12, 14, 20, 235), outline=(255, 255, 255, 255), width=int(1.8 * SS))
    cd.polygon([(px, py - 5.4 * SS), (px + 4.4 * SS, py + 4.4 * SS), (px, py + 2.0 * SS), (px - 4.4 * SS, py + 4.4 * SS)], fill=(255, 255, 255, 255))

    im.paste(canvas, (0, 0), mask)
    # Bake crisp 1px rounded border + top-left 24px weather circle directly onto minimap_base
    bd_im = Image.new("RGBA", (w * SS, h * SS), (0, 0, 0, 0))
    bd_d = ImageDraw.Draw(bd_im)
    bd_d.rounded_rectangle((0, 0, w * SS - 1, h * SS - 1), radius=rad * SS, outline=(255, 255, 255, 76), width=SS)
    bd_d.ellipse((9 * SS, 9 * SS, (9 + wd) * SS, (9 + wd) * SS), fill=(16, 20, 28, 218), outline=(255, 255, 255, 64), width=SS)
    im.alpha_composite(bd_im)
    im.resize((w, h), Image.Resampling.LANCZOS).quantize(colors=128, method=Image.Quantize.FASTOCTREE, dither=Image.Dither.NONE).convert("RGBA").save(out_dir / base_name)

    # 1b. Day/Night Static Solid GPS Routes (+25% thicker route strokes & enlarged GunShop/BD badges)
    # Roundabout center is (104*sx, 56*sy) with road centerline radius 11.5px; sample true circular arcs
    # so neither day nor night GPS routes cut through the inner green island.
    def roundabout_arc_map(deg_start: float, deg_end: float, steps: int) -> list[tuple[float, float]]:
        rcx, rcy, r_px = 104.0 * sx, 56.0 * sy, 11.5
        pts = []
        for i in range(steps + 1):
            ang = math.radians(deg_start + (deg_end - deg_start) * (i / steps))
            pts.append(((rcx + r_px * math.cos(ang)) / sx, (rcy + r_px * math.sin(ang)) / sy))
        return pts

    route_entries = []
    gps_pink = [(139, 106), (139, 58.5)] + roundabout_arc_map(13.1, -127.9, 16) + [(97.5, 32), (47, 32), (46, 62), (20, 62)]
    gps_cyan = [(139, 106), (139, 58.5)] + roundabout_arc_map(13.1, -230.2, 26) + [(96.4, 116), (20, 116)]
    for key_hr, r_name, is_cyan in ((0, "night_cyan", True), (6, "day_pink", False), (19, "night_cyan", True)):
        fname = f"minimap_route_{r_name}.png"
        if key_hr in (0, 6) or not (out_dir / fname).exists():
            rt = Image.new("RGBA", (w * SS, h * SS), (0, 0, 0, 0))
            rd = ImageDraw.Draw(rt)
            gps_pts = gps_cyan if is_cyan else gps_pink
            pts_scaled = [(x * sx * SS, y * sy * SS) for x, y in gps_pts]
            dx, dy = gps_pts[-1][0] * sx * SS, gps_pts[-1][1] * sy * SS

            # Stem fade from top edge of player chevron up to first turn
            stem = Image.new("RGBA", (w * SS, h * SS), (0, 0, 0, 0))
            sd = ImageDraw.Draw(stem)
            col = (54, 242, 217, 255) if is_cyan else hex_rgba(cfg["palette"]["gps_pink"])
            sd.line(pts_scaled[:2], fill=(0, 0, 0, 185), width=int(5.4 * SS), joint="curve")
            sd.line(pts_scaled[:2], fill=col, width=int(3.2 * SS), joint="curve")
            stem_a = stem.split()[3]
            ramp = Image.new("L", (w * SS, h * SS), 255)
            rp = ramp.load()
            y0_fade, y1_fade = int(106 * sy * SS), int(94 * sy * SS)
            for yy in range(y1_fade, min(h * SS, y0_fade + 1)):
                t = max(0.0, min(1.0, (y0_fade - yy) / max(1, y0_fade - y1_fade)))
                val = int(255 * t)
                for xx in range(int((139 * sx - 8) * SS), int((139 * sx + 8) * SS)):
                    if 0 <= xx < w * SS:
                        rp[xx, yy] = val
            stem_a = Image.composite(stem_a, Image.new("L", (w * SS, h * SS), 0), ramp)
            stem.putalpha(stem_a)
            rt.alpha_composite(stem)

            # Solid opaque path from first turn into destination marker
            rd.line(pts_scaled[1:], fill=(0, 0, 0, 185), width=int(5.4 * SS), joint="curve")
            rd.line(pts_scaled[1:], fill=col, width=int(3.2 * SS), joint="curve")

            if is_cyan:
                rr = 14.2 * SS
                rcy = dy - 0.6 * SS
                for a0, a1 in ((18, 72), (108, 162), (198, 252), (288, 342)):
                    rd.arc((dx - rr, rcy - rr, dx + rr, rcy + rr), start=a0, end=a1, fill=(54, 242, 217, 255), width=max(2, int(1.9 * SS)))
                # GTA 6 Gun Shop ("威望军火") rounded-square pin w/ bottom pointer (+25%)
                pw, ph_top, ph_bot, pr = 7.5 * SS, 8.0 * SS, 4.5 * SS, 2.7 * SS
                pin_outline = (20, 24, 32, 255)
                pin_fill = (243, 225, 220, 255)
                rd.rounded_rectangle((dx - pw, dy - ph_top, dx + pw, dy + ph_bot), radius=pr, fill=pin_fill, outline=pin_outline, width=max(2, int(1.5 * SS)))
                rd.polygon([(dx - 3.0 * SS, dy + ph_bot - 0.7 * SS), (dx + 3.0 * SS, dy + ph_bot - 0.7 * SS), (dx, dy + 8.7 * SS)], fill=pin_fill, outline=pin_outline, width=max(2, int(1.5 * SS)))
                rd.polygon([(dx - 2.5 * SS, dy + ph_bot - 1.5 * SS), (dx + 2.5 * SS, dy + ph_bot - 1.5 * SS), (dx, dy + 7.2 * SS)], fill=pin_fill)
                rd.rectangle((dx - 4.4 * SS, dy + ph_bot - 2.6 * SS, dx + 4.4 * SS, dy + ph_bot - 0.6 * SS), fill=pin_fill)

                pistol = [
                    (dx - 4.4 * SS, dy - 4.1 * SS), (dx + 4.7 * SS, dy - 4.1 * SS),
                    (dx + 4.7 * SS, dy - 1.6 * SS), (dx - 0.1 * SS, dy - 1.6 * SS),
                    (dx - 1.1 * SS, dy + 2.4 * SS), (dx - 4.0 * SS, dy + 2.4 * SS),
                    (dx - 2.5 * SS, dy - 1.6 * SS), (dx - 4.4 * SS, dy - 1.6 * SS),
                ]
                rd.polygon(pistol, fill=pin_outline)
                rd.line([(dx - 1.2 * SS, dy - 1.6 * SS), (dx - 0.5 * SS, dy), (dx + 1.0 * SS, dy), (dx + 1.4 * SS, dy - 1.6 * SS)], fill=pin_outline, width=max(1, int(1.05 * SS)))
            else:
                dr_r = 9.0 * SS
                rd.ellipse((dx - dr_r, dy - dr_r, dx + dr_r, dy + dr_r), fill=hex_rgba(cfg["palette"]["blip_bd"]), outline=(13, 15, 20, 255), width=int(1.9 * SS))
                f_bd = find_font(["segoeuib.ttf", "arialbd.ttf"], int(8.8 * SS))
                bb = rd.textbbox((0, 0), "BD", font=f_bd)
                rd.text((dx - (bb[2] - bb[0]) / 2 - bb[0], dy - (bb[3] - bb[1]) / 2 - bb[1]), "BD", font=f_bd, fill=(11, 13, 18, 255))
            rt_clipped = Image.new("RGBA", (w * SS, h * SS), (0, 0, 0, 0))
            rt_clipped.paste(rt, (0, 0), mask)
            rt_clipped.resize((w, h), Image.Resampling.LANCZOS).quantize(colors=64, method=Image.Quantize.FASTOCTREE, dither=Image.Dither.NONE).convert("RGBA").save(out_dir / fname)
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
                cx, cy = 134 * sx * SS, 72 * sy * SS
                r_out, r_in = 76 * sx * SS, 43 * sx * SS
                od.ellipse((cx - r_out, cy - r_out, cx + r_out, cy + r_out), fill=(28, 134, 248, 118))
                od.ellipse((cx - r_in, cy - r_in, cx + r_in, cy + r_in), fill=(20, 96, 232, 152))
            elif mode_name == "red_circles":
                cx, cy = 134 * sx * SS, 72 * sy * SS
                r_out, r_in = 94 * sx * SS, 53 * sx * SS
                od.ellipse((cx - r_out, cy - r_out, cx + r_out, cy + r_out), fill=(226, 42, 42, 114))
                od.ellipse((cx - r_in, cy - r_in, cx + r_in, cy + r_in), fill=(190, 26, 26, 150))
            else:
                poly_pts = [(px * sx * SS, py * sy * SS) for px, py in ((47, 32), (176, 32), (194, 39), (189, 86), (187, 134), (96, 134), (97, 116), (45, 114))]
                od.polygon(poly_pts, fill=(205, 36, 44, 88))
                od.line(poly_pts + [poly_pts[0]], fill=zone_border_col, width=max(2, int(2.1 * SS)), joint="curve")
            ov.paste(ov_draw, (0, 0), mask)
            ov_bd = Image.new("RGBA", (w * SS, h * SS), (0, 0, 0, 0))
            ImageDraw.Draw(ov_bd).rounded_rectangle((0, 0, w * SS - 1, h * SS - 1), radius=rad * SS, outline=(255, 255, 255, 76), width=SS)
            ov.alpha_composite(ov_bd)
        ov.resize((w, h), Image.Resampling.LANCZOS).quantize(colors=64, method=Image.Quantize.FASTOCTREE, dither=Image.Dither.NONE).convert("RGBA").save(out_dir / fname)
        overlay_entries.append((key_hr, fname))

    # 3. Compact 18x18 "N" compass badge straddling TOP border (saves 180KB vs full 316x147 frame overlay)
    frame_name = "minimap_n.png"
    fr = Image.new("RGBA", (nd * SS, nd * SS), (0, 0, 0, 0))
    fd = ImageDraw.Draw(fr)
    nc = (nd / 2) * SS
    nr = nc - 0.5 * SS
    fd.ellipse((nc - nr, nc - nr, nc + nr, nc + nr), fill=(0, 0, 0, 255), outline=(255, 255, 255, 130), width=max(2, int(1.2 * SS)))
    fn = find_font(["segoeuib.ttf", "arialbd.ttf"], int(10 * SS))
    nb = fd.textbbox((0, 0), "N", font=fn)
    fd.text((nc - (nb[2] - nb[0]) / 2 - nb[0], nc - (nb[3] - nb[1]) / 2 - nb[1]), "N", font=fn, fill=(255, 255, 255, 255))
    fr.resize((nd, nd), Image.Resampling.LANCZOS).save(out_dir / frame_name)

    # 4. Day/Night Weather Icons (24x24px)
    moon_sp = Image.new("RGBA", (wd * SS, wd * SS), (0, 0, 0, 0))
    ms = ImageDraw.Draw(moon_sp)
    mcx = mcy = (wd / 2) * SS
    mr = 7.0 * SS
    ms.ellipse((mcx - mr, mcy - mr, mcx + mr, mcy + mr), fill=(226, 232, 240, 255))
    ms.ellipse((mcx - 1.8 * SS, mcy - mr - 2.2 * SS, mcx + mr + 3.4 * SS, mcy + mr - 3.2 * SS), fill=(0, 0, 0, 0))
    moon_sp.resize((wd, wd), Image.Resampling.LANCZOS).save(out_dir / "weather_moon.png")

    sun_sp = Image.new("RGBA", (wd * SS, wd * SS), (0, 0, 0, 0))
    ss_d = ImageDraw.Draw(sun_sp)
    sun_col = (253, 224, 71, 255)
    sr = 4.0 * SS
    ss_d.ellipse((mcx - sr, mcy - sr, mcx + sr, mcy + sr), fill=sun_col)
    for deg in range(0, 360, 45):
        ang = math.radians(deg)
        x0, y0_r = mcx + 5.8 * SS * math.cos(ang), mcy + 5.8 * SS * math.sin(ang)
        x1, y1_r = mcx + 8.4 * SS * math.cos(ang), mcy + 8.4 * SS * math.sin(ang)
        ss_d.line([(x0, y0_r), (x1, y1_r)], fill=sun_col, width=max(2, int(1.65 * SS)))
    sun_sp.resize((wd, wd), Image.Resampling.LANCZOS).save(out_dir / "weather_sun.png")

    weather_entries = [(0, "weather_moon.png"), (6, "weather_sun.png"), (19, "weather_moon.png")]
    return base_name, route_entries, overlay_entries, frame_name, weather_entries


def make_week_and_month_sprites(out_dir: Path) -> tuple[list[tuple[int, str]], list[tuple[int, str]]]:
    days = ["SUN", "MON", "TUE", "WED", "THU", "FRI", "SAT"]
    months = ["JAN", "FEB", "MAR", "APR", "MAY", "JUN", "JUL", "AUG", "SEP", "OCT", "NOV", "DEC"]
    f = find_font(["bahnschrift.ttf", "segoeuib.ttf", "arialbd.ttf"], 25 * SS, variation_axes=[700, 100])
    sw = max(1, int(round(0.45 * SS)))
    trk = 1.15 * SS

    def render_tracked_word(label: str, fname: str) -> None:
        im = Image.new("RGBA", (48 * SS, 26 * SS), (0, 0, 0, 0))
        dr = ImageDraw.Draw(im)
        advs = [dr.textlength(ch, font=f) for ch in label]
        total_w = sum(advs) + trk * max(0, len(label) - 1)
        bb = dr.textbbox((0, 0), label, font=f, stroke_width=sw)
        x_cur = (48 * SS - total_w) / 2.0
        ty = (26 * SS - (bb[3] - bb[1])) / 2.0 - bb[1]
        for idx_c, ch in enumerate(label):
            dr.text((x_cur, ty), ch, font=f, fill=(255, 255, 255, 205), stroke_width=sw, stroke_fill=(255, 255, 255, 205))
            x_cur += advs[idx_c] + trk
        im.resize((48, 26), Image.Resampling.LANCZOS).save(out_dir / fname)

    w_entries = []
    for idx, label in enumerate(days):
        fname = f"week_{idx}.png"
        render_tracked_word(label, fname)
        w_entries.append((idx, fname))
    m_entries = []
    for idx, label in enumerate(months, start=1):
        fname = f"mon_{idx}.png"
        render_tracked_word(label, fname)
        m_entries.append((idx, fname))
    return w_entries, m_entries


def fmt_imagelist(entries: list[tuple[int, str]]) -> str:
    return "|".join(f"({k}):{fn}" for k, fn in entries)


def build_project(cfg: dict) -> tuple[Path, Path, Path]:
    src_dir = ROOT / "build" / "src"
    imgs = src_dir / "images"
    aod_dir = src_dir / "AOD"
    aod_imgs = aod_dir / "images"
    out_dir = ROOT / "build" / "output"
    for d in (imgs, aod_imgs):
        if d.exists():
            shutil.rmtree(d)
    for d in (imgs, aod_imgs, out_dir):
        d.mkdir(parents=True, exist_ok=True)

    dev = cfg["device"]
    pal = cfg["palette"]
    lay = cfg["layout"]
    src = cfg["sources"]

    # Base OLED background & preview
    Image.new("RGBA", (dev["width"], dev["height"]), hex_rgba(pal["bg"])).save(imgs / "bg.png")
    Image.new("RGBA", (dev["width"], dev["height"]), (0, 0, 0, 255)).save(aod_imgs / "bg_aod.png")

    # Vitals, Wanted stars, Heat badges + HR-gated cover so 0* (HR < 95) never lights red heat badges
    vitals = make_vitals_sprites(imgs, cfg)
    stars = make_wanted_stars_sprites(imgs, cfg)
    heats = make_heat_badges(imgs, cfg)
    wc_init = lay["wanted"]
    gate_w = 3 * wc_init["heat_d"] + 2 * wc_init["heat_gap"]
    gate_h = wc_init["heat_d"]
    gate_off = Image.new("RGBA", (gate_w, gate_h), (0, 0, 0, 255))
    for idx_g, kind_g in enumerate(("hanger", "witness", "car")):
        gate_off.alpha_composite(Image.open(imgs / f"heat_{kind_g}_0.png"), (idx_g * (wc_init["heat_d"] + wc_init["heat_gap"]), 0))
    gate_off.save(imgs / "heat_gate_off.png")
    Image.new("RGBA", (gate_w, gate_h), (0, 0, 0, 0)).save(imgs / "heat_gate_on.png")
    heat_gate_entries = [(0, "heat_gate_off.png"), (wc_init["hr_thresholds"][1], "heat_gate_on.png")]

    # Clock digits + date + mini map clock digits + right telemetry digits
    clk_fonts = ["bahnschrift.ttf", "segoeuib.ttf", "arialbd.ttf"]
    cash_fonts = ["impact.ttf", "bahnschrift.ttf", "ariblk.ttf"]
    map_fonts = ["segoeui.ttf", "arial.ttf"]

    clk_d = make_digit_sprites(imgs, "clk", lay["clock"]["digit_w"], lay["clock"]["digit_h"], clk_fonts, 77, (255, 255, 255, 255), variation_axes=[700, 92], stroke_px=1.9)
    make_colon_sprite(imgs, "clk_colon.png", lay["clock"]["colon_w"], lay["clock"]["digit_h"], clk_fonts, 71, (255, 255, 255, 255), variation_axes=[700, 92], stroke_px=1.4)

    def sprite_ink_bbox(path: Path) -> tuple[int, int, int, int]:
        im = Image.open(path).convert("RGBA")
        px = im.load()
        w_im, h_im = im.size
        xs, ys = [], []
        for y in range(h_im):
            for x in range(w_im):
                r, g, b, a = px[x, y]
                if a > 128 and r > 128:
                    xs.append(x); ys.append(y)
        return (min(xs), min(ys), max(xs), max(ys)) if xs else (0, 0, w_im - 1, h_im - 1)

    clk_x0, _, clk_x1, clk_ink_bottom = sprite_ink_bbox(imgs / "clk_8.png")
    target_left_x = lay["clock"]["x"] + clk_x0
    sec_bar_x = target_left_x
    sec_bar_w = (3 * lay["clock"]["digit_w"] + lay["clock"]["colon_w"] + clk_x1) - clk_x0 + 1
    sec_bar_h = 13
    sec_bar_entries: list[tuple[int, str]] = []
    pink_rgba = hex_rgba(pal["health_pink"])
    track_rgba = (76, 84, 100, 245)
    outline_rgba = (5, 6, 8, 255)
    bw = max(1, int(round(1.0 * SS)))
    for s_val in range(60):
        fn = f"secbar_{s_val}.png"
        im_sb = Image.new("RGBA", (sec_bar_w * SS, sec_bar_h * SS), (0, 0, 0, 0))
        dr_sb = ImageDraw.Draw(im_sb)
        # Centered 7px sharp bar with crisp 1px dark outline
        by0, by1 = 3 * SS, 10 * SS - 1
        dr_sb.rectangle((0, by0, sec_bar_w * SS - 1, by1), fill=track_rgba, outline=outline_rgba, width=bw)
        thumb_w = 7 * SS
        cx = int(round((thumb_w / 2) + (sec_bar_w * SS - thumb_w) * (s_val / 59.0)))
        if cx > bw:
            dr_sb.rectangle((bw, by0 + bw, cx, by1 - bw), fill=pink_rgba)
        # Bold protruding vertical pink slider thumb (7x13px w/ 1px dark outline -> 5px solid pink interior)
        tx0 = max(0, cx - thumb_w // 2)
        tx1 = min(sec_bar_w * SS - 1, tx0 + thumb_w - 1)
        dr_sb.rectangle((tx0, 0, tx1, sec_bar_h * SS - 1), fill=pink_rgba, outline=outline_rgba, width=bw)
        im_sb.resize((sec_bar_w, sec_bar_h), Image.Resampling.LANCZOS).save(imgs / fn)
        sec_bar_entries.append((s_val, fn))
    date_d = make_digit_sprites(imgs, "dt", 14, 26, clk_fonts, 25, (255, 255, 255, 205), shadow=False, variation_axes=[700, 100], stroke_px=0.75)
    week_list, month_list = make_week_and_month_sprites(imgs)

    cash_d = make_digit_sprites(imgs, "cash", lay["telemetry"]["digit_w"], lay["telemetry"]["digit_h"], cash_fonts, 27, (255, 255, 255, 255))
    map_d = make_digit_sprites(imgs, "mapc", lay["minimap"]["clock_digit_w"], lay["minimap"]["clock_digit_h"], map_fonts, 13, (255, 255, 255, 245), shadow=False)
    make_colon_sprite(imgs, "mapc_colon.png", 5, lay["minimap"]["clock_digit_h"], map_fonts, 13, (255, 255, 255, 245), shadow=False, y_nudge=-0.5)

    # Arc gauges (right telemetry BuckMe/Wallet + 3 header card gauges)
    g_buck = make_arc_gauge_sprites(imgs, "buckme", lay["telemetry"]["badge_d"], hex_rgba(pal["buckme_purple"]), "buckme", lay["telemetry"]["gauge_step_pct"])
    g_wall = make_arc_gauge_sprites(imgs, "wallet", lay["telemetry"]["badge_d"], hex_rgba(pal["wallet_arc"]), "wallet", lay["telemetry"]["gauge_step_pct"])
    g_eng = make_arc_gauge_sprites(imgs, "engine", lay["header_card"]["gauge_d"], hex_rgba(pal["gauge_green"]), "engine", 10)
    g_fuel = make_arc_gauge_sprites(imgs, "fuel", lay["header_card"]["gauge_d"], hex_rgba(pal["gauge_green"]), "fuel", 10)
    g_bst = make_arc_gauge_sprites(imgs, "boost", lay["header_card"]["gauge_d"], hex_rgba(pal["gauge_sky"]), "boost", 10)

    # Header card & Minimap
    hcard_img = make_header_card(imgs, cfg)
    map_base, map_routes, map_wanted, map_frame, map_weather = make_minimap_assets(imgs, cfg)

    # AOD minimal sprites (<= 8% OPR)
    aod_h_d = make_digit_sprites(aod_imgs, "aod_h", lay["aod"]["digit_w"], lay["aod"]["digit_h"], clk_fonts, 72, (255, 255, 255, 215), shadow=False, outline_only=True)
    aod_m_d = make_digit_sprites(aod_imgs, "aod_m", lay["aod"]["digit_w"], lay["aod"]["digit_h"], clk_fonts, 72, (255, 255, 255, 145), shadow=False, outline_only=True)
    bar_im = Image.new("RGBA", (56, 2), hex_rgba(pal["health_pink"], 210))
    bar_im.save(aod_imgs / "aod_bar.png")

    def apply_rounded_screen(im: Image.Image, radius_px: int, border_alpha: int = 28) -> Image.Image:
        w_i, h_i = im.size
        base = im.convert("RGBA")
        mask = Image.new("L", (w_i * 2, h_i * 2), 0)
        ImageDraw.Draw(mask).rounded_rectangle((0, 0, w_i * 2 - 1, h_i * 2 - 1), radius=radius_px * 2, fill=255)
        mask = mask.resize((w_i, h_i), Image.Resampling.LANCZOS)
        out_im = Image.new("RGBA", (w_i, h_i), (0, 0, 0, 0))
        out_im.paste(base, (0, 0), mask)
        if border_alpha > 0:
            bd = Image.new("RGBA", (w_i * 2, h_i * 2), (0, 0, 0, 0))
            ImageDraw.Draw(bd).rounded_rectangle((0, 0, w_i * 2 - 1, h_i * 2 - 1), radius=radius_px * 2, outline=(255, 255, 255, border_alpha), width=2)
            out_im.alpha_composite(bd.resize((w_i, h_i), Image.Resampling.LANCZOS))
        return out_im

    week_x0, date_ink_top, _, _ = sprite_ink_bbox(imgs / "week_2.png")
    date_x = target_left_x - week_x0
    clk_abs_bottom = lay["clock"]["y"] + clk_ink_bottom
    date_abs_top = lay["clock"]["date_y"] + date_ink_top
    sec_bar_y = (clk_abs_bottom + date_abs_top - sec_bar_h) // 2

    _, cash_y0, _, cash_y1 = sprite_ink_bbox(imgs / "cash_8.png")
    cash_ink_cy = (cash_y0 + cash_y1) / 2.0
    badge_cy = (lay["telemetry"]["badge_d"] - 1) / 2.0
    cash_dy = int(round(badge_cy - cash_ink_cy))

    def render_composite_scene(
        *,
        hour: tuple[int, int],
        minute: tuple[int, int],
        sec: tuple[int, int],
        wanted_file: str,
        route_file: str,
        wanted_overlay: str,
        weather_file: str,
        hr_digits: tuple[int, int, int],
    ) -> Image.Image:
        comp = Image.new("RGBA", (dev["width"], dev["height"]), (0, 0, 0, 255))
        vc = lay["vitals"]
        comp.alpha_composite(Image.open(imgs / "vital_health_80.png"), (vc["x"], vc["y"]))
        comp.alpha_composite(Image.open(imgs / "vital_stamina_90.png"), (vc["x"], vc["y"] + vc["badge_d"] + vc["row_gap"]))
        comp.alpha_composite(Image.open(imgs / "vital_focus_80.png"), (vc["x"], vc["y"] + 2 * (vc["badge_d"] + vc["row_gap"])))

        wc = lay["wanted"]
        stars_w = 6 * wc["star_size"] + 5 * wc["star_gap"]
        comp.alpha_composite(Image.open(imgs / wanted_file), (wc["right_x"] - stars_w, wc["y"]))
        for idx, kind in enumerate(("hanger", "witness", "car")):
            hx = wc["right_x"] - (3 - idx) * wc["heat_d"] - (2 - idx) * wc["heat_gap"]
            comp.alpha_composite(Image.open(imgs / f"heat_{kind}_1.png"), (hx, wc["heat_y"]))

        cc = lay["clock"]
        for i, d in enumerate(hour):
            comp.alpha_composite(Image.open(imgs / f"clk_{d}.png"), (cc["x"] + i * cc["digit_w"], cc["y"]))
        comp.alpha_composite(Image.open(imgs / "clk_colon.png"), (cc["x"] + 2 * cc["digit_w"], cc["y"]))
        for i, d in enumerate(minute):
            comp.alpha_composite(Image.open(imgs / f"clk_{d}.png"), (cc["x"] + 2 * cc["digit_w"] + cc["colon_w"] + i * cc["digit_w"], cc["y"]))
        sec_val = sec[0] * 10 + sec[1]
        comp.alpha_composite(Image.open(imgs / f"secbar_{sec_val}.png"), (sec_bar_x, sec_bar_y))
        comp.alpha_composite(Image.open(imgs / "week_2.png"), (date_x, cc["date_y"]))
        comp.alpha_composite(Image.open(imgs / "mon_12.png"), (date_x + 56, cc["date_y"]))
        comp.alpha_composite(Image.open(imgs / "dt_2.png"), (date_x + 112, cc["date_y"]))
        comp.alpha_composite(Image.open(imgs / "dt_9.png"), (date_x + 126, cc["date_y"]))

        tc = lay["telemetry"]
        comp.alpha_composite(Image.open(imgs / "gauge_buckme_90.png"), (tc["right_x"] - tc["badge_d"], tc["row1_y"]))
        for i, d in enumerate((8, 7, 4, 0)):
            comp.alpha_composite(Image.open(imgs / f"cash_{d}.png"), (tc["right_x"] - tc["badge_d"] - tc["gap_x"] - (4 - i) * tc["digit_w"], tc["row1_y"] + cash_dy))
        comp.alpha_composite(Image.open(imgs / "gauge_wallet_80.png"), (tc["right_x"] - tc["badge_d"], tc["row2_y"]))
        for i, d in enumerate(hr_digits):
            comp.alpha_composite(Image.open(imgs / f"cash_{d}.png"), (tc["right_x"] - tc["badge_d"] - tc["gap_x"] - (len(hr_digits) - i) * tc["digit_w"], tc["row2_y"] + cash_dy))

        hc = lay["header_card"]
        comp.alpha_composite(Image.open(imgs / hcard_img), (hc["x"], hc["y"]))
        g_start = hc["x"] + (hc["w"] - (3 * hc["gauge_d"] + 2 * hc["gauge_gap"])) // 2
        g_y = hc["y"] + (hc["h"] - hc["band_h"]) + (hc["band_h"] - hc["gauge_d"]) // 2
        comp.alpha_composite(Image.open(imgs / "gauge_engine_80.png"), (g_start, g_y))
        comp.alpha_composite(Image.open(imgs / "gauge_fuel_90.png"), (g_start + hc["gauge_d"] + hc["gauge_gap"], g_y))
        comp.alpha_composite(Image.open(imgs / "gauge_boost_80.png"), (g_start + 2 * (hc["gauge_d"] + hc["gauge_gap"]), g_y))

        mc = lay["minimap"]
        wd = mc.get("weather_d", 24)
        overhang = mc.get("n_d", 18) // 2
        comp.alpha_composite(Image.open(imgs / map_base), (mc["x"], mc["y"]))
        comp.alpha_composite(Image.open(imgs / route_file), (mc["x"], mc["y"]))
        comp.alpha_composite(Image.open(imgs / wanted_overlay), (mc["x"], mc["y"]))
        nd = mc.get("n_d", 18)
        comp.alpha_composite(Image.open(imgs / map_frame), (mc["x"] + (mc["w"] - nd) // 2, mc["y"] - overhang))
        comp.alpha_composite(Image.open(imgs / weather_file), (mc["x"] + 9, mc["y"] + 9))
        mc_x = mc["x"] + mc["w"] - 10 - (4 * mc["clock_digit_w"] + 5)
        mc_y = mc["y"] + 9
        for idx_d, d in enumerate(hour):
            comp.alpha_composite(Image.open(imgs / f"mapc_{d}.png"), (mc_x + idx_d * mc["clock_digit_w"], mc_y))
        comp.alpha_composite(Image.open(imgs / "mapc_colon.png"), (mc_x + 2 * mc["clock_digit_w"], mc_y))
        for idx_d, d in enumerate(minute):
            comp.alpha_composite(Image.open(imgs / f"mapc_{d}.png"), (mc_x + (2 + idx_d) * mc["clock_digit_w"] + 5, mc_y))
        return comp

    comp_night = render_composite_scene(
        hour=(2, 0), minute=(4, 9), sec=(5, 8),
        wanted_file="wanted_2.png", route_file="minimap_route_night_cyan.png",
        wanted_overlay="minimap_wanted_blue_circles.png", weather_file="weather_moon.png",
        hr_digits=(1, 0, 8),
    )
    comp_day = render_composite_scene(
        hour=(1, 4), minute=(3, 9), sec=(5, 8),
        wanted_file="wanted_2.png", route_file="minimap_route_day_pink.png",
        wanted_overlay="minimap_wanted_blue_circles.png", weather_file="weather_sun.png",
        hr_digits=(1, 0, 8),
    )
    comp_redzone = render_composite_scene(
        hour=(2, 0), minute=(4, 9), sec=(5, 8),
        wanted_file="wanted_5.png", route_file="minimap_route_night_cyan.png",
        wanted_overlay="minimap_wanted_red_zone.png", weather_file="weather_moon.png",
        hr_digits=(1, 6, 2),
    )

    comp_night.save(out_dir / "release_composite_check.png")
    preview_r = round(dev["radius"] * dev["preview_width"] / dev["width"])
    apply_rounded_screen(comp_night.resize((dev["preview_width"], dev["preview_height"]), Image.Resampling.LANCZOS), preview_r, border_alpha=32).quantize(colors=128, method=Image.Quantize.FASTOCTREE, dither=Image.Dither.NONE).convert("RGBA").save(imgs / "preview.png")

    # Emit .fprj XML
    vc = lay["vitals"]
    wc = lay["wanted"]
    stars_w = 6 * wc["star_size"] + 5 * wc["star_gap"]
    cc = lay["clock"]
    tc = lay["telemetry"]
    hc = lay["header_card"]
    g_start = hc["x"] + (hc["w"] - (3 * hc["gauge_d"] + 2 * hc["gauge_gap"])) // 2
    g_y = hc["y"] + (hc["h"] - hc["band_h"]) + (hc["band_h"] - hc["gauge_d"]) // 2
    mc = lay["minimap"]
    wd = mc.get("weather_d", 24)
    overhang = mc.get("n_d", 18) // 2
    mc_x = mc["x"] + mc["w"] - 10 - (4 * mc["clock_digit_w"] + 5)
    mc_y = mc["y"] + 9
    clk_str = "|".join(clk_d)
    date_str = "|".join(date_d)
    cash_str = "|".join(cash_d)
    map_str = "|".join(map_d)

    widgets = [
        f'<Widget Shape="30" Name="bg" Bitmap="bg.png" X="0" Y="0" Width="{dev["width"]}" Height="{dev["height"]}" Alpha="255" Visible_Src="0" />',
        # Vitals
        f'<Widget Shape="31" Name="vital_health" BitmapList="{fmt_imagelist(vitals["health"])}" X="{vc["x"]}" Y="{vc["y"]}" Width="{vc["badge_d"] + vc["gap_x"] + vc["health_w"]}" Height="{vc["badge_d"]}" Alpha="255" Alignment="0" DefaultIndex="8" Index_Src="{src["battery_pct"]}" Spacing="0" Blanking="0" Visible_Src="0" />',
        f'<Widget Shape="31" Name="vital_stamina" BitmapList="{fmt_imagelist(vitals["stamina"])}" X="{vc["x"]}" Y="{vc["y"] + vc["badge_d"] + vc["row_gap"]}" Width="{vc["badge_d"] + vc["gap_x"] + vc["stamina_w"]}" Height="{vc["badge_d"]}" Alpha="255" Alignment="0" DefaultIndex="9" Index_Src="{src["steps_pct"]}" Spacing="0" Blanking="0" Visible_Src="0" />',
        f'<Widget Shape="31" Name="vital_focus" BitmapList="{fmt_imagelist(vitals["focus"])}" X="{vc["x"]}" Y="{vc["y"] + 2 * (vc["badge_d"] + vc["row_gap"])}" Width="{vc["badge_d"] + vc["gap_x"] + vc["focus_w"]}" Height="{vc["badge_d"]}" Alpha="255" Alignment="0" DefaultIndex="8" Index_Src="{src["calories_pct"]}" Spacing="0" Blanking="0" Visible_Src="0" />',
        # Wanted Stars + 3 Heat Badges
        f'<Widget Shape="31" Name="wanted_stars" BitmapList="{fmt_imagelist(stars)}" X="{wc["right_x"] - stars_w}" Y="{wc["y"]}" Width="{stars_w}" Height="{wc["star_size"]}" Alpha="255" Alignment="0" DefaultIndex="2" Index_Src="{src["heart_rate"]}" Spacing="0" Blanking="0" Visible_Src="0" />',
        f'<Widget Shape="31" Name="heat_hanger" BitmapList="{fmt_imagelist(heats["hanger"])}" X="{wc["right_x"] - 3 * wc["heat_d"] - 2 * wc["heat_gap"]}" Y="{wc["heat_y"]}" Width="{wc["heat_d"]}" Height="{wc["heat_d"]}" Alpha="255" Alignment="0" DefaultIndex="0" Index_Src="{src["sleep_dnd"]}" Spacing="0" Blanking="0" Visible_Src="0" />',
        f'<Widget Shape="31" Name="heat_witness" BitmapList="{fmt_imagelist(heats["witness"])}" X="{wc["right_x"] - 2 * wc["heat_d"] - wc["heat_gap"]}" Y="{wc["heat_y"]}" Width="{wc["heat_d"]}" Height="{wc["heat_d"]}" Alpha="255" Alignment="0" DefaultIndex="1" Index_Src="{src["bluetooth"]}" Spacing="0" Blanking="0" Visible_Src="0" />',
        f'<Widget Shape="31" Name="heat_car" BitmapList="{fmt_imagelist(heats["car"])}" X="{wc["right_x"] - wc["heat_d"]}" Y="{wc["heat_y"]}" Width="{wc["heat_d"]}" Height="{wc["heat_d"]}" Alpha="255" Alignment="0" DefaultIndex="0" Index_Src="{src["battery_charge"]}" Spacing="0" Blanking="0" Visible_Src="0" />',
        f'<Widget Shape="31" Name="heat_wanted_gate" BitmapList="{fmt_imagelist(heat_gate_entries)}" X="{wc["right_x"] - gate_w}" Y="{wc["heat_y"]}" Width="{gate_w}" Height="{gate_h}" Alpha="255" Alignment="0" DefaultIndex="0" Index_Src="{src["heart_rate"]}" Spacing="0" Blanking="0" Visible_Src="0" />',
        # Clock + Seconds + Date
        f'<Widget Shape="32" Name="clk_hour" BitmapList="{clk_str}" X="{cc["x"]}" Y="{cc["y"]}" Width="{2 * cc["digit_w"]}" Height="{cc["digit_h"]}" Alpha="255" Visible_Src="0" Digits="2" Alignment="0" Value_Src="{src["hour"]}" Spacing="0" Blanking="0" />',
        f'<Widget Shape="30" Name="clk_colon" Bitmap="clk_colon.png" X="{cc["x"] + 2 * cc["digit_w"]}" Y="{cc["y"]}" Width="{cc["colon_w"]}" Height="{cc["digit_h"]}" Alpha="255" Visible_Src="0" />',
        f'<Widget Shape="32" Name="clk_min" BitmapList="{clk_str}" X="{cc["x"] + 2 * cc["digit_w"] + cc["colon_w"]}" Y="{cc["y"]}" Width="{2 * cc["digit_w"]}" Height="{cc["digit_h"]}" Alpha="255" Visible_Src="0" Digits="2" Alignment="0" Value_Src="{src["minute"]}" Spacing="0" Blanking="0" />',
        f'<Widget Shape="31" Name="clk_sec_bar" BitmapList="{fmt_imagelist(sec_bar_entries)}" X="{sec_bar_x}" Y="{sec_bar_y}" Width="{sec_bar_w}" Height="{sec_bar_h}" Alpha="255" Alignment="0" DefaultIndex="42" Index_Src="{src["second"]}" Spacing="0" Blanking="0" Visible_Src="0" />',
        f'<Widget Shape="31" Name="date_week" BitmapList="{fmt_imagelist(week_list)}" X="{date_x}" Y="{cc["date_y"]}" Width="48" Height="26" Alpha="255" Alignment="0" DefaultIndex="2" Index_Src="{src["week"]}" Spacing="0" Blanking="0" Visible_Src="0" />',
        f'<Widget Shape="31" Name="date_month" BitmapList="{fmt_imagelist(month_list)}" X="{date_x + 56}" Y="{cc["date_y"]}" Width="48" Height="26" Alpha="255" Alignment="0" DefaultIndex="11" Index_Src="{src["month"]}" Spacing="0" Blanking="0" Visible_Src="0" />',
        f'<Widget Shape="32" Name="date_day" BitmapList="{date_str}" X="{date_x + 112}" Y="{cc["date_y"]}" Width="28" Height="26" Alpha="255" Visible_Src="0" Digits="2" Alignment="0" Value_Src="{src["day"]}" Spacing="0" Blanking="0" />',
        # Right Telemetry (Steps + BuckMe ring, HR + Wallet ring)
        f'<Widget Shape="32" Name="tel_steps" BitmapList="{cash_str}" X="{tc["right_x"] - tc["badge_d"] - tc["gap_x"] - 5 * tc["digit_w"]}" Y="{tc["row1_y"] + cash_dy}" Width="{5 * tc["digit_w"]}" Height="{tc["digit_h"]}" Alpha="255" Visible_Src="0" Digits="5" Alignment="2" Value_Src="{src["steps"]}" Spacing="0" Blanking="1" />',
        f'<Widget Shape="31" Name="tel_buckme" BitmapList="{fmt_imagelist(g_buck)}" X="{tc["right_x"] - tc["badge_d"]}" Y="{tc["row1_y"]}" Width="{tc["badge_d"]}" Height="{tc["badge_d"]}" Alpha="255" Alignment="0" DefaultIndex="9" Index_Src="{src["steps_pct"]}" Spacing="0" Blanking="0" Visible_Src="0" />',
        f'<Widget Shape="32" Name="tel_hr" BitmapList="{cash_str}" X="{tc["right_x"] - tc["badge_d"] - tc["gap_x"] - 3 * tc["digit_w"]}" Y="{tc["row2_y"] + cash_dy}" Width="{3 * tc["digit_w"]}" Height="{tc["digit_h"]}" Alpha="255" Visible_Src="0" Digits="3" Alignment="2" Value_Src="{src["heart_rate"]}" Spacing="0" Blanking="1" />',
        f'<Widget Shape="31" Name="tel_wallet" BitmapList="{fmt_imagelist(g_wall)}" X="{tc["right_x"] - tc["badge_d"]}" Y="{tc["row2_y"]}" Width="{tc["badge_d"]}" Height="{tc["badge_d"]}" Alpha="255" Alignment="0" DefaultIndex="8" Index_Src="{src["battery_pct"]}" Spacing="0" Blanking="0" Visible_Src="0" />',
        # Above-Map Header Card + 3 Circular Gauges
        f'<Widget Shape="30" Name="header_card" Bitmap="{hcard_img}" X="{hc["x"]}" Y="{hc["y"]}" Width="{hc["w"]}" Height="{hc["h"]}" Alpha="255" Visible_Src="0" />',
        f'<Widget Shape="31" Name="gauge_engine" BitmapList="{fmt_imagelist(g_eng)}" X="{g_start}" Y="{g_y}" Width="{hc["gauge_d"]}" Height="{hc["gauge_d"]}" Alpha="255" Alignment="0" DefaultIndex="8" Index_Src="{src["battery_pct"]}" Spacing="0" Blanking="0" Visible_Src="0" />',
        f'<Widget Shape="31" Name="gauge_fuel" BitmapList="{fmt_imagelist(g_fuel)}" X="{g_start + hc["gauge_d"] + hc["gauge_gap"]}" Y="{g_y}" Width="{hc["gauge_d"]}" Height="{hc["gauge_d"]}" Alpha="255" Alignment="0" DefaultIndex="9" Index_Src="{src["steps_pct"]}" Spacing="0" Blanking="0" Visible_Src="0" />',
        f'<Widget Shape="31" Name="gauge_boost" BitmapList="{fmt_imagelist(g_bst)}" X="{g_start + 2 * (hc["gauge_d"] + hc["gauge_gap"])}" Y="{g_y}" Width="{hc["gauge_d"]}" Height="{hc["gauge_d"]}" Alpha="255" Alignment="0" DefaultIndex="7" Index_Src="{src["calories_pct"]}" Spacing="0" Blanking="0" Visible_Src="0" />',
        # Bottom Matte Charcoal Vice City Minimap + Day/Night Static Route + Wanted Overlay + Frame/N + Weather + Mini Clock
        f'<Widget Shape="30" Name="minimap_base" Bitmap="{map_base}" X="{mc["x"]}" Y="{mc["y"]}" Width="{mc["w"]}" Height="{mc["h"]}" Alpha="255" Visible_Src="0" />',
        f'<Widget Shape="31" Name="minimap_route" BitmapList="{fmt_imagelist(map_routes)}" X="{mc["x"]}" Y="{mc["y"]}" Width="{mc["w"]}" Height="{mc["h"]}" Alpha="255" Alignment="0" DefaultIndex="1" Index_Src="{src["hour"]}" Spacing="0" Blanking="0" Visible_Src="0" />',
        f'<Widget Shape="31" Name="minimap_wanted" BitmapList="{fmt_imagelist(map_wanted)}" X="{mc["x"]}" Y="{mc["y"]}" Width="{mc["w"]}" Height="{mc["h"]}" Alpha="255" Alignment="0" DefaultIndex="1" Index_Src="{src["heart_rate"]}" Spacing="0" Blanking="0" Visible_Src="0" />',
        f'<Widget Shape="30" Name="minimap_n" Bitmap="{map_frame}" X="{mc["x"] + (mc["w"] - mc.get("n_d", 18)) // 2}" Y="{mc["y"] - overhang}" Width="{mc.get("n_d", 18)}" Height="{mc.get("n_d", 18)}" Alpha="255" Visible_Src="0" />',
        f'<Widget Shape="31" Name="minimap_weather" BitmapList="{fmt_imagelist(map_weather)}" X="{mc["x"] + 9}" Y="{mc["y"] + 9}" Width="{wd}" Height="{wd}" Alpha="255" Alignment="0" DefaultIndex="1" Index_Src="{src["hour"]}" Spacing="0" Blanking="0" Visible_Src="0" />',
        f'<Widget Shape="32" Name="map_hour" BitmapList="{map_str}" X="{mc_x}" Y="{mc_y}" Width="{2 * mc["clock_digit_w"]}" Height="{mc["clock_digit_h"]}" Alpha="255" Visible_Src="0" Digits="2" Alignment="0" Value_Src="{src["hour"]}" Spacing="0" Blanking="0" />',
        f'<Widget Shape="30" Name="map_colon" Bitmap="mapc_colon.png" X="{mc_x + 2 * mc["clock_digit_w"]}" Y="{mc_y}" Width="5" Height="{mc["clock_digit_h"]}" Alpha="255" Visible_Src="0" />',
        f'<Widget Shape="32" Name="map_min" BitmapList="{map_str}" X="{mc_x + 2 * mc["clock_digit_w"] + 5}" Y="{mc_y}" Width="{2 * mc["clock_digit_w"]}" Height="{mc["clock_digit_h"]}" Alpha="255" Visible_Src="0" Digits="2" Alignment="0" Value_Src="{src["minute"]}" Spacing="0" Blanking="0" />',
    ]

    fprj_xml = f'''<?xml version="1.0" encoding="utf-8"?>
<FaceProject DeviceType="{dev["device_type"]}" Id="{cfg["meta"]["face_id"]}">
  <Screen Title="{cfg["meta"]["title"]}" Bitmap="preview.png">
    {chr(10) + "    ".join(widgets)}
  </Screen>
</FaceProject>
'''
    fprj_path = src_dir / "GTA6_Watchface.fprj"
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

    # Export BandBBS / AstroBox Release Showcase Pack under build/release/
    rel_dir = ROOT / "build" / "release"
    rel_dir.mkdir(parents=True, exist_ok=True)
    rel_bin = rel_dir / bin_path.name
    shutil.copy2(bin_path, rel_bin)
    if info_path.is_file():
        shutil.copy2(info_path, rel_dir / info_path.name)

    # Render AOD composite & measure exact OPR
    comp_aod = Image.new("RGBA", (dev["width"], dev["height"]), (0, 0, 0, 255))
    comp_aod.alpha_composite(Image.open(aod_imgs / "aod_h_2.png"), (ax, ac["hour_y"]))
    comp_aod.alpha_composite(Image.open(aod_imgs / "aod_h_0.png"), (ax + ac["digit_w"], ac["hour_y"]))
    comp_aod.alpha_composite(Image.open(aod_imgs / "aod_bar.png"), ((dev["width"] - 56) // 2, ac["bar_y"]))
    comp_aod.alpha_composite(Image.open(aod_imgs / "aod_m_4.png"), (ax, ac["min_y"]))
    comp_aod.alpha_composite(Image.open(aod_imgs / "aod_m_9.png"), (ax + ac["digit_w"], ac["min_y"]))
    aod_rgb = comp_aod.convert("RGB")
    aod_data = aod_rgb.get_flattened_data() if hasattr(aod_rgb, "get_flattened_data") else aod_rgb.getdata()
    lit_px = sum(1 for r, g, b in aod_data if (r + g + b) > 0)
    aod_opr = 100.0 * lit_px / (dev["width"] * dev["height"])
    print(f"[OK] AOD measured OPR: {aod_opr:.2f}%")

    showcase_map = {
        "preview_night_cyan_v1.2.1": comp_night,
        "preview_day_pink_v1.2.1": comp_day,
        "preview_red_zone_v1.2.1": comp_redzone,
        "preview_aod_v1.2.1": comp_aod,
    }
    sha_lines = [f"{hashlib.sha256(rel_bin.read_bytes()).hexdigest()}  {rel_bin.name}"]
    for stem_s, im_s in showcase_map.items():
        p1x = rel_dir / f"{stem_s}.png"
        p2x = rel_dir / f"{stem_s}_2x.png"
        apply_rounded_screen(im_s, dev["radius"], border_alpha=28).save(p1x)
        up2 = im_s.resize((dev["width"] * 2, dev["height"] * 2), Image.Resampling.LANCZOS)
        apply_rounded_screen(up2, dev["radius"] * 2, border_alpha=36).save(p2x)
        sha_lines.append(f"{hashlib.sha256(p1x.read_bytes()).hexdigest()}  {p1x.name}")

    (rel_dir / "SHA256SUMS.txt").write_text("\n".join(sha_lines) + "\n", encoding="utf-8")
    return bin_path, info_path, out_dir / "release_composite_check.png"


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
