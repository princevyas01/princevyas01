"""
Single source of truth for Prince Vyas's ORBIT 07 GitHub profile assets.
Imported by BOTH scripts/build_plates.py (static JPG/PNG fallbacks) and
scripts/build_motion.py (animated self-contained CSS-keyframe SVGs).

Never edit metrics, dates, credential IDs, or labels inside generator scripts
directly — update them here so static and animated assets cannot drift apart.
"""

from __future__ import annotations

from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
PROFILE_ROOT = SCRIPT_DIR.parent
PORTFOLIO_ROOT = PROFILE_ROOT.parent  # Parent repo when staged under portfolio/github-profile-readme

ASSETS_DIR = PROFILE_ROOT / "assets"
MOTION_DIR = ASSETS_DIR / "motion"
PROJECTS_OUT_DIR = ASSETS_DIR / "projects"

# Self-hosted font files (checked locally first, then extracted from git branch feat/optical-bench)
FONT_FILES = {
    "archivo": "archivo-latin-wght-normal.woff2",
    "instrument_italic": "instrument-serif-latin-400-italic.woff2",
    "source_serif": "source-serif-4-latin-wght-normal.woff2",
    "mono_400": "ibm-plex-mono-latin-400-normal.woff2",
    "mono_500": "ibm-plex-mono-latin-500-normal.woff2",
}

PALETTE = {
    "bg": "#070b12",
    "bg_soft": "#0c131f",
    "bg_plate": "#090e17",
    "text": "#eef2f4",
    "text_warm": "#f4ebe2",
    "lead": "#c2ccd4",
    "muted": "#98a6b2",
    "muted_2": "#6d7d8b",
    "line": "#1c2a36",
    "line_rgba": "rgba(180, 205, 218, 0.16)",
    "line_strong_rgba": "rgba(180, 205, 218, 0.30)",
    "copper": "#d98d5e",
    "copper_dark": "#aa673d",
    "copper_light": "#b96b3d",
    "cryo": "#83bec5",
    "cryo_dark": "#528f98",
    "belt": "#e2b27c",
    "light_bg": "#ffffff",
    "light_line": "#d8e1e8",
    "light_ink": "#0e1721",
}

IDENTITY = {
    "monogram": "PV",
    "brand": "ORBIT",
    "brand_num": "07",
    "first_name": "Prince",
    "last_name": "Vyas",
    "location_short": "MMCOE · PUNE, IN",
    "coords": "18°31′ N · 73°51′ E",
    "epoch": "EPOCH J2026.9",
    "portfolio_url": "https://princevyas.vercel.app",
    "degree_short": "B.TECH CE · 2024—2028",
    "archive_short": "09 SHIPPED BUILDS",
    "verified_short": "10 CREDENTIALS",
    "availability_short": "OPEN · INTERNSHIPS / AI",
    "hero_cycles": [
        "SOFTWARE ENGINEERING",
        "APPLIED AI",
        "REAL-TIME 3D WEB",
    ],
    "hero_lead_lines": [
        "Building practical software across web, mobile, desktop, and applied AI —",
        "offline-first engineering, honest benchmarks, and real-time 3D web.",
    ],
    "footer_kicker": "END OF TRANSMISSION · 07",
    "footer_quote": "Learning, building, evolving — one verified commit at a time.",
    "footer_left": "PRINCE VYAS",
    "footer_center": "MMCOE · PUNE, MAHARASHTRA",
}

SKILL_BANDS = [
    {
        "num": "RING I · 01",
        "title": "Frontend & Mobile",
        "color": "#83bec5",
        "items": ["React", "Next.js", "TypeScript", "JavaScript", "Tailwind CSS", "Flutter", "Dart"],
    },
    {
        "num": "RING II · 02",
        "title": "3D, Graphics & UI",
        "color": "#d98d5e",
        "items": ["Three.js", "WebGL", "WebGPU / TSL", "GSAP", "PyQt5 / QPainter", "Win32 API"],
    },
    {
        "num": "RING III · 03",
        "title": "Backend, Data & AI",
        "color": "#eef2f4",
        "items": [
            "Python", "FastAPI", "PyTorch", "TensorFlow / Keras", "MobileNetV3",
            "llama.cpp", "SQLite", "Hive", "MongoDB", "Java", "C", "C++", "SQL",
        ],
    },
    {
        "num": "OUTER BELT · 04",
        "title": "Active Exploration",
        "color": "#e2b27c",
        "items": ["Web3", "Decentralized Applications", "Autonomous AI Agents", "Procedural WebGPU / TSL Shaders"],
    },
]

# Carefully spaced polar astrolabe coordinates (ring radius, angle deg, label, color, anchor, dx, dy)
ASTROLABE_NODES = [
    # Ring 1: Frontend & Mobile
    (108, -140, "React", "#83bec5", "end", -14, -4),
    (108, -68, "Next.js", "#83bec5", "start", 12, -8),
    (108, 8, "TypeScript", "#83bec5", "start", 12, 4),
    (108, 80, "Flutter", "#83bec5", "middle", 0, 22),
    (108, 148, "Dart", "#83bec5", "end", -12, 10),
    (108, 194, "Tailwind", "#83bec5", "end", -12, 2),
    # Ring 2: 3D, Graphics & Desktop
    (178, -110, "Three.js", "#d98d5e", "end", -12, -8),
    (178, -32, "WebGL", "#d98d5e", "start", 12, -6),
    (178, 42, "GSAP", "#d98d5e", "start", 12, 10),
    (178, 126, "PyQt5", "#d98d5e", "end", -12, 12),
    (178, 212, "Win32", "#d98d5e", "end", -12, -6),
    # Ring 3: Backend, Data & Applied AI
    (250, -158, "Python", "#eef2f4", "end", -12, -4),
    (250, -122, "PyTorch", "#eef2f4", "end", -12, -6),
    (250, -88, "FastAPI", "#eef2f4", "middle", 0, -15),
    (250, -48, "Keras", "#eef2f4", "start", 12, -8),
    (250, -14, "llama.cpp", "#eef2f4", "start", 12, -2),
    (250, 24, "SQLite", "#eef2f4", "end", -12, 5),
    (250, 56, "Hive", "#eef2f4", "start", 10, 14),
    (250, 92, "MongoDB", "#eef2f4", "middle", 0, 20),
    (250, 134, "C / C++", "#eef2f4", "end", -12, 14),
    (250, 170, "Java", "#eef2f4", "end", -12, 6),
    # Outer Belt: Active Exploration
    (316, -64, "Web3", "#e2b27c", "start", 10, -12),
    (316, 12, "dApps", "#e2b27c", "start", 12, 4),
    (316, 114, "WebGPU / TSL", "#e2b27c", "end", -12, 16),
    (316, -138, "AI Agents", "#e2b27c", "end", -12, -10),
]

BENCHMARKS = {
    "farmwatch": {
        "header": "FIG. 07A · FARMWATCH AI",
        "meta": "n = 214 TEST",
        "title": "Scratch CNN vs. MobileNetV3-Small",
        "note": "SHA-256 deduplicated PlantDoc splits · 11 classes · 15.34 ms CPU",
        "groups": [
            {
                "label": "HELD-OUT TEST ACCURACY",
                "delta": "+40.19 pp",
                "base_name": "Scratch CNN",
                "base_val": 27.10,
                "new_name": "MobileNetV3",
                "new_val": 67.29,
                "accent": "cryo",
            },
            {
                "label": "MACRO F1-SCORE",
                "delta": "0 starved classes",
                "base_name": "Scratch CNN",
                "base_val": 21.74,
                "new_name": "MobileNetV3",
                "new_val": 66.52,
                "accent": "copper",
            },
        ],
    },
    "lstm": {
        "header": "FIG. 07B · LSTM v3",
        "meta": "TINYSTORIES",
        "title": "Local Language Model",
        "note": "2-layer stacked LSTM · 90 / 5 / 5 document split",
        "rows": [
            ("Parameters", "4,577,088", ""),
            ("BPE Vocabulary", "8,000", ""),
            ("Context Window", "128 tok", ""),
            ("Held-Out Test Loss", "2.4181", ""),
            ("Test Perplexity", "11.22", "copper"),
            ("Next-Token Accuracy", "46.29%", "cryo"),
        ],
        "foot": "RAW-LOGIT SUBWORD · CPU SAMPLING",
    },
    "verification": {
        "header": "FIG. 07C · VERIFICATION",
        "meta": "AUDITED",
        "title": "Tests, Audits & Rank",
        "note": "Recorded directly from repository checks",
        "rows": [
            ("SpinWave Suite", "71 / 71", "cryo"),
            ("FarmWatch Suite", "28 / 28", "cryo"),
            ("LexiGuard Verifier", "6 layers", ""),
            ("ORBIT 07 LH (Desk.)", "99·100·100·100", ""),
            ("PromptWars Ch. 3", "Top 400", "copper"),
            ("FY / SY CGPA", "8.59 / 7.76", ""),
        ],
        "foot": "MMCOE, PUNE · ZERO FABRICATED METRICS",
    },
}
