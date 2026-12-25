"""
ORBIT 07 — Self-contained animated SVG generator for princevyas01/princevyas01.

Minimal static text — keeps only the name, essential labels, and verified data.

Hard rules enforced by this generator:
  - Pure CSS @keyframes only (ZERO SMIL, ZERO <script>, ZERO external URLs except xmlns).
  - Subsetted WOFF2 fonts & compressed raster backgrounds embedded as base64 data URIs.
  - Global reduced-motion rule in EVERY SVG:
        @media (prefers-reduced-motion: reduce) { * { animation: none !important; } }
  - Complete, readable first frame (t = 0) and reduced-motion state.
  - Shared tokens, geometry, and verified data imported from profile_data.py & build_plates.py.
  - Built-in XML, forbidden-tag/URL, and size-budget validation gate.

Usage:
    python scripts/build_motion.py --all
    python scripts/build_motion.py --only hero
"""

from __future__ import annotations

import argparse
import base64
import io
import math
import re
import subprocess
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

import numpy as np
from fontTools import subset as ft_subset
from fontTools.ttLib import TTFont
from PIL import Image

import profile_data as pd
import build_plates as bp

MOTION_DIR = pd.MOTION_DIR
MOTION_DIR.mkdir(parents=True, exist_ok=True)

FONTS_DIR = bp.FONTS_DIR
TMP_DIR = bp.TMP_DIR

BUDGETS = {
    "hero.svg": 600 * 1024,
    "rule.svg": 200 * 1024,
    "skill-atlas.svg": 200 * 1024,
    "benchmarks.svg": 200 * 1024,
    "footer.svg": 200 * 1024,
}


# ---------------------------------------------------------------------------
# Font resolution, WOFF2 subsetting & raster encoding
# ---------------------------------------------------------------------------
def ensure_fonts() -> dict[str, Path]:
    resolved: dict[str, Path] = {}
    FONTS_DIR.mkdir(parents=True, exist_ok=True)
    for key, filename in pd.FONT_FILES.items():
        local_path = FONTS_DIR / filename
        if not local_path.exists() or local_path.stat().st_size == 0:
            cmd = ["git", "-C", str(pd.PORTFOLIO_ROOT), "show", f"feat/optical-bench:public/fonts/{filename}"]
            local_path.write_bytes(subprocess.check_output(cmd))
        resolved[key] = local_path
    return resolved


def subset_font_b64(font_path: Path, text: str) -> str:
    uniq_text = "".join(sorted(set(text + " ")))
    options = ft_subset.Options()
    options.flavor = "woff2"
    options.layout_features = ["kern", "liga"]
    options.desubroutinize = True
    font = TTFont(str(font_path))
    subsetter = ft_subset.Subsetter(options=options)
    subsetter.populate(text=uniq_text)
    subsetter.subset(font)
    buf = io.BytesIO()
    font.flavor = "woff2"
    font.save(buf)
    return base64.b64encode(buf.getvalue()).decode("ascii")


def encode_raster_b64(src_png: Path, target_size: tuple[int, int], quality: int = 84) -> tuple[str, int]:
    im = Image.open(src_png).convert("RGB")
    if im.size != target_size:
        im = im.resize(target_size, Image.Resampling.LANCZOS)
    buf = io.BytesIO()
    im.save(buf, format="JPEG", quality=quality, optimize=True, progressive=False)
    raw = buf.getvalue()
    return base64.b64encode(raw).decode("ascii"), len(raw)


def xml_esc(s: str) -> str:
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;")


# ---------------------------------------------------------------------------
# Exact 3D pinhole projection matching build_plates.render_hero_bg()
# ---------------------------------------------------------------------------
def project_3d(pt: np.ndarray, vw: float = 1200.0, vh: float = 420.0) -> tuple[float, float]:
    aspect = vw / vh
    rel = pt - bp.HERO_CAM_POS
    denom = -rel[2]
    xx = (rel[0] / denom) * (-bp.HERO_RD_Z)
    yy_math = (rel[1] / denom) * (-bp.HERO_RD_Z)
    sx = (xx / aspect + 1.0) * 0.5 * vw
    sy = (1.0 - yy_math) * 0.5 * vh
    return float(sx), float(sy)


def is_occluded_by_planet(pt: np.ndarray) -> bool:
    rd = pt - bp.HERO_CAM_POS
    dist_pt = float(np.linalg.norm(rd))
    rd = rd / dist_pt
    oc = bp.HERO_CAM_POS - bp.HERO_PLANET_CENTER
    b = float(np.dot(oc, rd))
    c = float(np.dot(oc, oc) - bp.HERO_PLANET_RADIUS * bp.HERO_PLANET_RADIUS)
    disc = b * b - c
    if disc <= 0.0:
        return False
    t_hit = -b - math.sqrt(disc)
    return 0.0 < t_hit < dist_pt


def build_ring_basis() -> tuple[np.ndarray, np.ndarray]:
    n = bp.HERO_RING_NORMAL
    u = np.cross(n, np.array([1.0, 0.0, 0.0], dtype=np.float32))
    u /= np.linalg.norm(u)
    v = np.cross(n, u)
    return u, v


def ensure_bg(name: str, w: int, h: int, renderer) -> Path:
    bg_path = TMP_DIR / name
    if not bg_path.exists():
        renderer(w, h)
    return bg_path


# ---------------------------------------------------------------------------
# 1. assets/motion/hero.svg (< 600 KB) — Name, cycling role, live 3D orbit
# ---------------------------------------------------------------------------
def build_hero_svg(fonts: dict[str, Path]) -> Path:
    vw, vh = 1200.0, 420.0
    # Re-render cleanly at 2400x920 source and crop/scale gently into 1600x560 raster
    bg_png = ensure_bg("bg-hero.png", 2400, 920, bp.render_hero_bg)
    bg_b64, bg_bytes = encode_raster_b64(bg_png, (1600, 560), quality=84)

    ident = pd.IDENTITY
    p = pd.PALETTE
    cycles = ident["hero_cycles"]
    subtitle = "MMCOE · Pune"

    f_archivo = subset_font_b64(fonts["archivo"], ident["first_name"])
    f_italic = subset_font_b64(fonts["instrument_italic"], ident["last_name"])
    f_mono = subset_font_b64(fonts["mono_500"], " ".join([*cycles, subtitle]))

    # Note: bg-hero.png was rendered at 2400x920 (aspect 2.6087); stretched into 1200x420 via xMidYMid slice
    # Match exact projection aspect of bg-hero.png (2400/920) mapped into 1200x460 centered vertically at offset -20px
    u, v = build_ring_basis()
    sat_frames, trail_frames = [], []
    steps = 64
    start_deg = 148.0
    radius = 3.92

    def sample(deg: float) -> tuple[float, float, float]:
        rad = math.radians(deg)
        pt = bp.HERO_PLANET_CENTER + radius * (math.cos(rad) * u + math.sin(rad) * v)
        sx, sy_460 = project_3d(pt, 1200.0, 460.0)
        sy = sy_460 * (420.0 / 460.0)  # match resized 1600x560 image mapping
        if is_occluded_by_planet(pt):
            op = 0.0
        else:
            z_rel = float(pt[2] - bp.HERO_PLANET_CENTER[2])
            op = 0.48 + 0.52 * max(0.0, min(1.0, (z_rel + 1.4) / 2.8))
        return sx, sy, op

    for i in range(steps + 1):
        pct = (i / steps) * 100.0
        deg = start_deg + (i / steps) * 360.0
        sx, sy, op = sample(deg)
        sat_frames.append(f"      {pct:.2f}% {{ transform: translate({sx:.1f}px, {sy:.1f}px); opacity: {op:.2f}; }}")
        tx, ty, top = sample(deg - 6.5)
        trail_frames.append(f"      {pct:.2f}% {{ transform: translate({tx:.1f}px, {ty:.1f}px); opacity: {top * 0.42:.2f}; }}")

    init_x, init_y, init_op = sample(start_deg)

    # Ring sheen arc (radius 2.82)
    shimmer_segs, cur = [], []
    for i in range(121):
        rad = math.radians(-20.0 + i * 3.0)
        pt = bp.HERO_PLANET_CENTER + 2.82 * (math.cos(rad) * u + math.sin(rad) * v)
        if not is_occluded_by_planet(pt):
            sx, sy_460 = project_3d(pt, 1200.0, 460.0)
            cur.append((sx, sy_460 * (420.0 / 460.0)))
        elif cur:
            if len(cur) > 3:
                shimmer_segs.append("M " + " L ".join(f"{x:.1f},{y:.1f}" for x, y in cur))
            cur = []
    if len(cur) > 3:
        shimmer_segs.append("M " + " L ".join(f"{x:.1f},{y:.1f}" for x, y in cur))
    shimmer_d = " ".join(shimmer_segs)

    stars = [
        (560, 102, 1.25, "#dce9f5", 6.8, -0.4),
        (652, 74, 1.0, "#eef2f4", 9.2, -3.1),
        (742, 344, 1.15, "#f2d1ab", 7.9, -1.7),
        (1118, 168, 1.1, "#adcceb", 10.4, -5.2),
        (522, 314, 0.95, "#eef2f4", 8.6, -2.5),
    ]
    stars_svg = "\n".join(
        f'    <circle cx="{sx}" cy="{sy}" r="{r}" fill="{col}" class="twinkle" style="animation-duration:{dur}s;animation-delay:{dly}s"/>'
        for sx, sy, r, col, dur, dly in stars
    )

    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1200 420" width="100%" role="img" aria-label="Prince Vyas — Software Engineering, Applied AI, and Real-Time 3D Web. MMCOE, Pune.">
  <defs>
    <clipPath id="frameClip"><rect x="0.5" y="0.5" width="1199" height="419"/></clipPath>
    <linearGradient id="ringSheen" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="{p['cryo']}" stop-opacity="0"/>
      <stop offset="35%" stop-color="{p['cryo']}" stop-opacity="0.45"/>
      <stop offset="68%" stop-color="{p['copper']}" stop-opacity="0.58"/>
      <stop offset="100%" stop-color="{p['copper']}" stop-opacity="0"/>
    </linearGradient>
    <radialGradient id="satHalo" cx="50%" cy="50%" r="50%">
      <stop offset="0%" stop-color="#f4ebe2" stop-opacity="0.95"/>
      <stop offset="38%" stop-color="{p['copper']}" stop-opacity="0.52"/>
      <stop offset="100%" stop-color="{p['copper']}" stop-opacity="0"/>
    </radialGradient>
    <linearGradient id="readScrim" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="#05080f" stop-opacity="0.34"/>
      <stop offset="52%" stop-color="#05080f" stop-opacity="0.14"/>
      <stop offset="100%" stop-color="#05080f" stop-opacity="0"/>
    </linearGradient>
  </defs>

  <style>
    @font-face {{
      font-family: "Archivo";
      font-style: normal;
      font-weight: 100 900;
      src: url("data:font/woff2;base64,{f_archivo}") format("woff2");
    }}
    @font-face {{
      font-family: "Instrument Serif";
      font-style: italic;
      font-weight: 400;
      src: url("data:font/woff2;base64,{f_italic}") format("woff2");
    }}
    @font-face {{
      font-family: "IBM Plex Mono";
      font-style: normal;
      font-weight: 500;
      src: url("data:font/woff2;base64,{f_mono}") format("woff2");
    }}

    .f-display {{ font-family: "Archivo", sans-serif; font-weight: 700; }}
    .f-italic  {{ font-family: "Instrument Serif", Georgia, serif; font-style: italic; font-weight: 400; }}
    .f-mono-m  {{ font-family: "IBM Plex Mono", monospace; font-weight: 500; }}

    @keyframes satOrbit {{
{chr(10).join(sat_frames)}
    }}
    @keyframes trailOrbit {{
{chr(10).join(trail_frames)}
    }}
    @keyframes ringDrift {{
      0%, 100% {{ opacity: 0.14; transform: translate(0px, 0px); }}
      50%      {{ opacity: 0.34; transform: translate(4px, -2px); }}
    }}
    @keyframes starTwinkle {{
      0%, 100% {{ opacity: 0.20; }}
      50%      {{ opacity: 0.92; }}
    }}
    @keyframes cycle1 {{
      0%, 28%   {{ opacity: 1; transform: translateY(0px); }}
      33%, 94%  {{ opacity: 0; transform: translateY(-2px); }}
      100%      {{ opacity: 1; transform: translateY(0px); }}
    }}
    @keyframes cycle2 {{
      0%, 28%   {{ opacity: 0; transform: translateY(2px); }}
      33%, 61%  {{ opacity: 1; transform: translateY(0px); }}
      66%, 100% {{ opacity: 0; transform: translateY(-2px); }}
    }}
    @keyframes cycle3 {{
      0%, 61%   {{ opacity: 0; transform: translateY(2px); }}
      66%, 94%  {{ opacity: 1; transform: translateY(0px); }}
      100%      {{ opacity: 0; transform: translateY(-2px); }}
    }}

    .sat       {{ transform: translate({init_x:.1f}px, {init_y:.1f}px); opacity: {init_op:.2f}; animation: satOrbit 20s linear infinite; }}
    .sat-trail {{ transform: translate({init_x:.1f}px, {init_y:.1f}px); opacity: 0.36; animation: trailOrbit 20s linear infinite; }}
    .ring-shimmer {{ animation: ringDrift 22s ease-in-out infinite; }}
    .twinkle {{ animation: starTwinkle 8s ease-in-out infinite; }}
    .c1 {{ opacity: 1; animation: cycle1 12s ease-in-out infinite; }}
    .c2 {{ opacity: 0; animation: cycle2 12s ease-in-out infinite; }}
    .c3 {{ opacity: 0; animation: cycle3 12s ease-in-out infinite; }}

    @media (prefers-reduced-motion: reduce) {{
      * {{ animation: none !important; }}
    }}
  </style>

  <g clip-path="url(#frameClip)">
    <image href="data:image/jpeg;base64,{bg_b64}" x="0" y="0" width="1200" height="420" preserveAspectRatio="none"/>
    <rect x="0" y="0" width="660" height="420" fill="url(#readScrim)"/>

{stars_svg}

    <path d="{shimmer_d}" fill="none" stroke="url(#ringSheen)" stroke-width="1.5" stroke-linecap="round" class="ring-shimmer"/>

    <g class="sat-trail">
      <circle cx="0" cy="0" r="1.8" fill="{p['cryo']}"/>
    </g>
    <g class="sat">
      <circle cx="0" cy="0" r="10.5" fill="url(#satHalo)"/>
      <circle cx="0" cy="0" r="3.0" fill="#f4ebe2"/>
      <circle cx="0" cy="0" r="5.8" fill="none" stroke="{p['cryo']}" stroke-opacity="0.58" stroke-width="0.9"/>
    </g>

    <!-- Cycling mono discipline line (essential signal only) -->
    <line x1="60" y1="126" x2="92" y2="126" stroke="{p['copper']}" stroke-width="1.5"/>
    <g class="f-mono-m" font-size="16" letter-spacing="2.8" fill="{p['cryo']}">
      <text x="108" y="131.5" class="c1">{xml_esc(cycles[0])}</text>
      <text x="108" y="131.5" class="c2">{xml_esc(cycles[1])}</text>
      <text x="108" y="131.5" class="c3">{xml_esc(cycles[2])}</text>
    </g>

    <!-- Name -->
    <text x="56" y="236" class="f-display" font-size="108" letter-spacing="-4" fill="{p['text']}">{xml_esc(ident['first_name'])}<tspan dx="12" class="f-italic" font-size="120" letter-spacing="-1.4" fill="{p['text_warm']}">{xml_esc(ident['last_name'])}</tspan></text>

    <!-- Single quiet origin anchor -->
    <text x="60" y="286" class="f-mono-m" font-size="15" letter-spacing="1.6" fill="{p['muted']}">{xml_esc(subtitle)}</text>
  </g>

  <rect x="0.5" y="0.5" width="1199" height="419" fill="none" stroke="{p['line']}" stroke-width="1"/>
</svg>
"""
    out = MOTION_DIR / "hero.svg"
    out.write_text(svg, encoding="utf-8")
    print(f"Built {out.name}: {out.stat().st_size / 1024:.1f} KB (raster raw {bg_bytes / 1024:.1f} KB)")
    return out


# ---------------------------------------------------------------------------
# 2. assets/motion/rule.svg (< 5 KB) — Single copper pulse travelling line
# ---------------------------------------------------------------------------
def build_rule_svg() -> Path:
    p = pd.PALETTE
    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1200 20" width="100%" role="img" aria-hidden="true">
  <defs>
    <clipPath id="ruleClip"><rect x="0" y="0" width="1200" height="20"/></clipPath>
    <linearGradient id="pulseGrad" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="{p['copper']}" stop-opacity="0"/>
      <stop offset="50%" stop-color="{p['copper']}" stop-opacity="0.95"/>
      <stop offset="100%" stop-color="{p['copper']}" stop-opacity="0"/>
    </linearGradient>
  </defs>
  <style>
    @keyframes ruleSweep {{
      0%   {{ transform: translateX(-140px); opacity: 0; }}
      12%  {{ opacity: 1; }}
      88%  {{ opacity: 1; }}
      100% {{ transform: translateX(1200px); opacity: 0; }}
    }}
    .pulse {{
      transform: translateX(530px);
      opacity: 0.72;
      animation: ruleSweep 8s ease-in-out infinite;
    }}
    @media (prefers-reduced-motion: reduce) {{
      * {{ animation: none !important; }}
    }}
  </style>
  <g clip-path="url(#ruleClip)">
    <line x1="0" y1="10" x2="1200" y2="10" stroke="{p['line']}" stroke-width="1"/>
    <line x1="600" y1="5" x2="600" y2="15" stroke="{p['copper']}" stroke-opacity="0.65" stroke-width="1.2"/>
    <rect x="0" y="8.8" width="140" height="2.4" rx="1.2" fill="url(#pulseGrad)" class="pulse"/>
  </g>
</svg>
"""
    out = MOTION_DIR / "rule.svg"
    out.write_text(svg, encoding="utf-8")
    print(f"Built {out.name}: {out.stat().st_size / 1024:.1f} KB")
    return out


# ---------------------------------------------------------------------------
# 3. assets/motion/skill-atlas.svg (< 200 KB) — Turning rings, upright labels
# ---------------------------------------------------------------------------
def build_skill_atlas_svg(fonts: dict[str, Path]) -> Path:
    p = pd.PALETTE
    bands = pd.SKILL_BANDS

    # Minimal clean band summaries (no boilerplate codes or footnotes)
    clean_bands = [
        ("Frontend & Mobile", "#83bec5", "React · Next.js · TypeScript · Flutter · Dart · Tailwind"),
        ("3D, Graphics & UI", "#d98d5e", "Three.js · WebGL · WebGPU/TSL · GSAP · PyQt5 · Win32"),
        ("Backend, Data & AI", "#eef2f4", "Python · FastAPI · PyTorch · Keras · llama.cpp · SQL · C++"),
        ("Exploring", "#e2b27c", "Web3 · dApps · AI Agents · WebGPU / TSL"),
    ]

    cx, cy = 246.0, 232.0
    # 12 crisp representative upright labels placed outside moving ticks so zero overlap occurs
    upright_nodes = [
        (68,  -128, "React", "#83bec5"),
        (68,   28,  "Flutter", "#83bec5"),
        (114, -52,  "Three.js", "#d98d5e"),
        (114, 146,  "PyQt5", "#d98d5e"),
        (158, -158, "Python", "#eef2f4"),
        (158, -94,  "PyTorch", "#eef2f4"),
        (158,  -8,  "FastAPI", "#eef2f4"),
        (158,  84,  "SQLite", "#eef2f4"),
        (198, -32,  "Web3", "#e2b27c"),
        (198, 122,  "WebGPU", "#e2b27c"),
    ]

    all_text = " ".join([
        *[t for t, _, _ in clean_bands],
        *[s for _, _, s in clean_bands],
        *[lbl for _, _, lbl, _ in upright_nodes],
        "Stack",
    ])
    f_archivo = subset_font_b64(fonts["archivo"], "Stack")
    f_mono4 = subset_font_b64(fonts["mono_400"], all_text)
    f_mono5 = subset_font_b64(fonts["mono_500"], " ".join(t for t, _, _ in clean_bands))

    # Build rotating ring tick groups (pure CSS rotate around exact cx,cy)
    def tick_arc_svg(r: float, count: int, color: str, dash: str = "", extra_dots: tuple[float, ...] = ()) -> str:
        parts = []
        dash_attr = f' stroke-dasharray="{dash}"' if dash else ""
        parts.append(f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="none" stroke="{color}" stroke-opacity="0.38" stroke-width="1.15"{dash_attr}/>')
        for k in range(count):
            ang = math.radians((360.0 / count) * k)
            x1, y1 = cx + (r - 4) * math.cos(ang), cy + (r - 4) * math.sin(ang)
            x2, y2 = cx + (r + 4) * math.cos(ang), cy + (r + 4) * math.sin(ang)
            parts.append(f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" stroke="{color}" stroke-opacity="0.48" stroke-width="1"/>')
        for deg in extra_dots:
            ang = math.radians(deg)
            dx, dy = cx + r * math.cos(ang), cy + r * math.sin(ang)
            parts.append(f'<circle cx="{dx:.1f}" cy="{dy:.1f}" r="3.4" fill="{color}"/>')
        return "\n      ".join(parts)

    # Static upright node markers + readable horizontal labels
    labels_svg = []
    for r, deg, lbl, col in upright_nodes:
        ang = math.radians(deg)
        x = cx + r * math.cos(ang)
        y = cy + r * math.sin(ang)
        anchor = "start" if math.cos(ang) >= 0 else "end"
        lx = x + (10 if anchor == "start" else -10)
        ly = y + 4
        # Small dark pill backing behind label for effortless legibility over rotating lines
        est_w = len(lbl) * 7.6 + 8
        rx = lx - 4 if anchor == "start" else lx - est_w + 4
        labels_svg.append(
            f'    <circle cx="{x:.1f}" cy="{y:.1f}" r="3.2" fill="{col}"/>\n'
            f'    <rect x="{rx:.1f}" y="{ly-11:.1f}" width="{est_w:.1f}" height="15" rx="2" fill="{p["bg"]}" fill-opacity="0.88"/>\n'
            f'    <text x="{lx:.1f}" y="{ly:.1f}" text-anchor="{anchor}" class="f-mono" font-size="11.5" fill="{p["text"]}">{xml_esc(lbl)}</text>'
        )

    # Right-side 4 sequential highlight bands (all readable at t=0, one softly accented at a time)
    bands_svg = []
    y0 = 114
    for idx, (title, col, items) in enumerate(clean_bands):
        by = y0 + idx * 78
        bands_svg.append(f"""    <g>
      <line x1="518" y1="{by}" x2="1152" y2="{by}" stroke="{p['line']}" stroke-width="1"/>
      <rect x="518" y="{by + 16}" width="3" height="44" fill="{col}" class="band-bar b{idx+1}"/>
      <circle cx="536" cy="{by + 30}" r="3.8" fill="{col}"/>
      <text x="550" y="{by + 34.5}" class="f-mono-m" font-size="14" letter-spacing="0.4" fill="{p['text']}">{xml_esc(title)}</text>
      <text x="550" y="{by + 58}" class="f-mono" font-size="12.5" fill="{p['muted']}">{xml_esc(items)}</text>
      <rect x="518" y="{by}" width="634" height="78" fill="{col}" class="band-tint b{idx+1}"/>
    </g>""")
    bands_svg.append(f'    <line x1="518" y1="{y0 + 4*78}" x2="1152" y2="{y0 + 4*78}" stroke="{p["line"]}" stroke-width="1"/>')

    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1200 460" width="100%" role="img" aria-label="Skill atlas: Frontend and Mobile, 3D Graphics and UI, Backend Data and AI, and active exploration in Web3, dApps, AI Agents, and WebGPU/TSL.">
  <style>
    @font-face {{
      font-family: "Archivo";
      font-style: normal;
      font-weight: 100 900;
      src: url("data:font/woff2;base64,{f_archivo}") format("woff2");
    }}
    @font-face {{
      font-family: "IBM Plex Mono";
      font-style: normal;
      font-weight: 400;
      src: url("data:font/woff2;base64,{f_mono4}") format("woff2");
    }}
    @font-face {{
      font-family: "IBM Plex Mono";
      font-style: normal;
      font-weight: 500;
      src: url("data:font/woff2;base64,{f_mono5}") format("woff2");
    }}

    .f-display {{ font-family: "Archivo", sans-serif; font-weight: 600; }}
    .f-mono    {{ font-family: "IBM Plex Mono", monospace; font-weight: 400; }}
    .f-mono-m  {{ font-family: "IBM Plex Mono", monospace; font-weight: 500; }}

    @keyframes spinCW  {{ from {{ transform: rotate(0deg); }} to {{ transform: rotate(360deg); }} }}
    @keyframes spinCCW {{ from {{ transform: rotate(0deg); }} to {{ transform: rotate(-360deg); }} }}

    .ring1 {{ transform-origin: {cx}px {cy}px; animation: spinCW 22s linear infinite; }}
    .ring2 {{ transform-origin: {cx}px {cy}px; animation: spinCCW 24s linear infinite; }}
    .ring3 {{ transform-origin: {cx}px {cy}px; animation: spinCW 24s linear infinite; }}
    .ring4 {{ transform-origin: {cx}px {cy}px; animation: spinCCW 24s linear infinite; }}

    /* Sequential band highlight: 16s loop (4s each). Band 1 active at t=0 */
    @keyframes hi1 {{ 0%, 22% {{ opacity: 1; }} 27%, 95% {{ opacity: 0.28; }} 100% {{ opacity: 1; }} }}
    @keyframes hi2 {{ 0%, 22% {{ opacity: 0.28; }} 27%, 47% {{ opacity: 1; }} 52%, 100% {{ opacity: 0.28; }} }}
    @keyframes hi3 {{ 0%, 47% {{ opacity: 0.28; }} 52%, 72% {{ opacity: 1; }} 77%, 100% {{ opacity: 0.28; }} }}
    @keyframes hi4 {{ 0%, 72% {{ opacity: 0.28; }} 77%, 95% {{ opacity: 1; }} 100% {{ opacity: 0.28; }} }}

    @keyframes tint1 {{ 0%, 22% {{ opacity: 0.06; }} 27%, 95% {{ opacity: 0; }} 100% {{ opacity: 0.06; }} }}
    @keyframes tint2 {{ 0%, 22% {{ opacity: 0; }} 27%, 47% {{ opacity: 0.06; }} 52%, 100% {{ opacity: 0; }} }}
    @keyframes tint3 {{ 0%, 47% {{ opacity: 0; }} 52%, 72% {{ opacity: 0.06; }} 77%, 100% {{ opacity: 0; }} }}
    @keyframes tint4 {{ 0%, 72% {{ opacity: 0; }} 77%, 95% {{ opacity: 0.06; }} 100% {{ opacity: 0; }} }}

    .band-bar.b1 {{ opacity: 1;    animation: hi1 16s ease-in-out infinite; }}
    .band-bar.b2 {{ opacity: 0.28; animation: hi2 16s ease-in-out infinite; }}
    .band-bar.b3 {{ opacity: 0.28; animation: hi3 16s ease-in-out infinite; }}
    .band-bar.b4 {{ opacity: 0.28; animation: hi4 16s ease-in-out infinite; }}
    .band-tint.b1 {{ opacity: 0.06; animation: tint1 16s ease-in-out infinite; }}
    .band-tint.b2 {{ opacity: 0;    animation: tint2 16s ease-in-out infinite; }}
    .band-tint.b3 {{ opacity: 0;    animation: tint3 16s ease-in-out infinite; }}
    .band-tint.b4 {{ opacity: 0;    animation: tint4 16s ease-in-out infinite; }}

    @media (prefers-reduced-motion: reduce) {{
      * {{ animation: none !important; }}
    }}
  </style>

  <rect x="0.5" y="0.5" width="1199" height="459" fill="{p['bg']}" stroke="{p['line']}" stroke-width="1"/>
  <line x1="478" y1="0" x2="478" y2="460" stroke="{p['line']}" stroke-width="1"/>

  <!-- Crosshair axes -->
  <line x1="36" y1="{cy}" x2="456" y2="{cy}" stroke="{p['line']}" stroke-width="1"/>
  <line x1="{cx}" y1="22" x2="{cx}" y2="442" stroke="{p['line']}" stroke-width="1"/>

  <!-- Slowly turning concentric orbital rings & ticks -->
  <g class="ring1">
    {tick_arc_svg(68, 6, "#83bec5", extra_dots=(20, 200))}
  </g>
  <g class="ring2">
    {tick_arc_svg(114, 8, "#d98d5e", extra_dots=(110, 290))}
  </g>
  <g class="ring3">
    {tick_arc_svg(158, 12, "#eef2f4", extra_dots=(40, 220))}
  </g>
  <g class="ring4">
    {tick_arc_svg(198, 12, "#e2b27c", dash="4 8", extra_dots=(75, 255))}
  </g>

  <!-- Core origin marker -->
  <circle cx="{cx}" cy="{cy}" r="14" fill="{p['bg_soft']}" stroke="{p['line']}" stroke-width="1.2"/>
  <circle cx="{cx}" cy="{cy}" r="3.4" fill="{p['copper']}"/>

  <!-- Upright static labels (never rotated) -->
{chr(10).join(labels_svg)}

  <!-- Right heading & sequential band ledger -->
  <text x="518" y="84" class="f-display" font-size="36" letter-spacing="-1.2" fill="{p['text']}">Stack</text>
{chr(10).join(bands_svg)}
</svg>
"""
    out = MOTION_DIR / "skill-atlas.svg"
    out.write_text(svg, encoding="utf-8")
    print(f"Built {out.name}: {out.stat().st_size / 1024:.1f} KB")
    return out


# ---------------------------------------------------------------------------
# 4. assets/motion/benchmarks.svg (< 200 KB) — Bars at full value + light sweep
# ---------------------------------------------------------------------------
def build_benchmarks_svg(fonts: dict[str, Path]) -> Path:
    p = pd.PALETTE
    bm = pd.BENCHMARKS

    fw = bm["farmwatch"]
    lstm_rows = [
        ("Parameters", "4,577,088", p["text"]),
        ("BPE Vocab", "8,000", p["text"]),
        ("Perplexity", "11.22", p["copper"]),
        ("Next-Token", "46.29%", p["cryo"]),
    ]
    ver_rows = [
        ("SpinWave", "71 / 71", p["cryo"]),
        ("FarmWatch", "28 / 28", p["cryo"]),
        ("PromptWars", "Top 400", p["copper"]),
        ("CGPA", "8.59 / 7.76", p["text"]),
    ]

    all_mono = " ".join([
        "FarmWatch AI", "LSTM v3", "Verified",
        "Accuracy", "Macro F1", "27.10%", "67.29%", "21.74%", "66.52%",
        "0%", "50%", "100%",
        *[k + " " + v for k, v, _ in lstm_rows],
        *[k + " " + v for k, v, _ in ver_rows],
        "Scratch CNN", "MobileNetV3",
    ])
    f_archivo = subset_font_b64(fonts["archivo"], "FarmWatch AI LSTM v3 Verified")
    f_mono4 = subset_font_b64(fonts["mono_400"], all_mono)
    f_mono5 = subset_font_b64(fonts["mono_500"], all_mono)

    # Track geometry (left col)
    bx = 138.0
    bw = 248.0

    def kv_svg(rows: list[tuple[str, str, str]], x_left: float, x_right: float, y_start: float) -> str:
        out_lines = []
        for i, (k, v, col) in enumerate(rows):
            ry = y_start + i * 50
            out_lines.append(
                f'    <text x="{x_left}" y="{ry}" class="f-mono" font-size="13.5" fill="{p["muted"]}">{xml_esc(k)}</text>\n'
                f'    <text x="{x_right}" y="{ry}" text-anchor="end" class="f-mono-m" font-size="16.5" fill="{col}">{xml_esc(v)}</text>\n'
                f'    <line x1="{x_left}" y1="{ry + 16}" x2="{x_right}" y2="{ry + 16}" stroke="{p["line"]}" stroke-width="1"/>'
            )
        return "\n".join(out_lines)

    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1200 320" width="100%" role="img" aria-label="Verified benchmarks: FarmWatch AI Scratch CNN 27.10% to MobileNetV3 67.29% accuracy and 21.74% to 66.52% macro F1; LSTM v3 4,577,088 params and 11.22 perplexity; SpinWave 71/71 and FarmWatch 28/28 tests, Top 400 PromptWars, CGPA 8.59 / 7.76.">
  <defs>
    <clipPath id="clipFw1"><rect x="40" y="96" width="420" height="78"/></clipPath>
    <clipPath id="clipFw2"><rect x="40" y="186" width="420" height="78"/></clipPath>
    <clipPath id="clipLstm"><rect x="498" y="84" width="318" height="206"/></clipPath>
    <clipPath id="clipVer"><rect x="854" y="84" width="306" height="206"/></clipPath>
    <linearGradient id="sweepCryo" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="{p['cryo']}" stop-opacity="0"/>
      <stop offset="50%" stop-color="{p['cryo']}" stop-opacity="0.22"/>
      <stop offset="100%" stop-color="{p['cryo']}" stop-opacity="0"/>
    </linearGradient>
    <linearGradient id="sweepCopper" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="{p['copper']}" stop-opacity="0"/>
      <stop offset="50%" stop-color="{p['copper']}" stop-opacity="0.24"/>
      <stop offset="100%" stop-color="{p['copper']}" stop-opacity="0"/>
    </linearGradient>
  </defs>

  <style>
    @font-face {{
      font-family: "Archivo";
      font-style: normal;
      font-weight: 100 900;
      src: url("data:font/woff2;base64,{f_archivo}") format("woff2");
    }}
    @font-face {{
      font-family: "IBM Plex Mono";
      font-style: normal;
      font-weight: 400;
      src: url("data:font/woff2;base64,{f_mono4}") format("woff2");
    }}
    @font-face {{
      font-family: "IBM Plex Mono";
      font-style: normal;
      font-weight: 500;
      src: url("data:font/woff2;base64,{f_mono5}") format("woff2");
    }}

    .f-display {{ font-family: "Archivo", sans-serif; font-weight: 600; }}
    .f-mono    {{ font-family: "IBM Plex Mono", monospace; font-weight: 400; }}
    .f-mono-m  {{ font-family: "IBM Plex Mono", monospace; font-weight: 500; }}

    /* Sequential light sweep across the 4 comparisons (14s loop; led by FarmWatch 27.10% -> 67.29%) */
    @keyframes sweep1 {{
      0%         {{ transform: translateX(-120px); opacity: 0; }}
      4%         {{ opacity: 1; }}
      22%        {{ transform: translateX(460px); opacity: 0; }}
      100%       {{ transform: translateX(460px); opacity: 0; }}
    }}
    @keyframes sweep2 {{
      0%, 24%    {{ transform: translateX(-120px); opacity: 0; }}
      29%        {{ opacity: 1; }}
      47%        {{ transform: translateX(460px); opacity: 0; }}
      100%       {{ transform: translateX(460px); opacity: 0; }}
    }}
    @keyframes sweep3 {{
      0%, 49%    {{ transform: translateX(-120px); opacity: 0; }}
      54%        {{ opacity: 1; }}
      72%        {{ transform: translateX(360px); opacity: 0; }}
      100%       {{ transform: translateX(360px); opacity: 0; }}
    }}
    @keyframes sweep4 {{
      0%, 74%    {{ transform: translateX(-120px); opacity: 0; }}
      79%        {{ opacity: 1; }}
      97%        {{ transform: translateX(360px); opacity: 0; }}
      100%       {{ transform: translateX(360px); opacity: 0; }}
    }}

    .sw1 {{ opacity: 0; animation: sweep1 14s ease-in-out infinite; }}
    .sw2 {{ opacity: 0; animation: sweep2 14s ease-in-out infinite; }}
    .sw3 {{ opacity: 0; animation: sweep3 14s ease-in-out infinite; }}
    .sw4 {{ opacity: 0; animation: sweep4 14s ease-in-out infinite; }}

    @media (prefers-reduced-motion: reduce) {{
      * {{ animation: none !important; }}
    }}
  </style>

  <rect x="0.5" y="0.5" width="1199" height="319" fill="{p['bg']}" stroke="{p['line']}" stroke-width="1"/>
  <line x1="474" y1="36" x2="474" y2="286" stroke="{p['line']}" stroke-width="1"/>
  <line x1="834" y1="36" x2="834" y2="286" stroke="{p['line']}" stroke-width="1"/>

  <!-- Column 1: FarmWatch AI -->
  <text x="40" y="64" class="f-display" font-size="24" letter-spacing="-0.6" fill="{p['text']}">FarmWatch AI</text>
  <line x1="40" y1="78" x2="446" y2="78" stroke="{p['line']}" stroke-width="1"/>

  <!-- Accuracy bars (FULL value from frame 0) -->
  <text x="40" y="112" class="f-mono-m" font-size="11.5" letter-spacing="1.4" fill="{p['cryo']}">ACCURACY</text>
  <text x="40" y="136" class="f-mono" font-size="12" fill="{p['muted_2']}">Scratch CNN</text>
  <rect x="{bx}" y="122" width="{bw}" height="18" fill="#101824"/>
  <rect x="{bx}" y="122" width="{bw * 0.2710:.1f}" height="18" fill="#4f5f6d"/>
  <text x="446" y="136" text-anchor="end" class="f-mono" font-size="13.5" fill="{p['muted']}">27.10%</text>

  <text x="40" y="162" class="f-mono" font-size="12" fill="{p['text']}">MobileNetV3</text>
  <rect x="{bx}" y="148" width="{bw}" height="18" fill="#101824"/>
  <rect x="{bx}" y="148" width="{bw * 0.6729:.1f}" height="18" fill="{p['cryo']}"/>
  <text x="446" y="162" text-anchor="end" class="f-mono-m" font-size="13.5" fill="{p['text']}">67.29%</text>

  <!-- Macro F1 bars (FULL value from frame 0) -->
  <text x="40" y="202" class="f-mono-m" font-size="11.5" letter-spacing="1.4" fill="{p['copper']}">MACRO F1</text>
  <text x="40" y="226" class="f-mono" font-size="12" fill="{p['muted_2']}">Scratch CNN</text>
  <rect x="{bx}" y="212" width="{bw}" height="18" fill="#101824"/>
  <rect x="{bx}" y="212" width="{bw * 0.2174:.1f}" height="18" fill="#4f5f6d"/>
  <text x="446" y="226" text-anchor="end" class="f-mono" font-size="13.5" fill="{p['muted']}">21.74%</text>

  <text x="40" y="252" class="f-mono" font-size="12" fill="{p['text']}">MobileNetV3</text>
  <rect x="{bx}" y="238" width="{bw}" height="18" fill="#101824"/>
  <rect x="{bx}" y="238" width="{bw * 0.6652:.1f}" height="18" fill="{p['copper']}"/>
  <text x="446" y="252" text-anchor="end" class="f-mono-m" font-size="13.5" fill="{p['text']}">66.52%</text>

  <!-- Axis ticks -->
  <line x1="{bx}" y1="268" x2="{bx + bw}" y2="268" stroke="{p['line']}" stroke-width="1"/>
  <text x="{bx}" y="284" class="f-mono" font-size="10.5" fill="{p['muted_2']}">0%</text>
  <text x="{bx + bw/2}" y="284" text-anchor="middle" class="f-mono" font-size="10.5" fill="{p['muted_2']}">50%</text>
  <text x="{bx + bw}" y="284" text-anchor="end" class="f-mono" font-size="10.5" fill="{p['muted_2']}">100%</text>

  <!-- Column 2: LSTM v3 -->
  <text x="502" y="64" class="f-display" font-size="24" letter-spacing="-0.6" fill="{p['text']}">LSTM v3</text>
  <line x1="502" y1="78" x2="806" y2="78" stroke="{p['line']}" stroke-width="1"/>
{kv_svg(lstm_rows, 502, 806, 118)}

  <!-- Column 3: Verified -->
  <text x="862" y="64" class="f-display" font-size="24" letter-spacing="-0.6" fill="{p['text']}">Verified</text>
  <line x1="862" y1="78" x2="1160" y2="78" stroke="{p['line']}" stroke-width="1"/>
{kv_svg(ver_rows, 862, 1160, 118)}

  <!-- Sequential subtle light sweeps -->
  <g clip-path="url(#clipFw1)"><rect x="40" y="96" width="110" height="78" fill="url(#sweepCryo)" class="sw1"/></g>
  <g clip-path="url(#clipFw2)"><rect x="40" y="186" width="110" height="78" fill="url(#sweepCopper)" class="sw2"/></g>
  <g clip-path="url(#clipLstm)"><rect x="498" y="84" width="110" height="206" fill="url(#sweepCryo)" class="sw3"/></g>
  <g clip-path="url(#clipVer)"><rect x="854" y="84" width="110" height="206" fill="url(#sweepCopper)" class="sw4"/></g>
</svg>
"""
    out = MOTION_DIR / "benchmarks.svg"
    out.write_text(svg, encoding="utf-8")
    print(f"Built {out.name}: {out.stat().st_size / 1024:.1f} KB")
    return out


# ---------------------------------------------------------------------------
# 5. assets/motion/footer.svg (< 200 KB) — Planetary limb + fading waveform
# ---------------------------------------------------------------------------
def build_footer_svg(fonts: dict[str, Path]) -> Path:
    bg_png = ensure_bg("bg-footer.png", 2400, 300, bp.render_footer_bg)
    bg_b64, bg_bytes = encode_raster_b64(bg_png, (1400, 175), quality=82)

    p = pd.PALETTE
    name = "Prince Vyas"
    f_italic = subset_font_b64(fonts["instrument_italic"], name)

    # Delicate harmonic transmission waveform (vertical hairline bars gently fading/returning)
    bars = []
    bar_count = 45
    span = 620.0
    x_start = 600.0 - span / 2.0
    for i in range(bar_count):
        t = (i / (bar_count - 1)) * 2.0 - 1.0  # -1..1
        env = math.exp(-3.1 * t * t)
        h = 4.0 + 26.0 * env * (0.45 + 0.55 * abs(math.sin(i * 0.62)))
        bx = x_start + (i / (bar_count - 1)) * span
        by = 104.0 - h / 2.0
        col = p["copper"] if abs(t) < 0.24 else p["cryo"]
        delay = -(i * 0.19) % 8.0
        bars.append(
            f'    <line x1="{bx:.1f}" y1="{by:.1f}" x2="{bx:.1f}" y2="{by + h:.1f}" '
            f'stroke="{col}" stroke-width="1.35" stroke-linecap="round" '
            f'class="wave-bar" style="animation-delay:{delay:.2f}s"/>'
        )

    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1200 156" width="100%" role="img" aria-label="Prince Vyas — transmission waveform over planetary limb">
  <defs>
    <clipPath id="footClip"><rect x="0.5" y="0.5" width="1199" height="155"/></clipPath>
  </defs>
  <style>
    @font-face {{
      font-family: "Instrument Serif";
      font-style: italic;
      font-weight: 400;
      src: url("data:font/woff2;base64,{f_italic}") format("woff2");
    }}
    .f-italic {{ font-family: "Instrument Serif", Georgia, serif; font-style: italic; font-weight: 400; }}

    @keyframes waveFade {{
      0%, 100% {{ opacity: 0.22; }}
      50%      {{ opacity: 0.88; }}
    }}
    .wave-bar {{
      opacity: 0.58;
      animation: waveFade 9s ease-in-out infinite;
    }}
    @media (prefers-reduced-motion: reduce) {{
      * {{ animation: none !important; }}
    }}
  </style>

  <g clip-path="url(#footClip)">
    <image href="data:image/jpeg;base64,{bg_b64}" x="0" y="0" width="1200" height="156" preserveAspectRatio="xMidYMid slice"/>
    <text x="600" y="60" text-anchor="middle" class="f-italic" font-size="38" fill="{p['text_warm']}">{xml_esc(name)}</text>
{chr(10).join(bars)}
  </g>
  <rect x="0.5" y="0.5" width="1199" height="155" fill="none" stroke="{p['line']}" stroke-width="1"/>
</svg>
"""
    out = MOTION_DIR / "footer.svg"
    out.write_text(svg, encoding="utf-8")
    print(f"Built {out.name}: {out.stat().st_size / 1024:.1f} KB (raster raw {bg_bytes / 1024:.1f} KB)")
    return out


# ---------------------------------------------------------------------------
# Strict automated SVG compliance gate
# ---------------------------------------------------------------------------
def validate_svg(path: Path) -> list[str]:
    errors: list[str] = []
    raw = path.read_text(encoding="utf-8")
    size = path.stat().st_size
    budget = BUDGETS.get(path.name, 200 * 1024)

    if size > budget:
        errors.append(f"Size {size/1024:.1f} KB exceeds budget {budget/1024:.0f} KB")

    try:
        root = ET.fromstring(raw)
    except ET.ParseError as e:
        errors.append(f"Invalid XML: {e}")
        return errors

    forbidden_tags = {"script", "foreignObject", "animate", "animateTransform", "animateMotion", "set"}
    for elem in root.iter():
        tag = elem.tag.split("}")[-1]
        if tag in forbidden_tags:
            errors.append(f"Forbidden tag <{tag}>")

    cleaned = raw.replace('xmlns="http://www.w3.org/2000/svg"', "")
    ext_hits = re.findall(r"https?://[^\s\"'<>)]+", cleaned)
    if ext_hits:
        errors.append(f"External URL(s) found: {ext_hits[:3]}")
    if "@import" in raw:
        errors.append("Forbidden @import rule found")
    if "prefers-reduced-motion: reduce" not in raw:
        errors.append("Missing @media (prefers-reduced-motion: reduce) rule")

    for elem in root.iter():
        for attr in ("href", "{http://www.w3.org/1999/xlink}href", "src"):
            val = elem.attrib.get(attr)
            if val and not val.startswith("data:") and not val.startswith("#"):
                errors.append(f"Non-embedded resource ref: {attr}={val}")

    return errors


def main() -> None:
    parser = argparse.ArgumentParser()
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--all", action="store_true")
    group.add_argument("--only", choices=["hero", "rule", "skill-atlas", "benchmarks", "footer"])
    args = parser.parse_args()

    fonts = ensure_fonts()
    targets = ["hero", "rule", "skill-atlas", "benchmarks", "footer"] if (args.all or not args.only) else [args.only]
    builders = {
        "hero": lambda: build_hero_svg(fonts),
        "rule": build_rule_svg,
        "skill-atlas": lambda: build_skill_atlas_svg(fonts),
        "benchmarks": lambda: build_benchmarks_svg(fonts),
        "footer": lambda: build_footer_svg(fonts),
    }

    failed = False
    for name in targets:
        path = builders[name]()
        errs = validate_svg(path)
        if errs:
            failed = True
            print(f"FAIL {path.name}:")
            for e in errs:
                print(f"  - {e}")
        else:
            print(f"PASS {path.name:18s} {path.stat().st_size / 1024:6.1f} KB  (XML OK, 0 scripts, 0 ext URLs, reduced-motion OK)")

    if failed:
        sys.exit(1)


if __name__ == "__main__":
    main()
