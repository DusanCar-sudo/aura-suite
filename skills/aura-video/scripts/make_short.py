#!/usr/bin/env python3
"""
Aura Video — Strictly Programmatic Vertical Shorts Engine (1080x1920 @ 30fps)
Zero external media dependencies:
  - Visuals, parallax landscapes, particles, typography, transitions -> procedural PIL
  - Music & cut-aligned SFX -> procedural numpy synthesis (48 kHz stereo)
  - Encoding, loudness normalization (-14 LUFS), QA -> ffmpeg / ffprobe
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any

import numpy as np
from PIL import Image, ImageDraw, ImageFont

W, H, FPS = 1080, 1920, 30
SR = 48000
SAFE_L, SAFE_R, SAFE_T, SAFE_B = 90, 990, 260, 1500

# Mood presets: palette + music theory (Hz roots, chord progressions, tempo)
MOOD_PRESETS: dict[str, dict[str, Any]] = {
    "relaxed": {
        "palette": {
            "bg_top": "#122138",
            "bg_bot": "#3c4b6e",
            "glow": "#f6be7a",
            "accent": "#f4b975",
            "accent2": "#7fd4c1",
            "ink": "#f7f3eb",
            "muted": "#c9d2e3",
            "hill1": "#1c2c44",
            "hill2": "#0e1726",
            "scrim": (10, 16, 28, 138),
        },
        "bpm": 72,
        "chords": [
            [174.61, 220.00, 261.63, 329.63],  # Fmaj7
            [164.81, 196.00, 246.94, 293.66],  # Em7
            [146.83, 174.61, 220.00, 261.63],  # Dm7
            [130.81, 164.81, 196.00, 246.94],  # Cmaj7
        ],
        "arp_gain": 0.085,
        "pad_gain": 0.14,
        "bass_gain": 0.12,
        "pulse_depth": 0.06,
    },
    "happy": {
        "palette": {
            "bg_top": "#1b4965",
            "bg_bot": "#62b6cb",
            "glow": "#ffd166",
            "accent": "#ffd166",
            "accent2": "#ff7f66",
            "ink": "#fffaf0",
            "muted": "#e1f2f7",
            "hill1": "#2a6f8a",
            "hill2": "#133a50",
            "scrim": (12, 34, 48, 132),
        },
        "bpm": 112,
        "chords": [
            [261.63, 329.63, 392.00, 493.88],  # Cmaj7
            [196.00, 246.94, 293.66, 392.00],  # G
            [220.00, 261.63, 329.63, 392.00],  # Am7
            [174.61, 220.00, 261.63, 329.63],  # Fmaj7
        ],
        "arp_gain": 0.11,
        "pad_gain": 0.11,
        "bass_gain": 0.13,
        "pulse_depth": 0.14,
    },
    "mysterious": {
        "palette": {
            "bg_top": "#070b14",
            "bg_bot": "#1c2238",
            "glow": "#7ce8ff",
            "accent": "#7ce8ff",
            "accent2": "#ff4f5e",
            "ink": "#f2f6ff",
            "muted": "#9cb1cc",
            "hill1": "#11192b",
            "hill2": "#060911",
            "scrim": (5, 9, 18, 156),
        },
        "bpm": 84,
        "chords": [
            [146.83, 174.61, 220.00, 261.63],  # Dm7
            [130.81, 155.56, 196.00, 233.08],  # Cm7
            [116.54, 146.83, 174.61, 220.00],  # Bbmaj7
            [110.00, 130.81, 164.81, 196.00],  # Am7
        ],
        "arp_gain": 0.075,
        "pad_gain": 0.16,
        "bass_gain": 0.15,
        "pulse_depth": 0.12,
    },
    "epic": {
        "palette": {
            "bg_top": "#120c1f",
            "bg_bot": "#4b2342",
            "glow": "#ff9e5e",
            "accent": "#ffb347",
            "accent2": "#5ce1e6",
            "ink": "#fff8ee",
            "muted": "#e0cde0",
            "hill1": "#2a142d",
            "hill2": "#0d0814",
            "scrim": (14, 8, 22, 148),
        },
        "bpm": 118,
        "chords": [
            [110.00, 164.81, 220.00, 261.63],  # Am
            [87.31, 130.81, 174.61, 220.00],   # F
            [130.81, 196.00, 261.63, 329.63],  # C
            [98.00, 146.83, 196.00, 246.94],   # G
        ],
        "arp_gain": 0.11,
        "pad_gain": 0.15,
        "bass_gain": 0.19,
        "pulse_depth": 0.22,
    },
    "energetic": {
        "palette": {
            "bg_top": "#0f172a",
            "bg_bot": "#1e3a5f",
            "glow": "#38f2b8",
            "accent": "#38f2b8",
            "accent2": "#ff70a6",
            "ink": "#f8fafc",
            "muted": "#cbd5e1",
            "hill1": "#152238",
            "hill2": "#090f1d",
            "scrim": (8, 13, 24, 142),
        },
        "bpm": 124,
        "chords": [
            [164.81, 246.94, 329.63, 392.00],  # Em
            [130.81, 196.00, 261.63, 329.63],  # C
            [196.00, 293.66, 392.00, 493.88],  # G
            [146.83, 220.00, 293.66, 369.99],  # D
        ],
        "arp_gain": 0.12,
        "pad_gain": 0.12,
        "bass_gain": 0.18,
        "pulse_depth": 0.24,
    },
    "sad": {
        "palette": {
            "bg_top": "#101824",
            "bg_bot": "#2d3b4e",
            "glow": "#9bb7d4",
            "accent": "#9bb7d4",
            "accent2": "#e0b090",
            "ink": "#eef2f7",
            "muted": "#aebcc9",
            "hill1": "#1b2635",
            "hill2": "#0b1018",
            "scrim": (9, 14, 22, 148),
        },
        "bpm": 62,
        "chords": [
            [220.00, 261.63, 329.63, 392.00],  # Am7
            [174.61, 220.00, 261.63, 329.63],  # Fmaj7
            [146.83, 174.61, 220.00, 261.63],  # Dm7
            [164.81, 196.00, 246.94, 329.63],  # Em
        ],
        "arp_gain": 0.075,
        "pad_gain": 0.14,
        "bass_gain": 0.11,
        "pulse_depth": 0.04,
    },
}


def hex_rgb(value: str) -> tuple[int, int, int]:
    v = value.lstrip("#")
    return int(v[0:2], 16), int(v[2:4], 16), int(v[4:6], 16)


def lerp(a: float, b: float, t: float) -> float:
    return a + (b - a) * t


def clamp01(x: float) -> float:
    return 0.0 if x < 0.0 else 1.0 if x > 1.0 else x


def ease_out(x: float) -> float:
    x = clamp01(x)
    return 1.0 - (1.0 - x) ** 3


def lerp_rgb(c1: tuple[int, int, int], c2: tuple[int, int, int], t: float) -> tuple[int, int, int]:
    t = clamp01(t)
    return (int(lerp(c1[0], c2[0], t)), int(lerp(c1[1], c2[1], t)), int(lerp(c1[2], c2[2], t)))


def load_font(candidates: list[str], size: int) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    for path in candidates:
        if os.path.exists(path):
            try:
                return ImageFont.truetype(path, size)
            except OSError:
                pass
    return ImageFont.load_default()


def find_fonts() -> dict[str, Any]:
    bold_cands = [
        "/usr/share/fonts/TTF/Roboto-Bold.ttf",
        "/usr/share/fonts/TTF/DejaVuSans-Bold.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        "/usr/share/fonts/liberation/LiberationSans-Bold.ttf",
    ]
    reg_cands = [
        "/usr/share/fonts/TTF/Roboto-Regular.ttf",
        "/usr/share/fonts/TTF/Roboto-Light.ttf",
        "/usr/share/fonts/TTF/DejaVuSans.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "/usr/share/fonts/liberation/LiberationSans-Regular.ttf",
    ]
    mono_cands = [
        "/usr/share/fonts/TTF/DejaVuSansMono-Bold.ttf",
        "/usr/share/fonts/TTF/DejaVuSansMono.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf",
        "/usr/share/fonts/TTF/JetBrainsMono-Bold.ttf",
    ]
    return {
        "headline": load_font(bold_cands, 78),
        "headline_sm": load_font(bold_cands, 64),
        "caption": load_font(reg_cands, 46),
        "eyebrow": load_font(mono_cands, 30),
        "counter": load_font(mono_cands, 26),
    }


def make_gradient(top_rgb: tuple[int, int, int], bot_rgb: tuple[int, int, int]) -> Image.Image:
    # Build vertical gradient fast via numpy
    y = np.linspace(0.0, 1.0, H, dtype=np.float32)[:, None]
    arr = np.empty((H, W, 3), dtype=np.uint8)
    for ch in range(3):
        arr[:, :, ch] = np.clip(top_rgb[ch] * (1.0 - y) + bot_rgb[ch] * y, 0, 255).astype(np.uint8)
    return Image.fromarray(arr, mode="RGB").convert("RGBA")


def wrap_text(draw: ImageDraw.ImageDraw, text: str, font: Any, max_width: int) -> list[str]:
    words = text.split()
    lines: list[str] = []
    cur = ""
    for w in words:
        cand = (cur + " " + w).strip()
        bbox = draw.textbbox((0, 0), cand, font=font)
        if bbox[2] - bbox[0] <= max_width or not cur:
            cur = cand
        else:
            lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines


def draw_particles(draw: ImageDraw.ImageDraw, t: float, color: tuple[int, int, int], count: int = 44) -> None:
    for i in range(count):
        seed = (i * 9301 + 49297) % 233280 / 233280.0
        seed2 = (i * 4231 + 17389) % 233280 / 233280.0
        px = ((seed * W * 1.15) + math.sin(t * (0.25 + seed2 * 0.4) + i) * 32.0) % (W + 40) - 20
        py = ((seed2 * H) - t * (10.0 + seed * 22.0)) % (H + 40) - 20
        r = 2 + int(seed * 4)
        twinkle = 0.25 + 0.55 * (0.5 + 0.5 * math.sin(t * (1.2 + seed * 2.0) + i * 1.7))
        a = int(twinkle * 165)
        draw.ellipse((px - r, py - r, px + r, py + r), fill=(*color, a))


def draw_glow_disc(overlay: Image.Image, cx: float, cy: float, radius: float, color: tuple[int, int, int], strength: float = 0.55) -> None:
    d = ImageDraw.Draw(overlay, "RGBA")
    for k in range(8, 0, -1):
        rr = radius * (k / 2.2)
        alpha = int(strength * 42 * (1.0 - (k - 1) / 8.5))
        d.ellipse((cx - rr, cy - rr, cx + rr, cy + rr), fill=(*color, alpha))
    d.ellipse((cx - radius * 0.55, cy - radius * 0.55, cx + radius * 0.55, cy + radius * 0.55), fill=(*color, int(215 * strength)))


def draw_mountains(draw: ImageDraw.ImageDraw, base_y: float, amp: float, freq: float, phase: float, color: tuple[int, int, int, int], step: int = 24) -> None:
    pts = [(0, H)]
    for x in range(0, W + step, step):
        nx = x / W
        y = (
            base_y
            - abs(math.sin(nx * freq * math.pi + phase)) * amp
            - math.sin(nx * freq * 2.1 * math.pi + phase * 1.7) * (amp * 0.28)
        )
        pts.append((x, y))
    pts.append((W, H))
    draw.polygon(pts, fill=color)


def draw_motif(overlay: Image.Image, motif: str, t: float, u: float, pal: dict[str, Any]) -> None:
    d = ImageDraw.Draw(overlay, "RGBA")
    glow = hex_rgb(pal["glow"])
    accent = hex_rgb(pal["accent"])
    accent2 = hex_rgb(pal["accent2"])
    hill1 = (*hex_rgb(pal["hill1"]), 255)
    hill2 = (*hex_rgb(pal["hill2"]), 255)

    if motif == "sun":
        cy = 1090 - 45 * math.sin(u * math.pi * 0.5)
        draw_glow_disc(overlay, W / 2, cy, 185, glow, 0.72)
        for i in range(12):
            ang = t * 0.14 + i * (math.tau / 12.0)
            x1 = W / 2 + math.cos(ang) * 145
            y1 = cy + math.sin(ang) * 145
            x2 = W / 2 + math.cos(ang) * 265
            y2 = cy + math.sin(ang) * 265
            d.line((x1, y1, x2, y2), fill=(*glow, 75), width=4)
        draw_mountains(d, 1390, 175, 2.2, 0.8 + t * 0.015, hill1)
        draw_mountains(d, 1525, 130, 3.0, 2.1 + t * 0.025, hill2)

    elif motif == "river":
        draw_glow_disc(overlay, W * 0.68, 860, 115, glow, 0.60)
        draw_mountains(d, 1080, 210, 2.5, 0.4 + t * 0.01, hill1)
        # Winding S-curve river canyon (evoking Uvac meanders)
        pts_l, pts_r = [], []
        for i in range(48):
            k = i / 47.0
            ry = lerp(960, 1520, k)
            center = W * 0.5 + math.sin(k * 3.2 * math.pi + 0.4) * (135 + 225 * k) + math.sin(t * 0.7 + k * 4) * 6
            half_w = lerp(24, 155, k ** 1.05)
            pts_l.append((center - half_w, ry))
            pts_r.append((center + half_w, ry))
        d.polygon(pts_l + list(reversed(pts_r)), fill=(*accent2, 195))
        # Animated shimmer lines
        for j in range(18):
            k = (j / 18.0 + (t * 0.055)) % 1.0
            ry = lerp(980, 1490, k)
            center = W * 0.5 + math.sin(k * 3.2 * math.pi + 0.4) * (135 + 225 * k)
            half_w = lerp(12, 92, k)
            d.line((center - half_w, ry, center + half_w, ry), fill=(255, 248, 232, int(135 * (1.0 - k * 0.45))), width=3)
        draw_mountains(d, 1550, 125, 1.9, 1.6 + t * 0.02, hill2)

    elif motif == "fortress":
        draw_glow_disc(overlay, W * 0.34, 960, 120, glow, 0.52)
        # Distant ridge
        draw_mountains(d, 1290, 120, 1.8, 0.3 + t * 0.01, hill1)
        # Stylized citadel ramparts & towers
        base = 1320
        wall_col = (*hex_rgb(pal["hill2"]), 255)
        d.rectangle((140, base - 160, 940, H), fill=wall_col)
        towers = [(185, 260, 96), (345, 320, 110), (545, 290, 104), (735, 245, 92)]
        for tx, th, tw in towers:
            d.rectangle((tx, base - th, tx + tw, base), fill=wall_col)
            # Battlements
            for bx in range(tx, tx + tw - 8, 22):
                d.rectangle((bx, base - th - 20, bx + 12, base - th), fill=wall_col)
            # Warm lit window slit
            d.rounded_rectangle((tx + tw // 2 - 7, base - th + 48, tx + tw // 2 + 7, base - th + 92), radius=6, fill=(*glow, 220))
        # Glowing water line below
        for j in range(10):
            wy = 1490 + j * 36
            off = math.sin(t * 0.9 + j * 0.9) * 28
            d.line((120 + off, wy, 960 + off, wy), fill=(*accent2, 55), width=4)

    elif motif == "stars":
        draw_glow_disc(overlay, W * 0.72, 470, 90, accent2, 0.35)
        # Constellation lines
        pts = [(210, 1020), (390, 940), (570, 1040), (760, 910), (880, 1015)]
        d.line(pts, fill=(*glow, 95), width=3)
        for i, (sx, sy) in enumerate(pts):
            pulse = 7 + 4 * math.sin(t * 2.2 + i * 1.1)
            d.ellipse((sx - pulse, sy - pulse, sx + pulse, sy + pulse), fill=(*glow, 235))
        # Gentle shooting star
        sp = (t * 0.22) % 1.0
        if sp < 0.32:
            k = sp / 0.32
            hx = lerp(120, 920, k)
            hy = lerp(820, 1140, k)
            d.line((hx - 120, hy - 48, hx, hy), fill=(255, 248, 228, int(200 * (1 - k))), width=4)
        draw_mountains(d, 1410, 185, 2.4, 1.2 + t * 0.015, hill1)
        draw_mountains(d, 1550, 115, 3.1, 2.6 + t * 0.02, hill2)

    elif motif == "lantern":
        for i in range(11):
            seed = ((i * 7919) % 100) / 100.0
            lx = 130 + seed * 820 + math.sin(t * 0.75 + i * 1.4) * 32
            ly = 1650 - ((t * (28 + (i % 4) * 9) + i * 145) % 920)
            sz = 20 + (i % 3) * 8
            draw_glow_disc(overlay, lx, ly, sz * 1.4, glow, 0.36)
            d.rounded_rectangle((lx - sz * 0.55, ly - sz * 0.75, lx + sz * 0.55, ly + sz * 0.75), radius=8, fill=(*glow, 235))
        draw_mountains(d, 1540, 120, 2.0, 0.7 + t * 0.02, hill2)

    elif motif == "rings":
        cx, cy = W / 2, 1170
        for i in range(6):
            p = (t * 0.28 + i / 6.0) % 1.0
            rr = 70 + p * 430
            a = int(175 * (1.0 - p))
            col = accent if i % 2 == 0 else accent2
            d.ellipse((cx - rr, cy - rr, cx + rr, cy + rr), outline=(*col, a), width=5)
        draw_glow_disc(overlay, cx, cy, 55, glow, 0.7)
        draw_mountains(d, 1545, 110, 2.5, 1.1 + t * 0.015, hill2)

    elif motif == "wave":
        draw_glow_disc(overlay, W * 0.5, 1020, 140, glow, 0.48)
        for layer in range(4):
            pts = [(0, H)]
            base = 1240 + layer * 95
            col = (*lerp_rgb(hex_rgb(pal["accent2"]), hex_rgb(pal["hill2"]), layer / 3.2), 205)
            for x in range(0, W + 24, 24):
                y = base + math.sin(x * 0.008 + t * (0.9 + layer * 0.22) + layer * 1.3) * (42 - layer * 5)
                pts.append((x, y))
            pts.append((W, H))
            d.polygon(pts, fill=col)

    elif motif == "peaks":
        draw_glow_disc(overlay, W * 0.5, 1010, 130, glow, 0.58)
        draw_mountains(d, 1295, 290, 2.8, 0.6 + t * 0.012, hill1)
        draw_mountains(d, 1455, 210, 3.6, 1.8 + t * 0.02, hill2)
        draw_mountains(d, 1620, 110, 2.2, 2.9 + t * 0.025, (8, 12, 20, 255))

    else:  # horizon
        draw_glow_disc(overlay, W * 0.5, 1210, 165, glow, 0.65)
        draw_mountains(d, 1330, 160, 2.0, 0.5 + t * 0.015, hill1)
        draw_mountains(d, 1495, 115, 2.7, 1.7 + t * 0.022, hill2)


def synthesize_audio(spec: dict[str, Any], duration: float, out_wav: Path) -> dict[str, Any]:
    mood_name = spec.get("mood", "relaxed").lower()
    mood = MOOD_PRESETS.get(mood_name, MOOD_PRESETS["relaxed"])
    n = int(round(duration * SR))
    t = np.arange(n, dtype=np.float64) / SR
    tau = 2.0 * math.pi

    bpm = mood["bpm"]
    beat_s = 60.0 / bpm
    bar_s = beat_s * 4.0
    chords = mood["chords"]

    left = np.zeros(n, dtype=np.float64)
    right = np.zeros(n, dtype=np.float64)

    # 1. Warm detuned stereo pad following the chord progression
    num_bars = int(math.ceil(duration / bar_s)) + 1
    for b in range(num_bars):
        chord = chords[b % len(chords)]
        start_s = b * bar_s
        i0 = int(start_s * SR)
        seg_n = min(int((bar_s + 0.6) * SR), n - i0)
        if seg_n <= 0:
            break
        ts = np.arange(seg_n, dtype=np.float64) / SR
        env = np.minimum(1.0, ts / 0.85) * np.minimum(1.0, (ts[-1] - ts) / 0.75)
        pad_l = np.zeros(seg_n, dtype=np.float64)
        pad_r = np.zeros(seg_n, dtype=np.float64)
        for j, hz in enumerate(chord):
            det = 0.0035 * (1 if j % 2 == 0 else -1)
            pad_l += np.sin(tau * hz * (1.0 - det) * ts) * (0.55 if j == 0 else 0.36)
            pad_r += np.sin(tau * hz * (1.0 + det) * ts) * (0.55 if j == 0 else 0.36)
        pad_l *= env * (mood["pad_gain"] / len(chord))
        pad_r *= env * (mood["pad_gain"] / len(chord))
        left[i0:i0 + seg_n] += pad_l
        right[i0:i0 + seg_n] += pad_r

        # Soft sub-bass root pulse
        bass_hz = chord[0] * 0.5
        bass_env = env * (1.0 - mood["pulse_depth"] * 0.5 * (1.0 - np.cos(tau * ts / beat_s)))
        bass = np.sin(tau * bass_hz * ts) * bass_env * mood["bass_gain"]
        left[i0:i0 + seg_n] += bass
        right[i0:i0 + seg_n] += bass

    # 2. Gentle plucked arpeggio (panned left/right)
    step_s = beat_s * (1.0 if mood_name in ("relaxed", "sad") else 0.5)
    num_steps = int(duration / step_s)
    pattern = [0, 2, 1, 3, 2, 1, 3, 0]
    for s in range(num_steps):
        st = s * step_s
        if st >= duration - 0.15:
            break
        chord = chords[int(st // bar_s) % len(chords)]
        hz = chord[pattern[s % len(pattern)] % len(chord)] * (2.0 if s % 8 in (3, 7) else 1.0)
        i0 = int(st * SR)
        seg_n = min(int(1.4 * SR), n - i0)
        if seg_n <= 0:
            break
        ts = np.arange(seg_n, dtype=np.float64) / SR
        env = np.minimum(1.0, ts / 0.012) * np.exp(-3.4 * ts)
        note = (np.sin(tau * hz * ts) + 0.22 * np.sin(tau * hz * 2.0 * ts)) * env * mood["arp_gain"]
        pan = 0.28 * math.sin(s * 0.9)
        left[i0:i0 + seg_n] += note * (1.0 - pan)
        right[i0:i0 + seg_n] += note * (1.0 + pan)

    # 3. Cut-aligned procedural SFX
    rng = np.random.default_rng(42)
    for shot in spec["shots"]:
        at = float(shot["start"])
        kind = shot.get("sfx", "chime")
        if kind == "none" or at >= duration - 0.05:
            continue
        i0 = int(at * SR)
        if kind == "chime":
            for j, hz in enumerate([523.25, 659.25, 783.99]):
                j0 = min(n, i0 + int(j * 0.06 * SR))
                seg_n = min(int(1.3 * SR), n - j0)
                if seg_n <= 0:
                    continue
                ts = np.arange(seg_n, dtype=np.float64) / SR
                env = np.minimum(1.0, ts / 0.01) * np.exp(-3.2 * ts)
                sig = np.sin(tau * hz * ts) * env * 0.065
                pan = -0.22 if j % 2 == 0 else 0.22
                left[j0:j0 + seg_n] += sig * (1.0 - pan)
                right[j0:j0 + seg_n] += sig * (1.0 + pan)
        elif kind == "whoosh":
            seg_n = min(int(0.55 * SR), n - i0)
            if seg_n > 0:
                ts = np.arange(seg_n, dtype=np.float64) / SR
                noise = rng.normal(0.0, 1.0, seg_n)
                # Smooth moving-average lowpass
                k = np.hanning(35)
                k /= k.sum()
                filt = np.convolve(noise, k, mode="same")
                env = np.sin(math.pi * ts / ts[-1]) ** 2
                sig = filt * env * 0.14
                left[i0:i0 + seg_n] += sig * 0.9
                right[i0:i0 + seg_n] += sig * 1.1
        elif kind == "pulse":
            seg_n = min(int(0.6 * SR), n - i0)
            if seg_n > 0:
                ts = np.arange(seg_n, dtype=np.float64) / SR
                phase = tau * (120.0 * ts + (52.0 - 120.0) * ts * ts / (2.0 * 0.6))
                sig = np.sin(phase) * np.exp(-7.5 * ts) * 0.22
                left[i0:i0 + seg_n] += sig
                right[i0:i0 + seg_n] += sig
        elif kind == "bloom":
            seg_n = min(int(1.8 * SR), n - i0)
            if seg_n > 0:
                ts = np.arange(seg_n, dtype=np.float64) / SR
                env = np.minimum(1.0, ts / 0.25) * np.exp(-2.1 * ts)
                sig = (np.sin(tau * 392.0 * ts) + 0.5 * np.sin(tau * 587.33 * ts)) * env * 0.075
                left[i0:i0 + seg_n] += sig
                right[i0:i0 + seg_n] += sig

    # 4. Gentle stereo feedback echo for lush atmosphere
    delay_l = int(0.36 * SR)
    delay_r = int(0.49 * SR)
    if delay_l < n:
        left[delay_l:] += right[:-delay_l] * 0.24
    if delay_r < n:
        right[delay_r:] += left[:-delay_r] * 0.22

    # 5. Master fade-in & fade-out
    fade_in = np.minimum(1.0, t / 0.45)
    fade_out = np.minimum(1.0, (duration - t) / 1.15)
    master = np.stack([left, right], axis=1) * (fade_in * fade_out)[:, None]
    peak = float(np.max(np.abs(master))) + 1e-9
    master = master * (0.85 / peak)

    raw_bytes = master.astype("<f4").tobytes()
    cmd = [
        "ffmpeg", "-hide_banner", "-loglevel", "error", "-y",
        "-f", "f32le", "-ar", str(SR), "-ac", "2", "-i", "-",
        "-af", f"loudnorm=I=-14:TP=-1.5:LRA=9,aresample={SR},apad,atrim=end_sample={n}",
        "-c:a", "pcm_s24le", str(out_wav),
    ]
    subprocess.run(cmd, input=raw_bytes, check=True)

    report = subprocess.run(
        ["ffmpeg", "-nostats", "-hide_banner", "-i", str(out_wav),
         "-af", "loudnorm=I=-14:TP=-1.5:LRA=9:print_format=json", "-f", "null", "-"],
        check=True, capture_output=True, text=True,
    ).stderr
    stats = json.JSONDecoder().raw_decode(report[report.rindex("{"):])[0]
    return {
        "mood": mood_name,
        "bpm": bpm,
        "integrated_lufs": float(stats["input_i"]),
        "true_peak_dbtp": float(stats["input_tp"]),
    }


def render_video(spec: dict[str, Any], out_mp4: Path, sheet_jpg: Path) -> dict[str, Any]:
    mood_name = spec.get("mood", "relaxed").lower()
    mood = MOOD_PRESETS.get(mood_name, MOOD_PRESETS["relaxed"])
    pal = dict(mood["palette"])
    if isinstance(spec.get("palette"), dict):
        pal.update(spec["palette"])

    duration = float(spec["duration"])
    total_frames = int(round(duration * FPS))
    shots = spec["shots"]
    fonts = find_fonts()
    bg_grad = make_gradient(hex_rgb(pal["bg_top"]), hex_rgb(pal["bg_bot"]))
    ink = hex_rgb(pal["ink"])
    muted = hex_rgb(pal["muted"])
    accent = hex_rgb(pal["accent"])
    accent2 = hex_rgb(pal["accent2"])

    with tempfile.TemporaryDirectory(prefix="aura-video-") as tmp:
        wav_path = Path(tmp) / "audio.wav"
        audio_info = synthesize_audio(spec, duration, wav_path)

        ff = subprocess.Popen(
            [
                "ffmpeg", "-hide_banner", "-loglevel", "error", "-y",
                "-f", "rawvideo", "-pix_fmt", "rgba", "-s", f"{W}x{H}",
                "-r", str(FPS), "-i", "-",
                "-i", str(wav_path),
                "-c:v", "libx264", "-preset", "medium", "-crf", "20",
                "-pix_fmt", "yuv420p", "-r", str(FPS),
                "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709",
                "-c:a", "aac", "-b:a", "192k", "-ar", str(SR), "-ac", "2",
                "-shortest", "-movflags", "+faststart",
                str(out_mp4),
            ],
            stdin=subprocess.PIPE,
            stderr=subprocess.PIPE,
        )
        assert ff.stdin is not None

        sheet_thumbs: list[Image.Image] = []
        sheet_targets = {
            int(round((float(s["start"]) + float(s["end"])) * 0.5 * FPS))
            for s in shots
        }

        for frame_idx in range(total_frames):
            t = frame_idx / FPS
            # Find active shot
            shot = shots[-1]
            shot_idx = len(shots) - 1
            for idx, s in enumerate(shots):
                if float(s["start"]) <= t < float(s["end"]):
                    shot = s
                    shot_idx = idx
                    break
            s_start = float(shot["start"])
            s_dur = max(0.01, float(shot["end"]) - s_start)
            u = clamp01((t - s_start) / s_dur)
            enter = ease_out(min(1.0, (t - s_start) / 0.55))
            exit_fade = clamp01((float(shot["end"]) - t) / 0.35)
            alpha_k = enter * exit_fade

            frame = bg_grad.copy()
            overlay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            draw_motif(overlay, shot.get("motif", "horizon"), t, u, pal)
            od = ImageDraw.Draw(overlay, "RGBA")
            draw_particles(od, t, hex_rgb(pal["glow"]), count=42)

            # Top safe progress rail
            od.rounded_rectangle((SAFE_L, 206, SAFE_R, 214), radius=4, fill=(255, 255, 255, 48))
            prog_x = SAFE_L + int((SAFE_R - SAFE_L) * (frame_idx / max(1, total_frames - 1)))
            od.rounded_rectangle((SAFE_L, 206, max(SAFE_L + 8, prog_x), 214), radius=4, fill=(*accent, 230))

            # Compute headline lines first so scrim card hugs content tightly
            headline = str(shot.get("headline", "")).upper()
            h_font = fonts["headline"]
            h_lines = wrap_text(od, headline, h_font, SAFE_R - SAFE_L - 92)
            if len(h_lines) > 2:
                h_font = fonts["headline_sm"]
                h_lines = wrap_text(od, headline, h_font, SAFE_R - SAFE_L - 92)[:2]

            # Subtle glassmorphic scrim behind upper text stack for guaranteed contrast
            scrim_y = 335 + int((1.0 - enter) * 28)
            scrim_h = 166 + len(h_lines) * 90
            scrim_col = pal["scrim"]
            od.rounded_rectangle(
                (SAFE_L, scrim_y, SAFE_R, scrim_y + scrim_h),
                radius=30,
                fill=(scrim_col[0], scrim_col[1], scrim_col[2], int(scrim_col[3] * alpha_k)),
                outline=(*accent, int(92 * alpha_k)),
                width=2,
            )

            # Eyebrow badge + shot counter
            eyebrow = str(shot.get("eyebrow", "")).upper()
            if eyebrow:
                od.text((SAFE_L + 46, scrim_y + 42), eyebrow, font=fonts["eyebrow"], fill=(*accent, int(255 * alpha_k)))
            counter = f"{shot_idx + 1:02d}/{len(shots):02d}"
            cb = od.textbbox((0, 0), counter, font=fonts["counter"])
            od.text((SAFE_R - 46 - (cb[2] - cb[0]), scrim_y + 44), counter, font=fonts["counter"], fill=(*muted, int(220 * alpha_k)))

            # Accent divider line
            line_w = int(120 * enter)
            od.rounded_rectangle((SAFE_L + 46, scrim_y + 90, SAFE_L + 46 + line_w, scrim_y + 96), radius=3, fill=(*accent2, int(235 * alpha_k)))

            # Headline (bold uppercase, max ~2 lines inside safe zone)
            hy = scrim_y + 122
            for line in h_lines:
                od.text((SAFE_L + 46, hy), line, font=h_font, fill=(*ink, int(255 * alpha_k)))
                hy += 86

            # Caption pill in lower-third safe zone (above y=1500)
            caption = str(shot.get("caption", "")).strip()
            if caption:
                c_lines = wrap_text(od, caption, fonts["caption"], SAFE_R - SAFE_L - 96)[:2]
                cap_h = 56 + len(c_lines) * 62
                cap_y = SAFE_B - cap_h - 32 + int((1.0 - enter) * 20)
                od.rounded_rectangle(
                    (SAFE_L, cap_y, SAFE_R, cap_y + cap_h),
                    radius=22,
                    fill=(scrim_col[0], scrim_col[1], scrim_col[2], int(185 * alpha_k)),
                )
                cy_txt = cap_y + 28
                for line in c_lines:
                    bb = od.textbbox((0, 0), line, font=fonts["caption"])
                    tx = (W - (bb[2] - bb[0])) // 2
                    od.text((tx, cy_txt), line, font=fonts["caption"], fill=(*ink, int(255 * alpha_k)))
                    cy_txt += 60

            composed = Image.alpha_composite(frame, overlay)
            ff.stdin.write(composed.tobytes())

            if frame_idx in sheet_targets:
                thumb = composed.convert("RGB").resize((270, 480), Image.Resampling.LANCZOS)
                sheet_thumbs.append(thumb)

        ff.stdin.close()
        stderr = ff.stderr.read().decode("utf-8", errors="replace") if ff.stderr else ""
        rc = ff.wait()
        if rc != 0:
            raise RuntimeError(f"ffmpeg failed (exit {rc}): {stderr}")

    # Build contact sheet
    if sheet_thumbs:
        cols = min(len(sheet_thumbs), 4)
        rows = math.ceil(len(sheet_thumbs) / cols)
        sheet = Image.new("RGB", (cols * 270 + (cols + 1) * 12, rows * 480 + (rows + 1) * 12), (10, 12, 18))
        for i, th in enumerate(sheet_thumbs):
            r, c = divmod(i, cols)
            sheet.paste(th, (12 + c * 282, 12 + r * 492))
        sheet.save(sheet_jpg, quality=90)

    # QA verification gates
    probe_raw = subprocess.check_output(
        [
            "ffprobe", "-v", "error", "-count_frames",
            "-show_entries", "format=duration:stream=codec_type,codec_name,width,height,pix_fmt,nb_read_frames,r_frame_rate,sample_rate,channels",
            "-of", "json", str(out_mp4),
        ],
        text=True,
    )
    probe = json.loads(probe_raw)
    vstream = next(s for s in probe["streams"] if s["codec_type"] == "video")
    astream = next(s for s in probe["streams"] if s["codec_type"] == "audio")
    decode_res = subprocess.run(["ffmpeg", "-v", "error", "-i", str(out_mp4), "-f", "null", "-"], capture_output=True, text=True)
    sha = hashlib.sha256(out_mp4.read_bytes()).hexdigest()

    v_frames = int(vstream.get("nb_read_frames", 0))
    actual_dur = float(probe["format"]["duration"])
    checks = {
        "resolution_1080x1920": vstream["width"] == W and vstream["height"] == H,
        "codec_h264_yuv420p": vstream["codec_name"] == "h264" and vstream["pix_fmt"] == "yuv420p",
        "audio_aac_48k_stereo": astream["codec_name"] == "aac" and int(astream["sample_rate"]) == SR and int(astream["channels"]) == 2,
        "exact_frames": v_frames == total_frames,
        "duration_match": abs(actual_dur - duration) <= 0.08,
        "full_decode_clean": decode_res.returncode == 0 and not decode_res.stderr.strip(),
        "loudness_ok": -15.5 <= audio_info["integrated_lufs"] <= -12.5 and audio_info["true_peak_dbtp"] <= -1.0,
    }
    return {
        "passed": all(checks.values()),
        "checks": checks,
        "video": str(out_mp4),
        "contact_sheet": str(sheet_jpg),
        "sha256": sha,
        "bytes": out_mp4.stat().st_size,
        "frames": v_frames,
        "duration_s": round(actual_dur, 3),
        "audio": audio_info,
    }


def main() -> int:
    ap = argparse.ArgumentParser(description="Aura Video — programmatic vertical Shorts engine")
    ap.add_argument("--spec", required=True, help="Path to beats.json")
    ap.add_argument("--out", required=True, help="Path to output master.mp4")
    args = ap.parse_args()

    spec_path = Path(args.spec).resolve()
    out_mp4 = Path(args.out).resolve()
    out_mp4.parent.mkdir(parents=True, exist_ok=True)
    sheet_jpg = out_mp4.parent / "contact_sheet.jpg"
    report_json = out_mp4.parent / "qa_report.json"

    spec = json.loads(spec_path.read_text(encoding="utf-8"))
    report = render_video(spec, out_mp4, sheet_jpg)
    report_json.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report, indent=2))
    return 0 if report["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
