"""
ORBIT 07 — Publication-grade GitHub profile plate generator for Prince Vyas.

Generates:
  1. assets/plate-01-hero.png        (2400x920)  Ray-traced gas giant + satin-copper Cassini rings + ORBIT 07 typography
  2. assets/plate-02-projects.jpg    (skipped in favor of 4 dedicated crisp archival plates below)
  3. assets/plate-03-skill-atlas.png (2400x900)  Polar astrolabe star chart (SKILL_RINGS) + hairline spec ledger
  4. assets/plate-04-benchmarks.png  (2400x540)  Tufte-grade FarmWatch benchmark chart + LSTM v3 + Verification ledger
  5. assets/plate-05-rule.svg        (1200x20)   Architectural hairline section divider with copper vernier notch
  6. assets/plate-06-footer.png      (2400x300)  Ray-traced planetary limb eclipse + colophon
  7. assets/projects/plate-farmwatch.jpg   Real FarmWatch UI + 11-class confusion matrix + Grad-CAM inset
  8. assets/projects/plate-story.jpg       Real Story Generator UI + real LSTM loss curve
  9. assets/projects/plate-mobile.jpg      Real Offline PDF Reader architecture + real Nudge 2.0 dark screens
 10. assets/projects/plate-web.jpg         Real LexiGuard + CarbonLens + StadiumPulse AI triptych

Dependencies: numpy, pillow, playwright (with local Chrome).
Self-hosted fonts read from SCRATCH_FONTS (extracted from feat/optical-bench:public/fonts).
"""

from __future__ import annotations

import base64
import math
import os
import sys
from pathlib import Path

import numpy as np
from PIL import Image
from playwright.sync_api import sync_playwright

import profile_data as pd

ROOT = pd.PORTFOLIO_ROOT
OUT_DIR = pd.ASSETS_DIR
PROJ_OUT = pd.PROJECTS_OUT_DIR
SRC_PROJ = ROOT / "public" / "projects"
SCRATCH = Path(r"C:\Users\Prince\.gemini\antigravity\brain\08190f4a-5521-467e-a3f7-8361ce58c51c\scratch")
FONTS_DIR = SCRATCH / "fonts"
TMP_DIR = SCRATCH / "orbit07_tmp"

OUT_DIR.mkdir(parents=True, exist_ok=True)
PROJ_OUT.mkdir(parents=True, exist_ok=True)
TMP_DIR.mkdir(parents=True, exist_ok=True)

# Shared camera & planet geometry (imported by build_motion.py for exact 3D-projected orbit!)
HERO_CAM_POS = np.array([0.0, 0.0, 6.2], dtype=np.float32)
HERO_RD_Z = -2.15
HERO_PLANET_CENTER = np.array([2.95, 0.08, -0.55], dtype=np.float32)
HERO_PLANET_RADIUS = 1.48
HERO_RING_NORMAL = np.array([0.24, 0.90, 0.36], dtype=np.float32)
HERO_RING_NORMAL /= np.linalg.norm(HERO_RING_NORMAL)
HERO_RING_INNER = 1.92
HERO_RING_OUTER = 3.65


# ---------------------------------------------------------------------------
# Fast vectorized fBM noise (periodic-free value noise in NumPy)
# ---------------------------------------------------------------------------
def _hash2(ix: np.ndarray, iy: np.ndarray, seed: int) -> np.ndarray:
    n = (ix.astype(np.int64) * 374761393 + iy.astype(np.int64) * 668265263 + seed * 1442695041) & 0xFFFFFFFF
    n = ((n ^ (n >> 13)) * 1274126177) & 0xFFFFFFFF
    n = n ^ (n >> 16)
    return n.astype(np.float32) / np.float32(0xFFFFFFFF)


def value_noise(x: np.ndarray, y: np.ndarray, seed: int = 11) -> np.ndarray:
    ix = np.floor(x).astype(np.int64)
    iy = np.floor(y).astype(np.int64)
    fx = (x - ix).astype(np.float32)
    fy = (y - iy).astype(np.float32)
    ux = fx * fx * (3.0 - 2.0 * fx)
    uy = fy * fy * (3.0 - 2.0 * fy)
    a = _hash2(ix, iy, seed)
    b = _hash2(ix + 1, iy, seed)
    c = _hash2(ix, iy + 1, seed)
    d = _hash2(ix + 1, iy + 1, seed)
    return a + (b - a) * ux + (c - a) * uy + (a - b - c + d) * ux * uy


def fbm(x: np.ndarray, y: np.ndarray, octaves: int = 5, seed: int = 7) -> np.ndarray:
    total = np.zeros_like(x, dtype=np.float32)
    amp = 0.5
    freq = 1.0
    for i in range(octaves):
        total += amp * value_noise(x * freq, y * freq, seed + i * 31)
        freq *= 2.07
        amp *= 0.48
    return total


def smoothstep(edge0: float, edge1: float, x: np.ndarray) -> np.ndarray:
    t = np.clip((x - edge0) / (edge1 - edge0 + 1e-8), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def add_starfield(img: np.ndarray, rng: np.random.Generator, count: int = 900, bright_count: int = 6) -> np.ndarray:
    h, w, _ = img.shape
    # Spectral palette matching ORBIT 07: blue-white -> pure white -> warm gold -> pale copper
    palette = np.array([
        [0.64, 0.78, 0.94],
        [0.78, 0.86, 0.95],
        [0.93, 0.94, 0.96],
        [0.96, 0.88, 0.74],
        [0.92, 0.74, 0.58],
    ], dtype=np.float32)
    weights = np.array([0.22, 0.28, 0.28, 0.14, 0.08])

    xs = rng.uniform(0, w - 1, count)
    ys = rng.uniform(0, h - 1, count)
    # Power-law brightness distribution (many faint dust stars, few crisp primaries)
    mags = rng.power(0.18, count).astype(np.float32) * 0.85 + 0.06
    sigmas = 0.55 + mags * 0.65
    cols = palette[rng.choice(len(palette), count, p=weights)]

    for i in range(count):
        cx, cy = xs[i], ys[i]
        r = int(math.ceil(sigmas[i] * 3.0))
        x0, x1 = max(0, int(cx) - r), min(w, int(cx) + r + 1)
        y0, y1 = max(0, int(cy) - r), min(h, int(cy) + r + 1)
        gx, gy = np.meshgrid(np.arange(x0, x1, dtype=np.float32), np.arange(y0, y1, dtype=np.float32))
        d2 = (gx - cx) ** 2 + (gy - cy) ** 2
        g = np.exp(-d2 / (2.0 * sigmas[i] * sigmas[i])) * mags[i]
        img[y0:y1, x0:x1] += g[:, :, None] * cols[i]

    # Keep the bottom-rail & topbar quiet; place bright stars inside main optical field
    for i in range(bright_count):
        cx = rng.uniform(w * 0.42, w * 0.94)
        cy = rng.uniform(h * 0.14, h * 0.80)
        col = palette[rng.choice([0, 1, 2, 3])]
        r = 16
        x0, x1 = max(0, int(cx) - r), min(w, int(cx) + r + 1)
        y0, y1 = max(0, int(cy) - r), min(h, int(cy) + r + 1)
        gx, gy = np.meshgrid(np.arange(x0, x1, dtype=np.float32), np.arange(y0, y1, dtype=np.float32))
        dx, dy = gx - cx, gy - cy
        core = np.exp(-(dx * dx + dy * dy) / 2.2) * 0.95
        halo = np.exp(-(dx * dx + dy * dy) / 28.0) * 0.16
        spike = (np.exp(-np.abs(dy) / 0.65) * np.exp(-np.abs(dx) / 6.5)
                 + np.exp(-np.abs(dx) / 0.65) * np.exp(-np.abs(dy) / 6.5)) * 0.24
        img[y0:y1, x0:x1] += (core + halo + spike)[:, :, None] * col
    return img


# ---------------------------------------------------------------------------
# 1. Ray-traced ORBIT 07 Gas Giant + Shadowed Satin-Copper Cassini Rings
# ---------------------------------------------------------------------------
def render_hero_bg(w: int = 2400, h: int = 920) -> Path:
    rng = np.random.default_rng(707)
    aspect = w / h
    yy, xx = np.meshgrid(np.linspace(-1.0, 1.0, h, dtype=np.float32),
                         np.linspace(-aspect, aspect, w, dtype=np.float32), indexing="ij")

    # Deep obsidian-navy base (exact ORBIT 07 void)
    base = np.zeros((h, w, 3), dtype=np.float32)
    base[:, :, 0] = 0.020
    base[:, :, 1] = 0.028
    base[:, :, 2] = 0.044

    # Subtle large-scale dust & nebula wisps (very restrained — museum dark, not neon!)
    n1 = fbm(xx * 0.9 + 2.1, yy * 1.1 - 0.8, octaves=5, seed=13)
    n2 = fbm(xx * 1.4 - 3.4, yy * 1.2 + 1.5, octaves=4, seed=41)
    cryo = smoothstep(0.32, 0.82, n1)
    warm = smoothstep(0.45, 0.86, n2) * smoothstep(0.0, 1.2, xx + 0.6)
    base += cryo[:, :, None] * np.array([0.020, 0.046, 0.068], dtype=np.float32) * 0.85
    base += warm[:, :, None] * np.array([0.056, 0.029, 0.016], dtype=np.float32) * 0.72

    # Milky Way diagonal very faint haze sweeping behind the planet
    band = np.exp(-((yy - xx * 0.34 + 0.12) ** 2) / 0.22)
    base += band[:, :, None] * (0.45 + 0.55 * n1[:, :, None]) * np.array([0.022, 0.032, 0.048], dtype=np.float32)

    # Starfield BEFORE planet/rings so body properly occludes stars
    base = add_starfield(base, rng, count=1150, bright_count=7)

    # Camera & ray setup
    cam_pos = np.array([0.0, 0.0, 6.2], dtype=np.float32)
    rd = np.stack([xx, -yy, np.full_like(xx, -2.15)], axis=-1)
    rd /= np.linalg.norm(rd, axis=-1, keepdims=True)

    # Focal gas giant positioned cleanly at right third
    p_center = np.array([2.95, 0.08, -0.55], dtype=np.float32)
    p_radius = 1.48

    # Tilted ring & axial normal (matches ORBIT 07 subtle elegance)
    ring_n = np.array([0.24, 0.90, 0.36], dtype=np.float32)
    ring_n /= np.linalg.norm(ring_n)
    # Build orthonormal basis on ring plane
    ref = np.array([1.0, 0.0, 0.0], dtype=np.float32)
    u_axis = np.cross(ring_n, ref)
    u_axis /= np.linalg.norm(u_axis)
    v_axis = np.cross(ring_n, u_axis)

    light = np.array([-0.68, 0.52, 0.52], dtype=np.float32)
    light /= np.linalg.norm(light)

    # Sphere intersection
    oc = cam_pos - p_center
    b = np.sum(oc * rd, axis=-1)
    c = float(np.dot(oc, oc) - p_radius * p_radius)
    disc = b * b - c
    hit_sphere = disc > 0.0
    t_sphere = np.where(hit_sphere, -b - np.sqrt(np.maximum(disc, 0.0)), 1e6)
    hit_sphere = hit_sphere & (t_sphere > 0.0)

    # Ring plane intersection
    inner_r, outer_r = 1.92, 3.65
    den = np.sum(rd * ring_n, axis=-1)
    valid_den = np.abs(den) > 1e-4
    t_ring = np.where(valid_den, np.sum((p_center - cam_pos) * ring_n, axis=-1) / np.where(valid_den, den, 1.0), -1.0)
    rp = cam_pos + rd * t_ring[:, :, None] - p_center
    rad = np.linalg.norm(rp, axis=-1)
    hit_ring = (t_ring > 0.0) & (rad >= inner_r) & (rad <= outer_r)

    def eval_ring(rad_arr: np.ndarray, rp_arr: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
        rn = (rad_arr - inner_r) / (outer_r - inner_r)
        # Multi-frequency ringlets + authentic Cassini & Encke divisions
        broad = 0.55 + 0.45 * np.sin(rn * 19.0 + 0.6)
        fine = 0.66 + 0.34 * np.sin(rn * 92.0) * np.cos(rn * 37.0)
        micro = 0.85 + 0.15 * np.sin(rn * 220.0 + 1.4)
        cassini = 1.0 - 0.90 * np.exp(-((rn - 0.61) ** 2) / 0.00055)
        encke = 1.0 - 0.72 * np.exp(-((rn - 0.86) ** 2) / 0.00014)
        inner_fade = smoothstep(0.0, 0.09, rn)
        outer_fade = 1.0 - smoothstep(0.91, 1.0, rn)
        # B-ring brightest, C-ring delicate translucent
        c_dim = 0.34 + 0.66 * smoothstep(0.10, 0.28, rn)
        alpha = np.clip(inner_fade * outer_fade * cassini * encke * (0.48 + 0.52 * broad) * c_dim * 0.74, 0.0, 0.88)

        # Satin-copper + cryo-slate mineral palette (exact ORBIT 07 signature)
        cool_ring = np.array([0.36, 0.52, 0.58], dtype=np.float32)
        warm_ring = np.array([0.84, 0.60, 0.41], dtype=np.float32)
        ivory_ring = np.array([0.88, 0.83, 0.76], dtype=np.float32)
        mix1 = np.clip(0.25 + 0.65 * broad * fine, 0.0, 1.0)[:, :, None]
        col = cool_ring * (1.0 - mix1) + warm_ring * mix1
        col = col * (0.85 + 0.25 * micro[:, :, None]) + ivory_ring * (0.14 * np.exp(-((rn - 0.46) ** 2) / 0.015))[:, :, None]

        # Planet shadow cast accurately onto ring plane!
        to_l = light
        bp = np.sum(rp_arr * to_l, axis=-1)
        cp = np.sum(rp_arr * rp_arr, axis=-1) - p_radius * p_radius
        sd = bp * bp - cp
        in_shadow = (bp < 0.0) & (sd > 0.0)
        penumbra = np.where(in_shadow, smoothstep(0.0, 0.14, np.sqrt(np.maximum(sd, 0.0))), 0.0)
        shadow_mul = 1.0 - 0.90 * penumbra
        col *= shadow_mul[:, :, None] * 0.92
        return col, alpha

    # Shade far ring (behind planet)
    far_mask = hit_ring & (t_ring > t_sphere)
    ring_col, ring_alpha = eval_ring(rad, rp)
    if np.any(far_mask):
        a = ring_alpha[far_mask][:, None]
        base[far_mask] = base[far_mask] * (1.0 - a) + ring_col[far_mask] * a

    # Shade planet sphere
    if np.any(hit_sphere):
        hp = cam_pos + rd * t_sphere[:, :, None]
        n = (hp - p_center) / p_radius
        # Rotate into planet's tilted axial frame for zonal bands
        lat = np.sum(n * ring_n, axis=-1)
        lon = np.arctan2(np.sum(n * v_axis, axis=-1), np.sum(n * u_axis, axis=-1))

        turb = fbm(lon * 2.2 + lat * 1.4, lat * 6.5 + 0.3, octaves=5, seed=29)
        turb2 = fbm(lon * 4.8 - turb * 1.4, lat * 11.0, octaves=4, seed=97)
        bands = 0.5 + 0.5 * np.sin((lat + (turb - 0.5) * 0.11) * 18.0)
        fine_bands = 0.5 + 0.5 * np.cos((lat + (turb2 - 0.5) * 0.05) * 42.0)

        # Muted deep-slate, mineral steel, ivory haze, and subtle copper equatorial storm belts
        dark_band = np.array([0.07, 0.11, 0.15], dtype=np.float32)
        mid_band = np.array([0.16, 0.24, 0.29], dtype=np.float32)
        copper_belt = np.array([0.48, 0.31, 0.20], dtype=np.float32)
        albedo = dark_band * (1.0 - bands[:, :, None]) + mid_band * bands[:, :, None]
        eq_weight = (np.exp(-((lat - 0.12) ** 2) / 0.045) * fine_bands * 0.72
                     + np.exp(-((lat + 0.28) ** 2) / 0.025) * (1.0 - bands) * 0.45)[:, :, None]
        albedo = albedo * (1.0 - eq_weight) + copper_belt * eq_weight

        # Subtle ring shadow cast onto the planet surface!
        # Trace ray toward light to intersect ring plane
        dl = float(np.dot(light, ring_n))
        if abs(dl) > 1e-4:
            rel_hp = hp - p_center
            tl = -np.sum(rel_hp * ring_n, axis=-1) / dl
            pr = rel_hp + tl[:, :, None] * light
            pr_rad = np.linalg.norm(pr, axis=-1)
            pr_n = (pr_rad - inner_r) / (outer_r - inner_r)
            on_ring = (tl > 0.0) & (pr_rad >= inner_r) & (pr_rad <= outer_r)
            r_gap = 1.0 - 0.88 * np.exp(-((pr_n - 0.61) ** 2) / 0.0007)
            r_shad = np.where(on_ring, 0.56 * r_gap * smoothstep(0.0, 0.08, pr_n) * (1.0 - smoothstep(0.92, 1.0, pr_n)), 0.0)
        else:
            r_shad = np.zeros_like(lat)

        ndotl = np.maximum(np.sum(n * light, axis=-1), 0.0)
        # Soft Lommel-Seeliger-like gas giant terminator rolloff
        lit = np.power(ndotl, 0.82) * (1.0 - r_shad * 0.72)
        view = -rd
        ndotv = np.maximum(np.sum(n * view, axis=-1), 0.0)
        rim = np.power(1.0 - ndotv, 3.6)

        lit_col = albedo * (0.045 + 1.38 * lit[:, :, None])
        # Cryo atmospheric Fresnel + grazing copper solar rim
        atmo = (np.array([0.26, 0.52, 0.60], dtype=np.float32) * (rim * (0.28 + 0.72 * ndotl))[:, :, None] * 0.78
                + np.array([0.88, 0.56, 0.34], dtype=np.float32) * (np.power(1.0 - ndotv, 5.2) * ndotl)[:, :, None] * 0.55)
        planet_col = lit_col + atmo
        # Clean edge anti-aliasing across outer rim
        edge_aa = smoothstep(0.0, 0.06, np.sqrt(np.maximum(disc, 0.0)))
        hm = hit_sphere
        base[hm] = base[hm] * (1.0 - edge_aa[hm, None]) + planet_col[hm] * edge_aa[hm, None]

    # Subtle atmospheric halo bleed around planet silhouette
    dist_c = np.linalg.norm(np.stack([xx - 1.38, -yy - 0.04], axis=-1), axis=-1)
    # Use approximate projected center for a delicate cryo backlight halo
    proj_c = p_center - cam_pos
    scr_cx = (proj_c[0] / (-proj_c[2])) * 2.15
    scr_cy = (proj_c[1] / (-proj_c[2])) * 2.15
    d_halo = np.sqrt((xx - scr_cx) ** 2 + (-yy - scr_cy) ** 2)
    halo = np.exp(-((d_halo - 0.45) ** 2) / 0.14) * (~hit_sphere).astype(np.float32) * 0.045
    base += halo[:, :, None] * np.array([0.30, 0.56, 0.64], dtype=np.float32)

    # Shade near ring (in front of planet)
    near_mask = hit_ring & (t_ring <= t_sphere)
    if np.any(near_mask):
        a = ring_alpha[near_mask][:, None]
        base[near_mask] = base[near_mask] * (1.0 - a) + ring_col[near_mask] * a

    # Left-side editorial reading scrim so crisp typography has effortless contrast
    scrim = smoothstep(0.95, -0.55, xx) * 0.52
    base *= (1.0 - scrim[:, :, None])

    # Gentle edge vignette + delicate photographic grain
    vig = 1.0 - 0.24 * np.clip((xx / aspect) ** 2 * 0.5 + yy ** 2 * 0.55, 0.0, 1.0)
    base *= vig[:, :, None]
    grain = rng.normal(0.0, 0.0085, base.shape).astype(np.float32)
    base = np.clip(base + grain, 0.0, 1.0)

    # Subtle ACES-ish filmic rolloff
    out = np.clip((base * (2.51 * base + 0.03)) / (base * (2.43 * base + 0.59) + 0.14), 0.0, 1.0)
    out = np.power(out, 1.0 / 1.06)
    img_u8 = (out * 255.0 + 0.5).astype(np.uint8)
    path = TMP_DIR / "bg-hero.png"
    Image.fromarray(img_u8, "RGB").save(path)
    return path


# ---------------------------------------------------------------------------
# 2. Ray-traced Planetary Limb Eclipse Footer
# ---------------------------------------------------------------------------
def render_footer_bg(w: int = 2400, h: int = 300) -> Path:
    rng = np.random.default_rng(909)
    yy, xx = np.meshgrid(np.linspace(0.0, 1.0, h, dtype=np.float32),
                         np.linspace(-1.0, 1.0, w, dtype=np.float32), indexing="ij")

    img = np.zeros((h, w, 3), dtype=np.float32)
    img[:, :, 0] = 0.022
    img[:, :, 1] = 0.032
    img[:, :, 2] = 0.049

    img = add_starfield(img, rng, count=420, bright_count=3)

    # Large curved planetary limb rising beneath the bottom edge
    curve_y = 0.72 + 0.34 * (xx * xx)
    above = yy < curve_y
    dist = curve_y - yy
    # Sharp thin atmospheric scatter band (cool cryo blue -> grazing copper solar glow center)
    warm_center = np.exp(-(xx ** 2) / 0.18)
    atmo_thin = np.exp(-np.maximum(dist, 0.0) / 0.018) * above
    atmo_wide = np.exp(-np.maximum(dist, 0.0) / 0.16) * above
    cool = np.array([0.24, 0.50, 0.58], dtype=np.float32)
    copper = np.array([0.92, 0.62, 0.38], dtype=np.float32)
    rim_col = cool * (1.0 - warm_center[:, :, None] * 0.78) + copper * (warm_center[:, :, None] * 0.78)

    img += rim_col * (atmo_thin[:, :, None] * 1.15 + atmo_wide[:, :, None] * 0.24)
    # Dark solid planet body below limb
    below = smoothstep(-0.008, 0.008, yy - curve_y)
    body_col = np.array([0.018, 0.025, 0.038], dtype=np.float32)
    img = img * (1.0 - below[:, :, None]) + body_col * below[:, :, None]

    grain = rng.normal(0.0, 0.006, img.shape).astype(np.float32)
    img = np.clip(img + grain, 0.0, 1.0)
    path = TMP_DIR / "bg-footer.png"
    Image.fromarray((img * 255.0 + 0.5).astype(np.uint8), "RGB").save(path)
    return path


def font_face_css() -> str:
    def f_uri(name: str) -> str:
        return (FONTS_DIR / name).as_uri()
    return f"""
    @font-face {{
      font-family: "Archivo";
      font-style: normal;
      font-weight: 100 900;
      src: url("{f_uri('archivo-latin-wght-normal.woff2')}") format("woff2");
    }}
    @font-face {{
      font-family: "Source Serif 4";
      font-style: normal;
      font-weight: 200 900;
      src: url("{f_uri('source-serif-4-latin-wght-normal.woff2')}") format("woff2");
    }}
    @font-face {{
      font-family: "Instrument Serif";
      font-style: italic;
      font-weight: 400;
      src: url("{f_uri('instrument-serif-latin-400-italic.woff2')}") format("woff2");
    }}
    @font-face {{
      font-family: "IBM Plex Mono";
      font-style: normal;
      font-weight: 400;
      src: url("{f_uri('ibm-plex-mono-latin-400-normal.woff2')}") format("woff2");
    }}
    @font-face {{
      font-family: "IBM Plex Mono";
      font-style: normal;
      font-weight: 500;
      src: url("{f_uri('ibm-plex-mono-latin-500-normal.woff2')}") format("woff2");
    }}
    """


def base_tokens_css() -> str:
    return """
    :root {
      --bg: #070b12;
      --bg-soft: #0c131f;
      --text: #eef2f4;
      --muted: #98a6b2;
      --muted-2: #6d7d8b;
      --line: rgba(180, 205, 218, 0.16);
      --line-strong: rgba(180, 205, 218, 0.30);
      --copper: #d98d5e;
      --cryo: #83bec5;
      --display: "Archivo", sans-serif;
      --serif: "Source Serif 4", Georgia, serif;
      --italic: "Instrument Serif", Georgia, serif;
      --mono: "IBM Plex Mono", monospace;
    }
    * { box-sizing: border-box; margin: 0; padding: 0; }
    body {
      background: var(--bg);
      color: var(--text);
      font-family: var(--display);
      -webkit-font-smoothing: antialiased;
      overflow: hidden;
    }
    """


def build_hero_html(bg_path: Path) -> str:
    return f"""<!doctype html><html><head><meta charset="utf-8"><style>
    {font_face_css()}
    {base_tokens_css()}
    .plate {{
      position: relative;
      width: 2400px; height: 920px;
      background: url("{bg_path.as_uri()}") center/cover no-repeat;
      border: 1px solid var(--line);
      overflow: hidden;
    }}
    /* Delicate optical margin rules */
    .topbar {{
      position: absolute; top: 0; left: 0; right: 0; height: 96px;
      display: flex; align-items: center; justify-content: space-between;
      padding: 0 92px;
      border-bottom: 1px solid rgba(180, 205, 218, 0.13);
      font-family: var(--mono); font-size: 19px; letter-spacing: 0.19em;
      color: var(--muted);
    }}
    .brand {{ display: flex; align-items: center; gap: 18px; color: var(--text); }}
    .mark {{
      display: inline-flex; align-items: center; justify-content: center;
      width: 44px; height: 44px; border: 1px solid var(--line-strong);
      font-size: 17px; font-weight: 500; letter-spacing: 0.08em; color: var(--text);
    }}
    .brand b {{ color: var(--copper); font-weight: 500; }}
    .coords {{ display: flex; gap: 36px; align-items: center; }}
    .coords span:first-child {{ color: var(--cryo); }}

    /* Faint astronomical crosshair framing the ray-traced gas giant */
    .reticle {{
      position: absolute; left: 1290px; top: 132px; width: 920px; height: 676px;
      pointer-events: none;
    }}

    .copy {{
      position: absolute; left: 92px; top: 212px; width: 1120px;
    }}
    .eyebrow {{
      display: flex; align-items: center; gap: 18px;
      font-family: var(--mono); font-size: 19px; letter-spacing: 0.22em;
      color: var(--cryo); margin-bottom: 42px;
    }}
    .eyebrow i {{ display: inline-block; width: 42px; height: 1px; background: var(--copper); }}
    h1 {{
      font-size: 162px; line-height: 0.91; letter-spacing: -0.042em;
      font-weight: 700; color: var(--text); margin-bottom: 34px;
    }}
    h1 em {{
      font-family: var(--italic); font-style: italic; font-weight: 400;
      letter-spacing: -0.015em; font-size: 176px; color: #f4ebe2;
      padding-left: 10px;
    }}
    .lead {{
      font-family: var(--serif); font-size: 32px; font-weight: 300; line-height: 1.46;
      color: #c2ccd4; max-width: 960px; letter-spacing: -0.005em;
    }}
    .lead strong {{ color: var(--text); font-weight: 500; }}

    .bottom-rail {{
      position: absolute; bottom: 0; left: 0; right: 0; height: 108px;
      display: grid; grid-template-columns: 1.15fr 0.9fr 0.9fr 1.1fr;
      padding: 0 92px; align-items: center;
      border-top: 1px solid rgba(180, 205, 218, 0.13);
      font-family: var(--mono);
    }}
    .rail-item {{ display: flex; flex-direction: column; gap: 6px; }}
    .rail-item small {{ font-size: 15px; letter-spacing: 0.2em; color: var(--muted-2); }}
    .rail-item span {{ font-size: 20px; letter-spacing: 0.08em; color: var(--text); }}
    .rail-item.status span {{ color: var(--copper); }}
    </style></head><body>
    <div class="plate">
      <div class="topbar">
        <div class="brand"><span class="mark">PV</span><span>ORBIT <b>07</b></span></div>
        <div class="coords"><span>MMCOE · PUNE, IN</span><span>18°31′ N · 73°51′ E</span><span>EPOCH J2026.9</span></div>
      </div>

      <!-- Subtle optical telemetry annotation overlaid cleanly on the gas giant -->
      <svg class="reticle" viewBox="0 0 920 676" fill="none" xmlns="http://www.w3.org/2000/svg">
        <g stroke="rgba(180,205,218,0.22)" stroke-width="1">
          <path d="M 16 44 L 16 16 L 44 16" />
          <path d="M 904 44 L 904 16 L 876 16" />
          <path d="M 16 632 L 16 660 L 44 660" />
          <path d="M 904 632 L 904 660 L 876 660" />
          <line x1="608" y1="202" x2="688" y2="54" stroke="rgba(217,141,94,0.52)" />
          <line x1="688" y1="54" x2="884" y2="54" stroke="rgba(217,141,94,0.52)" />
        </g>
        <circle cx="608" cy="202" r="3.8" fill="#d98d5e" />
        <text x="884" y="42" text-anchor="end" fill="#98a6b2" font-family="IBM Plex Mono" font-size="14" letter-spacing="2">SATIN-COPPER RING</text>
        <text x="884" y="75" text-anchor="end" fill="#6d7d8b" font-family="IBM Plex Mono" font-size="13" letter-spacing="1.6">INC. 21.4° · SECTOR 07</text>
        <text x="34" y="644" fill="#6d7d8b" font-family="IBM Plex Mono" font-size="13" letter-spacing="1.8">PLATE 01 · RAY-TRACED ORBIT</text>
      </svg>

      <div class="copy">
        <div class="eyebrow"><i></i><span>COMPUTER ENGINEERING · APPLIED AI · WEB 3D</span></div>
        <h1>Prince<em>Vyas</em></h1>
        <p class="lead">Building practical software across <strong>web, mobile, desktop, and applied AI</strong> — engineered for offline reliability, honest benchmarks, and real-time 3D graphics.</p>
      </div>

      <div class="bottom-rail">
        <div class="rail-item"><small>BASE &amp; DEGREE</small><span>B.TECH CE · 2024—2028</span></div>
        <div class="rail-item"><small>ARCHIVE</small><span>09 SHIPPED BUILDS</span></div>
        <div class="rail-item"><small>VERIFIED</small><span>10 CREDENTIALS</span></div>
        <div class="rail-item status"><small>AVAILABILITY</small><span>OPEN · INTERNSHIPS / AI</span></div>
      </div>
    </div>
    </body></html>"""


# ---------------------------------------------------------------------------
# 3. Astronomical Polar Instrument Bay (SKILL_RINGS plotted precisely)
# ---------------------------------------------------------------------------
def build_skill_atlas_html() -> str:
    # Carefully spaced polar positions (radius, angle_deg 0=right, CCW via negative sin)
    # ZERO overlapping labels, delicate radial leader lines
    cx, cy = 490, 448
    r_rings = [108, 178, 250, 316]

    nodes = [
        # Ring 1: Frontend & Mobile (#83bec5 cryo)
        (108, -140, "React", "#83bec5", "end", -14, -4),
        (108, -68,  "Next.js", "#83bec5", "start", 12, -8),
        (108, 8,    "TypeScript", "#83bec5", "start", 12, 4),
        (108, 80,   "Flutter", "#83bec5", "middle", 0, 22),
        (108, 148,  "Dart", "#83bec5", "end", -12, 10),
        (108, 194,  "Tailwind", "#83bec5", "end", -12, 2),

        # Ring 2: 3D, Graphics & Desktop (#d98d5e satin-copper)
        (178, -110, "Three.js", "#d98d5e", "end", -12, -8),
        (178, -32,  "WebGL", "#d98d5e", "start", 12, -6),
        (178, 42,   "GSAP", "#d98d5e", "start", 12, 10),
        (178, 126,  "PyQt5", "#d98d5e", "end", -12, 12),
        (178, 212,  "Win32", "#d98d5e", "end", -12, -6),

        # Ring 3: Backend, Data & Applied AI (#b7c9d4 pale slate-silver)
        (250, -158, "Python", "#eef2f4", "end", -12, -4),
        (250, -122, "PyTorch", "#eef2f4", "end", -12, -6),
        (250, -88,  "FastAPI", "#eef2f4", "middle", 0, -15),
        (250, -48,  "Keras", "#eef2f4", "start", 12, -8),
        (250, -14,  "llama.cpp", "#eef2f4", "start", 12, -2),
        (250, 24,   "SQLite", "#eef2f4", "end", -12, 5),
        (250, 56,   "Hive", "#eef2f4", "start", 10, 14),
        (250, 92,   "MongoDB", "#eef2f4", "middle", 0, 20),
        (250, 134,  "C / C++", "#eef2f4", "end", -12, 14),
        (250, 170,  "Java", "#eef2f4", "end", -12, 6),

        # Outer Belt: Active Exploration (dashed copper-gold)
        (316, -64,  "Web3", "#e2b27c", "start", 10, -12),
        (316, 12,   "dApps", "#e2b27c", "start", 12, 4),
        (316, 114,  "WebGPU / TSL", "#e2b27c", "end", -12, 16),
        (316, -138, "AI Agents", "#e2b27c", "end", -12, -10),
    ]

    ticks_svg = []
    for deg in range(0, 360, 5):
        rad = math.radians(deg)
        major = deg % 30 == 0
        med = deg % 15 == 0
        r_in = 336 if major else (342 if med else 347)
        r_out = 356
        x1, y1 = cx + r_in * math.cos(rad), cy + r_in * math.sin(rad)
        x2, y2 = cx + r_out * math.cos(rad), cy + r_out * math.sin(rad)
        op = "0.42" if major else ("0.24" if med else "0.14")
        ticks_svg.append(f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" stroke="#b4cdda" stroke-opacity="{op}" stroke-width="1"/>')
        if major and deg in (0, 90, 180, 270, 30, 60, 120, 150, 210, 240, 300, 330):
            lx, ly = cx + 378 * math.cos(rad), cy + 378 * math.sin(rad) + 5
            label_deg = (deg + 90) % 360
            ticks_svg.append(f'<text x="{lx:.1f}" y="{ly:.1f}" text-anchor="middle" fill="#6d7d8b" font-family="IBM Plex Mono" font-size="13">{label_deg:03d}°</text>')

    nodes_svg = []
    for r, deg, label, col, anchor, dx, dy in nodes:
        rad = math.radians(deg)
        x, y = cx + r * math.cos(rad), cy + r * math.sin(rad)
        # Subtle glow dot + crisp solid core
        nodes_svg.append(
            f'<circle cx="{x:.1f}" cy="{y:.1f}" r="9" fill="{col}" fill-opacity="0.14"/>'
            f'<circle cx="{x:.1f}" cy="{y:.1f}" r="4.2" fill="{col}"/>'
            f'<text x="{x+dx:.1f}" y="{y+dy:.1f}" text-anchor="{anchor}" fill="#dde4ea" font-family="IBM Plex Mono" font-size="14.5" font-weight="400">{label}</text>'
        )

    return f"""<!doctype html><html><head><meta charset="utf-8"><style>
    {font_face_css()}
    {base_tokens_css()}
    .plate {{
      width: 2400px; height: 900px; background: #070b12;
      border: 1px solid var(--line); display: grid; grid-template-columns: 980px 1fr;
      position: relative;
    }}
    .chart-side {{
      position: relative; border-right: 1px solid var(--line);
      background: radial-gradient(circle at 48% 50%, rgba(131,190,197,0.065), rgba(7,11,18,0) 64%);
    }}
    .ledger-side {{
      padding: 74px 96px 66px 88px; display: flex; flex-direction: column; justify-content: space-between;
    }}
    .kicker {{
      font-family: var(--mono); font-size: 17px; letter-spacing: 0.22em; color: var(--cryo);
      margin-bottom: 18px;
    }}
    h2 {{
      font-size: 58px; font-weight: 600; letter-spacing: -0.03em; line-height: 1.05;
      margin-bottom: 42px;
    }}
    h2 em {{ font-family: var(--italic); font-style: italic; font-weight: 400; font-size: 66px; color: #f4ebe2; }}
    .band {{
      padding: 24px 0; border-top: 1px solid var(--line);
      display: grid; grid-template-columns: 290px 1fr; gap: 36px; align-items: baseline;
    }}
    .band:last-of-type {{ border-bottom: 1px solid var(--line); }}
    .band-num {{ font-family: var(--mono); font-size: 15px; letter-spacing: 0.16em; color: var(--muted-2); margin-bottom: 8px; }}
    .band-title {{ font-size: 24px; font-weight: 600; color: var(--text); letter-spacing: -0.015em; }}
    .band-dot {{ display: inline-block; width: 9px; height: 9px; border-radius: 50%; margin-right: 12px; vertical-align: middle; }}
    .band-items {{ font-family: var(--serif); font-size: 23.5px; line-height: 1.56; color: #c4ced6; }}
    .band-items strong {{ color: var(--text); font-weight: 500; }}
    .caption {{
      font-family: var(--mono); font-size: 15px; letter-spacing: 0.14em; color: var(--muted-2);
      display: flex; justify-content: space-between; margin-top: 26px;
    }}
    </style></head><body>
    <div class="plate">
      <div class="chart-side">
        <svg viewBox="0 0 980 900" width="980" height="900" xmlns="http://www.w3.org/2000/svg">
          <!-- Equatorial crosshair axes -->
          <line x1="78" y1="{cy}" x2="862" y2="{cy}" stroke="rgba(180,205,218,0.12)" stroke-width="1"/>
          <line x1="{cx}" y1="54" x2="{cx}" y2="838" stroke="rgba(180,205,218,0.12)" stroke-width="1"/>
          <line x1="180" y1="156" x2="760" y2="736" stroke="rgba(180,205,218,0.06)" stroke-width="1" stroke-dasharray="3 8"/>
          <line x1="760" y1="156" x2="180" y2="736" stroke="rgba(180,205,218,0.06)" stroke-width="1" stroke-dasharray="3 8"/>

          <!-- Concentric orbital rings -->
          <circle cx="{cx}" cy="{cy}" r="108" fill="none" stroke="#83bec5" stroke-opacity="0.46" stroke-width="1.3"/>
          <circle cx="{cx}" cy="{cy}" r="178" fill="none" stroke="#d98d5e" stroke-opacity="0.46" stroke-width="1.3"/>
          <circle cx="{cx}" cy="{cy}" r="250" fill="none" stroke="#b4cdda" stroke-opacity="0.34" stroke-width="1.2"/>
          <circle cx="{cx}" cy="{cy}" r="316" fill="none" stroke="#e2b27c" stroke-opacity="0.36" stroke-width="1.15" stroke-dasharray="4 8"/>
          <circle cx="{cx}" cy="{cy}" r="356" fill="none" stroke="rgba(180,205,218,0.18)" stroke-width="1"/>

          <!-- Degree graduation ticks -->
          {''.join(ticks_svg)}

          <!-- Core origin marker -->
          <circle cx="{cx}" cy="{cy}" r="28" fill="#0c131f" stroke="rgba(180,205,218,0.34)" stroke-width="1.2"/>
          <circle cx="{cx}" cy="{cy}" r="5" fill="#d98d5e"/>
          <text x="{cx}" y="{cy+48}" text-anchor="middle" fill="#6d7d8b" font-family="IBM Plex Mono" font-size="11" letter-spacing="2">PV · ORIGIN</text>

          <!-- Plotted skill nodes -->
          {''.join(nodes_svg)}

          <text x="42" y="48" fill="#6d7d8b" font-family="IBM Plex Mono" font-size="14" letter-spacing="2">FIG. 06 · POLAR PROJECTION</text>
          <text x="42" y="866" fill="#6d7d8b" font-family="IBM Plex Mono" font-size="13" letter-spacing="1.6">R1—R3 VERIFIED STACK · R4 EXPLORATION</text>
        </svg>
      </div>

      <div class="ledger-side">
        <div>
          <div class="kicker">INSTRUMENT BAY / 03</div>
          <h2>Orbital <em>stack.</em></h2>

          <div class="band">
            <div>
              <div class="band-num">RING I · 01</div>
              <div class="band-title"><span class="band-dot" style="background:#83bec5"></span>Frontend &amp; Mobile</div>
            </div>
            <div class="band-items"><strong>React</strong>, <strong>Next.js</strong>, <strong>TypeScript</strong>, JavaScript, Tailwind CSS, <strong>Flutter</strong>, Dart</div>
          </div>

          <div class="band">
            <div>
              <div class="band-num">RING II · 02</div>
              <div class="band-title"><span class="band-dot" style="background:#d98d5e"></span>3D, Graphics &amp; UI</div>
            </div>
            <div class="band-items"><strong>Three.js</strong>, WebGL, <strong>WebGPU / TSL</strong>, GSAP, PyQt5 / QPainter, Win32 API</div>
          </div>

          <div class="band">
            <div>
              <div class="band-num">RING III · 03</div>
              <div class="band-title"><span class="band-dot" style="background:#eef2f4"></span>Backend, Data &amp; AI</div>
            </div>
            <div class="band-items"><strong>Python</strong>, <strong>FastAPI</strong>, <strong>PyTorch</strong>, TensorFlow / Keras, MobileNetV3, <strong>llama.cpp</strong>, SQLite, Hive, MongoDB, Java, C, C++, SQL</div>
          </div>

          <div class="band">
            <div>
              <div class="band-num">OUTER BELT · 04</div>
              <div class="band-title"><span class="band-dot" style="background:#e2b27c"></span>Active Exploration</div>
            </div>
            <div class="band-items">Web3, Decentralized Applications, Autonomous AI Agents, Procedural WebGPU / TSL Shaders</div>
          </div>
        </div>

        <div class="caption">
          <span>ADAPTED FROM STORYBOOK ORRERY SKILL_RINGS</span>
          <span>SPOKEN: EN · HI · MR · JA (BASIC)</span>
        </div>
      </div>
    </div>
    </body></html>"""


# ---------------------------------------------------------------------------
# 4. Tufte-Grade Quantitative Verification Plate
# ---------------------------------------------------------------------------
def build_benchmarks_html() -> str:
    return f"""<!doctype html><html><head><meta charset="utf-8"><style>
    {font_face_css()}
    {base_tokens_css()}
    .plate {{
      width: 2400px; height: 560px; background: #070b12;
      border: 1px solid var(--line);
      padding: 58px 88px 50px;
      display: grid; grid-template-columns: 1.25fr 0.92fr 0.95fr; gap: 72px;
    }}
    .col-head {{
      font-family: var(--mono); font-size: 16px; letter-spacing: 0.2em; color: var(--cryo);
      padding-bottom: 16px; border-bottom: 1px solid var(--line-strong);
      margin-bottom: 28px; display: flex; justify-content: space-between;
    }}
    .col-head b {{ color: var(--muted-2); font-weight: 400; }}
    .sub-title {{
      font-family: var(--serif); font-size: 25px; color: var(--text); margin-bottom: 8px;
    }}
    .sub-note {{
      font-family: var(--mono); font-size: 14px; color: var(--muted-2); margin-bottom: 30px; letter-spacing: 0.06em;
    }}
    /* Paired bars */
    .bar-group {{ margin-bottom: 28px; }}
    .bar-label {{ font-family: var(--mono); font-size: 15px; color: var(--muted); letter-spacing: 0.1em; margin-bottom: 10px; display:flex; justify-content:space-between; }}
    .bar-label em {{ font-style:normal; color: var(--copper); }}
    .bar-row {{ display: grid; grid-template-columns: 145px 1fr 94px; gap: 16px; align-items: center; margin-bottom: 9px; }}
    .bar-row span {{ font-family: var(--mono); font-size: 14px; color: var(--muted-2); }}
    .bar-track {{ height: 22px; background: rgba(180,205,218,0.06); position: relative; border-left: 1px solid rgba(180,205,218,0.22); }}
    .bar-fill-base {{ height: 100%; background: rgba(152,166,178,0.42); }}
    .bar-fill-new {{ height: 100%; background: linear-gradient(90deg, #528f98, #83bec5); }}
    .bar-fill-new.copper {{ background: linear-gradient(90deg, #aa673d, #d98d5e); }}
    .bar-val {{ font-family: var(--mono); font-size: 17px; color: var(--text); text-align: right; }}
    .axis-ticks {{
      margin-left: 161px; margin-right: 110px; display: flex; justify-content: space-between;
      border-top: 1px solid var(--line); padding-top: 8px;
      font-family: var(--mono); font-size: 12.5px; color: var(--muted-2);
    }}
    /* Clean tabular rows */
    .kv {{
      display: flex; justify-content: space-between; align-items: baseline;
      padding: 15px 0; border-bottom: 1px solid rgba(180,205,218,0.11);
      font-family: var(--mono);
    }}
    .kv span {{ font-size: 15.5px; color: var(--muted); }}
    .kv b {{ font-size: 20px; font-weight: 500; color: var(--text); }}
    .kv b.accent {{ color: var(--copper); }}
    .kv b.cool {{ color: var(--cryo); }}
    .foot {{ font-family: var(--mono); font-size: 13.5px; color: var(--muted-2); margin-top: 22px; letter-spacing: 0.08em; }}
    </style></head><body>
    <div class="plate">
      <!-- Column 1: FarmWatch AI real benchmark delta -->
      <div>
        <div class="col-head"><span>FIG. 07A · FARMWATCH AI</span><b>n = 214 TEST</b></div>
        <div class="sub-title">Scratch CNN vs. MobileNetV3-Small</div>
        <div class="sub-note">SHA-256 deduplicated PlantDoc splits · 11 classes · 15.34 ms CPU</div>

        <div class="bar-group">
          <div class="bar-label"><span>HELD-OUT TEST ACCURACY</span><em>+40.19 pp</em></div>
          <div class="bar-row"><span>Scratch CNN</span><div class="bar-track"><div class="bar-fill-base" style="width:27.10%"></div></div><div class="bar-val">27.10%</div></div>
          <div class="bar-row"><span>MobileNetV3</span><div class="bar-track"><div class="bar-fill-new" style="width:67.29%"></div></div><div class="bar-val">67.29%</div></div>
        </div>

        <div class="bar-group">
          <div class="bar-label"><span>MACRO F1-SCORE</span><em>0 starved classes</em></div>
          <div class="bar-row"><span>Scratch CNN</span><div class="bar-track"><div class="bar-fill-base" style="width:21.74%"></div></div><div class="bar-val">21.74%</div></div>
          <div class="bar-row"><span>MobileNetV3</span><div class="bar-track"><div class="bar-fill-new copper" style="width:66.52%"></div></div><div class="bar-val">66.52%</div></div>
        </div>

        <div class="axis-ticks"><span>0%</span><span>25%</span><span>50%</span><span>75%</span><span>100%</span></div>
      </div>

      <!-- Column 2: Story Continuation v3 -->
      <div>
        <div class="col-head"><span>FIG. 07B · LSTM v3</span><b>TINYSTORIES</b></div>
        <div class="sub-title">Local Language Model</div>
        <div class="sub-note">2-layer stacked LSTM · 90 / 5 / 5 document split</div>

        <div class="kv"><span>Parameters</span><b>4,577,088</b></div>
        <div class="kv"><span>BPE Vocabulary</span><b>8,000</b></div>
        <div class="kv"><span>Context Window</span><b>128 tok</b></div>
        <div class="kv"><span>Held-Out Test Loss</span><b>2.4181</b></div>
        <div class="kv"><span>Test Perplexity</span><b class="accent">11.22</b></div>
        <div class="kv"><span>Next-Token Accuracy</span><b class="cool">46.29%</b></div>
        <div class="foot">RAW-LOGIT SUBWORD · CPU SAMPLING</div>
      </div>

      <!-- Column 3: Verification Ledger -->
      <div>
        <div class="col-head"><span>FIG. 07C · VERIFICATION</span><b>AUDITED</b></div>
        <div class="sub-title">Tests, Audits &amp; Rank</div>
        <div class="sub-note">Recorded directly from repository checks</div>

        <div class="kv"><span>SpinWave Suite</span><b class="cool">71 / 71</b></div>
        <div class="kv"><span>FarmWatch Suite</span><b class="cool">28 / 28</b></div>
        <div class="kv"><span>LexiGuard Verifier</span><b>6 layers</b></div>
        <div class="kv"><span>ORBIT 07 LH (Desk.)</span><b>99·100·100·100</b></div>
        <div class="kv"><span>PromptWars Ch. 3</span><b class="accent">Top 400</b></div>
        <div class="kv"><span>FY / SY CGPA</span><b>8.59 / 7.76</b></div>
        <div class="foot">MMCOE, PUNE · ZERO FABRICATED METRICS</div>
      </div>
    </div>
    </body></html>"""


# ---------------------------------------------------------------------------
# 5. Footer Colophon Plate
# ---------------------------------------------------------------------------
def build_footer_html(bg_path: Path) -> str:
    return f"""<!doctype html><html><head><meta charset="utf-8"><style>
    {font_face_css()}
    {base_tokens_css()}
    .plate {{
      position: relative; width: 2400px; height: 300px;
      background: url("{bg_path.as_uri()}") center/cover no-repeat;
      border: 1px solid var(--line);
      display: flex; flex-direction: column; align-items: center; justify-content: center;
      text-align: center;
    }}
    .kicker {{
      font-family: var(--mono); font-size: 16px; letter-spacing: 0.24em; color: var(--cryo);
      margin-bottom: 14px; margin-top: -28px;
    }}
    .quote {{
      font-family: var(--italic); font-style: italic; font-size: 54px; color: #f4ebe2;
      letter-spacing: 0.005em; line-height: 1.1; margin-bottom: 48px;
    }}
    .meta {{
      position: absolute; bottom: 26px; left: 92px; right: 92px;
      display: flex; justify-content: space-between;
      font-family: var(--mono); font-size: 15px; letter-spacing: 0.19em; color: #90a0ad;
    }}
    </style></head><body>
    <div class="plate">
      <div class="kicker">END OF TRANSMISSION · 07</div>
      <div class="quote">Learning, building, evolving — one verified commit at a time.</div>
      <div class="meta">
        <span>PRINCE VYAS</span>
        <span>MMCOE · PUNE, MAHARASHTRA</span>
        <span>18°31′ N · 73°51′ E</span>
      </div>
    </div>
    </body></html>"""


# ---------------------------------------------------------------------------
# 6. Real Project Archival Plates (Embedding Prince's ACTUAL UI & ML Plots!)
# ---------------------------------------------------------------------------
def build_proj_farmwatch_html() -> str:
    return f"""<!doctype html><html><head><meta charset="utf-8"><style>
    {font_face_css()}
    {base_tokens_css()}
    .plate {{
      width: 2400px; height: 700px; background: #090e17; border: 1px solid var(--line);
      padding: 36px 40px 26px; display: grid; grid-template-columns: 1.56fr 1.14fr 0.66fr; gap: 28px;
    }}
    .cell {{ display: grid; grid-template-rows: 1fr auto; min-width: 0; min-height: 0; }}
    .frame {{
      min-height: 0; background: #060910; border: 1px solid rgba(180,205,218,0.16);
      overflow: hidden; display: flex; align-items: center; justify-content: center;
    }}
    .frame img {{ width: 100%; height: 100%; object-fit: contain; display: block; }}
    .frame.contain img {{ object-fit: contain; background: #ffffff; padding: 8px; }}
    .frame.gradcam {{ background: #0a0f18; flex-direction: column; gap: 20px; padding: 28px; }}
    .frame.gradcam img {{ width: 320px; height: 320px; image-rendering: auto; border: 1px solid var(--line-strong); }}
    .gc-meta {{ font-family: var(--mono); font-size: 15px; color: var(--muted); text-align: center; line-height: 1.65; letter-spacing: 0.06em; }}
    .gc-meta b {{ color: var(--copper); font-weight: 500; }}
    .cap {{
      font-family: var(--mono); font-size: 15px; letter-spacing: 0.14em; color: var(--muted);
      padding-top: 14px; display: flex; justify-content: space-between;
    }}
    .cap b {{ color: var(--cryo); font-weight: 500; }}
    </style></head><body>
    <div class="plate">
      <div class="cell">
        <div class="frame"><img src="{(SRC_PROJ / 'farmwatch-ui.png').as_uri()}" alt=""></div>
        <div class="cap"><span><b>FIG. 01A</b> · FIELD DIAGNOSIS &amp; GRAD-CAM UI</span><span>FASTAPI + REACT 19</span></div>
      </div>
      <div class="cell">
        <div class="frame contain"><img src="{(SRC_PROJ / 'farmwatch-confusion.png').as_uri()}" alt=""></div>
        <div class="cap"><span><b>FIG. 01B</b> · 11-CLASS CONFUSION MATRIX</span><span>214 TEST IMAGES</span></div>
      </div>
      <div class="cell">
        <div class="frame gradcam">
          <img src="{(SRC_PROJ / 'farmwatch-gradcam.png').as_uri()}" alt="">
          <div class="gc-meta"><b>67.29%</b> TEST ACC · <b>66.52%</b> F1<br/>CPU LATENCY 15.34 ms<br/>0 STARVED CLASSES</div>
        </div>
        <div class="cap"><span><b>FIG. 01C</b> · GRAD-CAM</span><span>NATIVE 128²</span></div>
      </div>
    </div>
    </body></html>"""


def build_proj_story_html() -> str:
    return f"""<!doctype html><html><head><meta charset="utf-8"><style>
    {font_face_css()}
    {base_tokens_css()}
    .plate {{
      width: 2400px; height: 680px; background: #090e17; border: 1px solid var(--line);
      padding: 36px 40px 26px; display: grid; grid-template-columns: 1.04fr 1.12fr; gap: 28px;
    }}
    .cell {{ display: grid; grid-template-rows: 1fr auto; min-width: 0; min-height: 0; }}
    .frame {{
      min-height: 0; background: #060910; border: 1px solid rgba(180,205,218,0.16);
      overflow: hidden; display: flex; align-items: center; justify-content: center;
    }}
    .frame img {{ width: 100%; height: 100%; object-fit: contain; display: block; }}
    .frame.contain img {{ object-fit: contain; background: #ffffff; padding: 14px; }}
    .cap {{
      font-family: var(--mono); font-size: 15px; letter-spacing: 0.14em; color: var(--muted);
      padding-top: 14px; display: flex; justify-content: space-between;
    }}
    .cap b {{ color: var(--cryo); font-weight: 500; }}
    </style></head><body>
    <div class="plate">
      <div class="cell">
        <div class="frame"><img src="{(SRC_PROJ / 'story-generator-ui.png').as_uri()}" alt=""></div>
        <div class="cap"><span><b>FIG. 02A</b> · PROMPT STUDIO &amp; SAMPLING CONTROLS</span><span>TEMP · TOP-K · TOP-P</span></div>
      </div>
      <div class="cell">
        <div class="frame contain"><img src="{(SRC_PROJ / 'story-loss-curve.png').as_uri()}" alt=""></div>
        <div class="cap"><span><b>FIG. 02B</b> · 2-LAYER LSTM LOSS CURVE</span><span>11.22 PPL · 4.58M PARAMS</span></div>
      </div>
    </div>
    </body></html>"""


def build_proj_mobile_html() -> str:
    return f"""<!doctype html><html><head><meta charset="utf-8"><style>
    {font_face_css()}
    {base_tokens_css()}
    .plate {{
      width: 2400px; height: 700px; background: #090e17; border: 1px solid var(--line);
      padding: 36px 40px 28px; display: grid; grid-template-columns: 1.28fr 1fr; gap: 36px;
    }}
    .left {{
      display: flex; flex-direction: column;
    }}
    .pdf-box {{
      flex: 1; border: 1px solid rgba(180,205,218,0.16); background: #0b111b;
      padding: 46px 52px; display: grid; grid-template-columns: 280px 1fr; gap: 48px; align-items: center;
    }}
    .pdf-box img {{ width: 280px; height: 280px; object-fit: contain; border-radius: 18px; border: 1px solid var(--line); }}
    .pdf-kicker {{ font-family: var(--mono); font-size: 15px; letter-spacing: 0.2em; color: var(--copper); margin-bottom: 14px; }}
    .pdf-title {{ font-size: 38px; font-weight: 600; letter-spacing: -0.025em; margin-bottom: 16px; }}
    .pdf-desc {{ font-family: var(--serif); font-size: 21px; line-height: 1.5; color: #b8c4ce; margin-bottom: 30px; }}
    .pipe {{
      display: flex; align-items: center; gap: 14px; flex-wrap: nowrap;
      font-family: var(--mono); font-size: 14px; color: var(--text);
    }}
    .node {{
      padding: 10px 14px; border: 1px solid var(--line-strong); background: #070b12; white-space: nowrap;
    }}
    .arrow {{ color: var(--cryo); }}
    .pipe-note {{ font-family: var(--mono); font-size: 13.5px; color: var(--muted-2); margin-top: 18px; letter-spacing: 0.08em; }}
    .right {{ display: flex; flex-direction: column; }}
    .phones {{
      flex: 1; border: 1px solid rgba(180,205,218,0.16); background: #060910;
      display: flex; align-items: center; justify-content: center; gap: 48px; padding: 20px 32px;
    }}
    .phones img {{
      height: 550px; width: auto; border-radius: 22px;
      border: 1px solid rgba(180,205,218,0.22); box-shadow: 0 22px 54px rgba(0,0,0,0.62);
    }}
    .cap {{
      font-family: var(--mono); font-size: 15px; letter-spacing: 0.14em; color: var(--muted);
      margin-top: 14px; display: flex; justify-content: space-between;
    }}
    .cap b {{ color: var(--cryo); font-weight: 500; }}
    </style></head><body>
    <div class="plate">
      <div class="left">
        <div class="pdf-box">
          <img src="{(SRC_PROJ / 'pdf-reader.png').as_uri()}" alt="">
          <div>
            <div class="pdf-kicker">ON-DEVICE RAG · ANDROID API 26+</div>
            <div class="pdf-title">Offline PDF Reader &amp; Companion</div>
            <div class="pdf-desc">Zero-cloud viewing, annotation, merge/split/compress, encryption, TTS, and page-grounded Q&amp;A using local GGUF models.</div>
            <div class="pipe">
              <span class="node">ML Kit OCR</span><span class="arrow">→</span>
              <span class="node">SQLite Cache</span><span class="arrow">→</span>
              <span class="node">llama.cpp · Qwen3</span>
            </div>
            <div class="pipe-note">SHA-256 CHUNKED DOWNLOADS · IDLE RAM UNLOAD · DETERMINISTIC FALLBACK</div>
          </div>
        </div>
        <div class="cap"><span><b>FIG. 03A</b> · OFFLINE PDF STUDIO ARCHITECTURE</span><span>FLUTTER · DART · C++</span></div>
      </div>

      <div class="right">
        <div class="phones">
          <img src="{(SRC_PROJ / 'nudge-home-dark.png').as_uri()}" alt="">
          <img src="{(SRC_PROJ / 'nudge-alarm-dark.png').as_uri()}" alt="">
        </div>
        <div class="cap"><span><b>FIG. 03B</b> · NUDGE 2.0 (DARK MODE &amp; ALARM)</span><span>PBKDF2 / AES BACKUPS</span></div>
      </div>
    </div>
    </body></html>"""


def build_proj_web_html() -> str:
    return f"""<!doctype html><html><head><meta charset="utf-8"><style>
    {font_face_css()}
    {base_tokens_css()}
    .plate {{
      width: 2400px; height: 620px; background: #090e17; border: 1px solid var(--line);
      padding: 36px 40px 26px; display: grid; grid-template-columns: 0.68fr 1.06fr 1.06fr; gap: 26px;
    }}
    .cell {{ display: grid; grid-template-rows: 1fr auto; min-width: 0; min-height: 0; }}
    .frame {{
      min-height: 0; background: #060910; border: 1px solid rgba(180,205,218,0.16);
      overflow: hidden; display: flex; align-items: center; justify-content: center;
    }}
    .frame.light {{ background: #f8f6f2; }}
    .frame img {{ width: 100%; height: 100%; object-fit: contain; display: block; }}
    .cap {{
      font-family: var(--mono); font-size: 14.5px; letter-spacing: 0.12em; color: var(--muted);
      padding-top: 14px; display: flex; justify-content: space-between;
    }}
    .cap b {{ color: var(--cryo); font-weight: 500; }}
    </style></head><body>
    <div class="plate">
      <div class="cell">
        <div class="frame"><img src="{(SRC_PROJ / 'lexiguard-ui.png').as_uri()}" alt=""></div>
        <div class="cap"><span><b>FIG. 04</b> · LEXIGUARD</span><span>6-LAYER VERIFIER</span></div>
      </div>
      <div class="cell">
        <div class="frame"><img src="{(SRC_PROJ / 'carbonlens-dashboard.png').as_uri()}" alt=""></div>
        <div class="cap"><span><b>FIG. 05</b> · CARBONLENS (LIVE)</span><span>INDIA CEA GRID</span></div>
      </div>
      <div class="cell">
        <div class="frame light"><img src="{(SRC_PROJ / 'stadiumpulse-fan.png').as_uri()}" alt=""></div>
        <div class="cap"><span><b>FIG. 09</b> · STADIUMPULSE AI</span><span>3 ROLE PORTALS</span></div>
      </div>
    </div>
    </body></html>"""


def write_rule_svg() -> None:
    svg = """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1200 20" width="100%" role="img" aria-hidden="true">
  <line x1="0" y1="10" x2="578" y2="10" stroke="#b4cdda" stroke-opacity="0.18" stroke-width="1" />
  <line x1="622" y1="10" x2="1200" y2="10" stroke="#b4cdda" stroke-opacity="0.18" stroke-width="1" />
  <line x1="588" y1="10" x2="612" y2="10" stroke="#d98d5e" stroke-opacity="0.85" stroke-width="1.2" />
  <line x1="600" y1="5" x2="600" y2="15" stroke="#d98d5e" stroke-opacity="0.85" stroke-width="1.2" />
</svg>
"""
    (OUT_DIR / "plate-05-rule.svg").write_text(svg, encoding="utf-8")


def main() -> None:
    print("Ray-tracing hero gas giant & rings...")
    hero_bg = render_hero_bg(2400, 920)
    print("Ray-tracing footer planetary limb...")
    footer_bg = render_footer_bg(2400, 300)
    write_rule_svg()

    jobs = [
        ("plate-01-hero", build_hero_html(hero_bg), 2400, 920, OUT_DIR / "plate-01-hero.jpg", "jpeg", 93),
        ("plate-03-skill-atlas", build_skill_atlas_html(), 2400, 900, OUT_DIR / "plate-03-skill-atlas.png", "png", 0),
        ("plate-04-benchmarks", build_benchmarks_html(), 2400, 560, OUT_DIR / "plate-04-benchmarks.png", "png", 0),
        ("plate-06-footer", build_footer_html(footer_bg), 2400, 300, OUT_DIR / "plate-06-footer.jpg", "jpeg", 92),
        ("plate-farmwatch", build_proj_farmwatch_html(), 2400, 700, PROJ_OUT / "plate-farmwatch.jpg", "jpeg", 90),
        ("plate-story", build_proj_story_html(), 2400, 680, PROJ_OUT / "plate-story.jpg", "jpeg", 90),
        ("plate-mobile", build_proj_mobile_html(), 2400, 700, PROJ_OUT / "plate-mobile.jpg", "jpeg", 90),
        ("plate-web", build_proj_web_html(), 2400, 620, PROJ_OUT / "plate-web.jpg", "jpeg", 90),
    ]

    with sync_playwright() as p:
        browser = p.chromium.launch(channel="chrome")
        for name, html, w, h, out_path, fmt, qual in jobs:
            hp = TMP_DIR / f"{name}.html"
            hp.write_text(html, encoding="utf-8")
            page = browser.new_page(viewport={"width": w, "height": h}, device_scale_factor=1)
            page.goto(hp.as_uri(), wait_until="load")
            page.evaluate("() => document.fonts.ready")
            page.wait_for_timeout(120)
            kwargs = {"path": str(out_path), "type": fmt}
            if fmt == "jpeg":
                kwargs["quality"] = qual
            page.screenshot(**kwargs)
            page.close()
            size_kb = out_path.stat().st_size / 1024
            print(f"Rendered {out_path.name:28s} {w}x{h}  ({size_kb:.1f} KB)")
        browser.close()

    print("ALL PLATES COMPLETE.")


if __name__ == "__main__":
    main()
