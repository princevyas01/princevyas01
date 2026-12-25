"""
ORBIT 07 — Live GitHub stat button generator (Python standard library ONLY).

Fetches live GitHub profile metrics for princevyas01 using:
  1. Official GitHub GraphQL API when STATS_TOKEN or GITHUB_TOKEN is set (used in CI every 6h).
  2. Public GitHub REST API + public contributions calendar HTML fallback when run locally without a token.

Writes:
  - data/github-stats.json
  - assets/motion/stat-contributions.svg
  - assets/motion/stat-streak.svg
  - assets/motion/stat-repos.svg
  - assets/motion/stat-stars.svg
  - assets/motion/stat-followers.svg

All SVGs are self-contained (embedded WOFF2 base64 fonts, pure CSS @keyframes,
zero JS, zero SMIL, zero external URLs, global prefers-reduced-motion rule).
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
import urllib.request
import xml.etree.ElementTree as ET
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
REPO_ROOT = SCRIPT_DIR.parent
OUT_DIR = REPO_ROOT / "assets" / "motion"
DATA_DIR = REPO_ROOT / "data"
DATA_JSON = DATA_DIR / "github-stats.json"

sys.path.insert(0, str(SCRIPT_DIR))
import embedded_fonts as ef  # noqa: E402

# ORBIT 07 theme palette (matches profile_data.py)
BG = "#070b12"
BG_CARD = "#0a101a"
LINE = "#1c2a36"
TEXT = "#eef2f4"
MUTED = "#98a6b2"
MUTED_2 = "#6d7d8b"
COPPER = "#d98d5e"
CRYO = "#83bec5"

UA = "orbit07-profile-live-stats"


def http_get(url: str, token: str | None = None) -> str:
    headers = {"User-Agent": UA, "Accept": "application/vnd.github+json"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req, timeout=25) as resp:
        return resp.read().decode("utf-8")


def http_graphql(query: str, variables: dict, token: str) -> dict:
    payload = json.dumps({"query": query, "variables": variables}).encode("utf-8")
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=payload,
        headers={
            "User-Agent": UA,
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
        },
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=25) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    if "errors" in data:
        raise RuntimeError(f"GraphQL error: {data['errors']}")
    return data["data"]


def compute_current_streak(day_counts: dict[str, int]) -> tuple[int, str | None]:
    if not day_counts:
        return 0, None
    sorted_dates = sorted(day_counts.keys())
    cur = date.fromisoformat(sorted_dates[-1])
    # Allow the latest day (today, possibly early UTC) to have 0 contributions if yesterday was active.
    if day_counts.get(cur.isoformat(), 0) == 0:
        cur -= timedelta(days=1)
    streak = 0
    streak_end = None
    while day_counts.get(cur.isoformat(), 0) > 0:
        if streak == 0:
            streak_end = cur.isoformat()
        streak += 1
        cur -= timedelta(days=1)
    return streak, streak_end


def fetch_via_graphql(username: str, token: str) -> dict:
    today = datetime.now(timezone.utc).date()
    prev_start = date(today.year - 2, 1, 1)
    prev_end = date(today.year - 1, 12, 31)

    query_head = """
    query($login: String!, $fromPrev: DateTime!, $toPrev: DateTime!) {
      user(login: $login) {
        followers { totalCount }
        publicRepos: repositories(ownerAffiliations: OWNER, privacy: PUBLIC) { totalCount }
        contribCurrent: contributionsCollection {
          contributionCalendar {
            totalContributions
            weeks { contributionDays { date contributionCount } }
          }
        }
        contribPrev: contributionsCollection(from: $fromPrev, to: $toPrev) {
          contributionCalendar {
            weeks { contributionDays { date contributionCount } }
          }
        }
      }
    }
    """
    head = http_graphql(
        query_head,
        {
            "login": username,
            "fromPrev": f"{prev_start.isoformat()}T00:00:00Z",
            "toPrev": f"{prev_end.isoformat()}T23:59:59Z",
        },
        token,
    )["user"]

    # Paginate all public owned repositories to sum stars accurately
    stars_nonfork = 0
    stars_all = 0
    cursor = None
    while True:
        q_repos = """
        query($login: String!, $cursor: String) {
          user(login: $login) {
            repositories(first: 100, after: $cursor, ownerAffiliations: OWNER, privacy: PUBLIC) {
              pageInfo { hasNextPage endCursor }
              nodes { stargazerCount isFork }
            }
          }
        }
        """
        r = http_graphql(q_repos, {"login": username, "cursor": cursor}, token)["user"]["repositories"]
        for node in r["nodes"]:
            sc = int(node["stargazerCount"])
            stars_all += sc
            if not node["isFork"]:
                stars_nonfork += sc
        if not r["pageInfo"]["hasNextPage"]:
            break
        cursor = r["pageInfo"]["endCursor"]

    day_counts: dict[str, int] = {}
    for cal_key in ("contribPrev", "contribCurrent"):
        for week in head[cal_key]["contributionCalendar"]["weeks"]:
            for d in week["contributionDays"]:
                day_counts[d["date"]] = int(d["contributionCount"])

    streak, streak_end = compute_current_streak(day_counts)
    return {
        "username": username,
        "contributions_year": int(head["contribCurrent"]["contributionCalendar"]["totalContributions"]),
        "current_streak": streak,
        "streak_end": streak_end,
        "public_repos": int(head["publicRepos"]["totalCount"]),
        "stars": stars_nonfork,
        "stars_including_forks": stars_all,
        "followers": int(head["followers"]["totalCount"]),
        "source": "github-graphql",
        "updated_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
    }


def fetch_via_public(username: str) -> dict:
    user = json.loads(http_get(f"https://api.github.com/users/{username}"))
    repos = []
    page = 1
    while True:
        batch = json.loads(http_get(f"https://api.github.com/users/{username}/repos?per_page=100&type=owner&page={page}"))
        if not batch:
            break
        repos.extend(batch)
        page += 1

    stars_all = sum(int(r.get("stargazers_count", 0)) for r in repos)
    stars_nonfork = sum(int(r.get("stargazers_count", 0)) for r in repos if not r.get("fork"))

    html = http_get(f"https://github.com/users/{username}/contributions")
    m_total = re.search(r"([\d,]+)\s+contributions?\s+in\s+the\s+last\s+year", html, re.I)
    total_contrib = int(m_total.group(1).replace(",", "")) if m_total else 0

    day_id_to_date: dict[str, tuple[str, int]] = {}
    for m in re.finditer(r'<td[^>]*id="([^"]+)"[^>]*data-date="(\d{4}-\d{2}-\d{2})"[^>]*data-level="(\d)"', html):
        day_id_to_date[m.group(1)] = (m.group(2), int(m.group(3)))
    if not day_id_to_date:
        for m in re.finditer(r'data-date="(\d{4}-\d{2}-\d{2})"[^>]*id="([^"]+)"[^>]*data-level="(\d)"', html):
            day_id_to_date[m.group(2)] = (m.group(1), int(m.group(3)))

    day_counts: dict[str, int] = {}
    for m in re.finditer(r'<tool-tip[^>]*for="([^"]+)"[^>]*>(.*?)</tool-tip>', html, re.S):
        tid, body = m.group(1), re.sub(r"\s+", " ", m.group(2)).strip()
        if tid in day_id_to_date:
            dt, lvl = day_id_to_date[tid]
            if body.lower().startswith("no contribution"):
                cnt = 0
            else:
                mc = re.search(r"(\d+)\s+contribution", body, re.I)
                cnt = int(mc.group(1)) if mc else (1 if lvl > 0 else 0)
            day_counts[dt] = cnt

    streak, streak_end = compute_current_streak(day_counts)
    return {
        "username": username,
        "contributions_year": total_contrib,
        "current_streak": streak,
        "streak_end": streak_end,
        "public_repos": int(user["public_repos"]),
        "stars": stars_nonfork,
        "stars_including_forks": stars_all,
        "followers": int(user["followers"]),
        "source": "github-public-rest+calendar",
        "updated_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
    }


def fmt_num(n: int) -> str:
    return f"{n:,}"


def render_button_svg(
    *,
    filename: str,
    label: str,
    sub: str,
    value: str,
    unit: str,
    accent: str,
    icon_svg: str,
    delay_s: float,
    aria_label: str,
) -> Path:
    unit_tspan = f'<tspan dx="4" class="f-mono-m" font-size="13" fill="{accent}">{unit}</tspan>' if unit else ""

    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 228 76" width="100%" role="img" aria-label="{aria_label}">
  <defs>
    <clipPath id="btnClip"><rect x="0.5" y="0.5" width="227" height="75"/></clipPath>
    <linearGradient id="edgeSweep" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="{accent}" stop-opacity="0"/>
      <stop offset="50%" stop-color="{accent}" stop-opacity="0.95"/>
      <stop offset="100%" stop-color="{accent}" stop-opacity="0"/>
    </linearGradient>
  </defs>
  <style>
    @font-face {{
      font-family: "Archivo";
      font-style: normal;
      font-weight: 100 900;
      src: url("data:font/woff2;base64,{ef.ARCHIVO_NUM_WOFF2_B64}") format("woff2");
    }}
    @font-face {{
      font-family: "IBM Plex Mono";
      font-style: normal;
      font-weight: 400;
      src: url("data:font/woff2;base64,{ef.MONO_400_WOFF2_B64}") format("woff2");
    }}
    @font-face {{
      font-family: "IBM Plex Mono";
      font-style: normal;
      font-weight: 500;
      src: url("data:font/woff2;base64,{ef.MONO_500_WOFF2_B64}") format("woff2");
    }}
    .f-num    {{ font-family: "Archivo", sans-serif; font-weight: 700; font-variant-numeric: tabular-nums; }}
    .f-mono   {{ font-family: "IBM Plex Mono", monospace; font-weight: 400; }}
    .f-mono-m {{ font-family: "IBM Plex Mono", monospace; font-weight: 500; }}

    @keyframes edgePulse {{
      0%, 72%   {{ transform: translateX(-76px); opacity: 0; }}
      80%       {{ opacity: 0.95; }}
      94%       {{ transform: translateX(228px); opacity: 0; }}
      100%      {{ transform: translateX(228px); opacity: 0; }}
    }}
    @keyframes dotBreath {{
      0%, 100% {{ opacity: 0.42; }}
      50%      {{ opacity: 1; }}
    }}
    .sweep {{
      transform: translateX(-76px);
      opacity: 0;
      animation: edgePulse 10s ease-in-out {delay_s:.2f}s infinite;
    }}
    .dot {{
      opacity: 0.85;
      animation: dotBreath 4.6s ease-in-out {delay_s * 0.6:.2f}s infinite;
    }}
    @media (prefers-reduced-motion: reduce) {{
      * {{ animation: none !important; }}
    }}
  </style>

  <g clip-path="url(#btnClip)">
    <rect x="0.5" y="0.5" width="227" height="75" fill="{BG_CARD}" stroke="{LINE}" stroke-width="1"/>
    <!-- Subtle architectural corner ticks -->
    <path d="M 0.5 9 L 0.5 0.5 L 9 0.5" fill="none" stroke="{accent}" stroke-opacity="0.72" stroke-width="1.2"/>
    <path d="M 219 75.5 L 227.5 75.5 L 227.5 67" fill="none" stroke="{accent}" stroke-opacity="0.45" stroke-width="1.2"/>

    <!-- Travelling top hairline accent -->
    <rect x="0" y="0" width="76" height="1.8" fill="url(#edgeSweep)" class="sweep"/>

    <!-- Top label + live pulse dot -->
    <g transform="translate(15, 16)" stroke="{accent}" stroke-width="1.25" fill="none" stroke-linecap="round" stroke-linejoin="round">
      {icon_svg}
    </g>
    <text x="34" y="25.5" class="f-mono-m" font-size="9.4" letter-spacing="1.4" fill="{MUTED}">{label}</text>
    <circle cx="212" cy="22" r="2.2" fill="{accent}" class="dot"/>

    <!-- Live numeric readout -->
    <text x="15" y="59" class="f-num" font-size="29" letter-spacing="-0.8" fill="{TEXT}">{value}{unit_tspan}</text>
    <text x="213" y="59" text-anchor="end" class="f-mono" font-size="8.6" letter-spacing="1.1" fill="{MUTED_2}">{sub}</text>
  </g>
</svg>
"""
    out = OUT_DIR / filename
    out.write_text(svg, encoding="utf-8")
    validate_button_svg(out)
    return out


def validate_button_svg(path: Path) -> None:
    raw = path.read_text(encoding="utf-8")
    root = ET.fromstring(raw)
    forbidden = {"script", "foreignObject", "animate", "animateTransform", "animateMotion", "set"}
    for el in root.iter():
        tag = el.tag.split("}")[-1]
        if tag in forbidden:
            raise ValueError(f"{path.name}: forbidden tag <{tag}>")
    cleaned = raw.replace('xmlns="http://www.w3.org/2000/svg"', "")
    if re.search(r"https?://", cleaned):
        raise ValueError(f"{path.name}: external URL detected")
    if "prefers-reduced-motion: reduce" not in raw:
        raise ValueError(f"{path.name}: missing prefers-reduced-motion rule")
    if path.stat().st_size > 200 * 1024:
        raise ValueError(f"{path.name}: exceeds 200 KB")


def write_all_buttons(stats: dict) -> list[Path]:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    c = stats["contributions_year"]
    st = stats["current_streak"]
    rp = stats["public_repos"]
    sr = stats["stars"]
    fl = stats["followers"]

    specs = [
        {
            "filename": "stat-contributions.svg",
            "label": "CONTRIBUTIONS",
            "sub": "LAST 1Y",
            "value": fmt_num(c),
            "unit": "",
            "accent": CRYO,
            "delay_s": 0.0,
            "icon_svg": '<rect x="0" y="1" width="3.5" height="3.5"/><rect x="5.5" y="1" width="3.5" height="3.5"/><rect x="0" y="6.5" width="3.5" height="3.5"/><rect x="5.5" y="6.5" width="3.5" height="3.5" fill="#83bec5"/>',
            "aria_label": f"{fmt_num(c)} contributions in the last year",
        },
        {
            "filename": "stat-streak.svg",
            "label": "STREAK",
            "sub": "CURRENT",
            "value": fmt_num(st),
            "unit": "d",
            "accent": COPPER,
            "delay_s": -2.0,
            "icon_svg": '<polyline points="0,9 3.5,5.5 6,7.5 10.5,2"/><polyline points="7.5,2 10.5,2 10.5,5"/>',
            "aria_label": f"{fmt_num(st)} day current contribution streak",
        },
        {
            "filename": "stat-repos.svg",
            "label": "REPOSITORIES",
            "sub": "PUBLIC",
            "value": fmt_num(rp),
            "unit": "",
            "accent": CRYO,
            "delay_s": -4.0,
            "icon_svg": '<path d="M1.5 1.5h7v9h-7z"/><line x1="3.5" y1="4.5" x2="6.5" y2="4.5"/><line x1="3.5" y1="7.5" x2="6.5" y2="7.5"/>',
            "aria_label": f"{fmt_num(rp)} public repositories",
        },
        {
            "filename": "stat-stars.svg",
            "label": "STARS",
            "sub": "OWN REPOS",
            "value": fmt_num(sr),
            "unit": "",
            "accent": COPPER,
            "delay_s": -6.0,
            "icon_svg": '<polygon points="5.5,0.5 7,4 10.8,4.3 7.9,6.8 8.8,10.5 5.5,8.5 2.2,10.5 3.1,6.8 0.2,4.3 4,4"/>',
            "aria_label": f"{fmt_num(sr)} stars across own non-fork repositories",
        },
        {
            "filename": "stat-followers.svg",
            "label": "FOLLOWERS",
            "sub": "GITHUB",
            "value": fmt_num(fl),
            "unit": "",
            "accent": CRYO,
            "delay_s": -8.0,
            "icon_svg": '<circle cx="5.2" cy="3.6" r="2.3"/><path d="M1 10.5c0-2.3 1.9-3.8 4.2-3.8s4.2 1.5 4.2 3.8"/>',
            "aria_label": f"{fmt_num(fl)} GitHub followers",
        },
    ]
    return [render_button_svg(**s) for s in specs]


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--username", default="princevyas01")
    parser.add_argument("--from-json", help="Read stats from an existing JSON file instead of querying GitHub")
    args = parser.parse_args()

    if args.from_json:
        stats = json.loads(Path(args.from_json).read_text(encoding="utf-8"))
    else:
        token = os.environ.get("STATS_TOKEN") or os.environ.get("GITHUB_TOKEN")
        if token:
            try:
                stats = fetch_via_graphql(args.username, token)
            except Exception as exc:
                print(f"GraphQL failed ({exc}); falling back to public REST + calendar.", file=sys.stderr)
                stats = fetch_via_public(args.username)
        else:
            stats = fetch_via_public(args.username)

    DATA_DIR.mkdir(parents=True, exist_ok=True)
    # Write JSON only if metrics changed (keeps git history clean every 6h)
    prev = json.loads(DATA_JSON.read_text(encoding="utf-8")) if DATA_JSON.exists() else {}
    compare_keys = ("contributions_year", "current_streak", "public_repos", "stars", "followers")
    changed = any(prev.get(k) != stats.get(k) for k in compare_keys)
    if changed or not DATA_JSON.exists():
        DATA_JSON.write_text(json.dumps(stats, indent=2) + "\n", encoding="utf-8")
        print("Stats JSON updated.")
    else:
        print("Stats unchanged; keeping existing updated_at.")

    outputs = write_all_buttons(stats)
    for out in outputs:
        print(f"PASS {out.name:26s} {out.stat().st_size / 1024:5.1f} KB")
    print(json.dumps({k: stats[k] for k in compare_keys}, indent=2))


if __name__ == "__main__":
    main()
