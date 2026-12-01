#!/usr/bin/env python3
"""Generate animated SVG profile cards for Shaijo George's GitHub README.

Usage:
    GITHUB_TOKEN=... python profile/render.py
    STATIC=1 python profile/render.py
"""

from __future__ import annotations

import base64
import datetime as dt
import hashlib
import html
import io
import json
import math
import os
import re
import sys
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any

from fontTools.subset import Options as SubsetOptions
from fontTools.subset import Subsetter
from fontTools.ttLib import TTFont
from PIL import Image, ImageDraw

# ---------------------------------------------------------------------------
# Paths & Environment
# ---------------------------------------------------------------------------
ROOT_DIR = Path(__file__).resolve().parent
CARDS_DIR = ROOT_DIR / "cards"
FONTS_DIR = ROOT_DIR / "fonts"
ICONS_PATH = ROOT_DIR / "icons.json"

STATIC_MODE = os.environ.get("STATIC", "0").strip() in {"1", "true", "TRUE", "yes"}
GITHUB_TOKEN = os.environ.get("GITHUB_TOKEN", "").strip()
USERNAME = os.environ.get("GITHUB_USERNAME", "ShaijoGeorge").strip() or "ShaijoGeorge"

# ---------------------------------------------------------------------------
# Palette (Charcoal + Warm Accents, never purple/cyan neon)
# ---------------------------------------------------------------------------
BG_CARD = "#0F1012"
BG_ELEV = "#16181D"
BG_ELEV2 = "#1D2027"
BORDER = "#26292E"
TEXT_PRIMARY = "#F3EEE6"
TEXT_MUTED = "#A29C94"

TANGERINE = "#FF8A3D"
BUTTER = "#FFD45C"
SAGE = "#8FD694"
BLUSH = "#FF9EB1"

HEAT_SCALE = ["#1C1E22", "#2E4429", "#4C7A38", "#8FD694", "#FFD45C", "#FF8A3D"]

# ---------------------------------------------------------------------------
# Profile Configuration (Keep sensitive/private details out of public profile)
# ---------------------------------------------------------------------------
PROFILE_CONFIG = {
    "name": "Shaijo George",
    "username": USERNAME,
    "roles": [
        "Software Engineer",
        "Full Stack Developer",
        "ERP & CRM Developer",
        "Mobile App Developer",
        "AI-powered Developer",
    ],
    "location": "Kerala, India",
    "education": "B.E. Computer Science & Engineering · 2020-2024",
    "learning": "Exploring modern tech to craft useful, people-first software",
    "status": "shipping clean code",
    "email": "shaijokuttikkatt@gmail.com",
    "linkedin": "https://www.linkedin.com/in/shaijogeorge",
    "portfolio": "https://shaijogeorge.vercel.app/",
    # Add handles & counts when ready
    "coding_platforms": [
        {
            "key": "leetcode",
            "name": "LeetCode",
            "color": TANGERINE,
            "url": "https://leetcode.com/",
            "handle": "handle soon",
            "count": 0,
            "unit": "solved",
            "target": 200,
            "note": "Count pending · link coming soon",
        },
        {
            "key": "codechef",
            "name": "CodeChef",
            "color": BLUSH,
            "url": "https://www.codechef.com/",
            "handle": "handle soon",
            "count": 0,
            "unit": "rating",
            "target": 1600,
            "note": "Count pending · link coming soon",
        },
        {
            "key": "geeksforgeeks",
            "name": "GeeksforGeeks",
            "color": SAGE,
            "url": "https://www.geeksforgeeks.org/",
            "handle": "handle soon",
            "count": 0,
            "unit": "solved",
            "target": 150,
            "note": "Count pending · link coming soon",
        },
        {
            "key": "hackerrank",
            "name": "HackerRank",
            "color": BUTTER,
            "url": "https://www.hackerrank.com/",
            "handle": "handle soon",
            "count": 0,
            "unit": "badges",
            "target": 10,
            "note": "Count pending · link coming soon",
        },
    ],
    "projects": [
        {
            "slug": "Verso",
            "url": "https://github.com/ShaijoGeorge/Verso",
            "color": TANGERINE,
            "line1": "Offline-first scripture & habit tracker with multi-canon",
            "line2": "sync, Drift SQLite, and walk-back streak analytics.",
            "language": "Dart",
            "tech": [
                ("flutter", "Flutter"),
                ("supabase", "Supabase"),
                ("sqlite", "SQLite"),
            ],
        },
        {
            "slug": "simplify-them",
            "url": "https://github.com/ShaijoGeorge/simplify-them",
            "color": BLUSH,
            "line1": "Multi-tenant insurance ERP with Doctrine row-level",
            "line2": "isolation, dynamic RBAC, and Indian GST/TDS engines.",
            "language": "PHP",
            "tech": [
                ("symfony", "Symfony"),
                ("doctrine", "Doctrine"),
                ("mysql", "MySQL"),
            ],
        },
        {
            "slug": "Ezquela-Attendance",
            "url": "https://github.com/ShaijoGeorge/Ezquela-Attendance",
            "color": SAGE,
            "line1": "Real-time face recognition attendance & institution",
            "line2": "portal built with OpenCV LBPH, Flask, and Docker.",
            "language": "Python",
            "tech": [
                ("flask", "Flask"),
                ("opencv", "OpenCV"),
                ("docker", "Docker"),
            ],
        },
        {
            "slug": "Parampara",
            "url": "https://github.com/ShaijoGeorge/Parampara",
            "color": BUTTER,
            "line1": "Sovereign offline-first family tree lineage canvas with",
            "line2": "IndexedDB persistence and interactive hierarchy flows.",
            "language": "TypeScript",
            "tech": [
                ("react", "React"),
                ("vite", "Vite"),
                ("tailwindcss", "Tailwind"),
            ],
        },
    ],
    "links": [
        {"id": "github", "icon": "github", "label": "GitHub", "url": "https://github.com/ShaijoGeorge", "accent": TEXT_PRIMARY},
        {"id": "linkedin", "icon": "linkedin", "label": "LinkedIn", "url": "https://www.linkedin.com/in/shaijogeorge", "accent": TANGERINE},
        {"id": "email", "icon": "gmail", "label": "Email", "url": "mailto:shaijokuttikkatt@gmail.com", "accent": BLUSH},
        {"id": "portfolio", "icon": "portfolio", "label": "Portfolio", "url": "https://shaijogeorge.vercel.app/", "accent": BUTTER},
        # {"id": "leetcode", "icon": "leetcode", "label": "LeetCode", "url": "https://leetcode.com/", "accent": TANGERINE},
        # {"id": "codechef", "icon": "codechef", "label": "CodeChef", "url": "https://www.codechef.com/", "accent": SAGE},
        # {"id": "hackerrank", "icon": "hackerrank", "label": "HackerRank", "url": "https://www.hackerrank.com/", "accent": SAGE},
        # {"id": "geeksforgeeks", "icon": "geeksforgeeks", "label": "GFG", "url": "https://www.geeksforgeeks.org/", "accent": SAGE},
    ],
}

# 36 Tech Stack tools across 3 rings (12 each)
TECH_RINGS = [
    {
        "title": "BACKEND & LANGUAGES",
        "color": TANGERINE,
        "tilt_deg": -13.0,
        "direction": 1,
        "tools": [
            ("php", "PHP"),
            ("symfony", "Symfony"),
            ("doctrine", "Doctrine"),
            ("python", "Python"),
            ("fastapi", "FastAPI"),
            ("flask", "Flask"),
            ("dart", "Dart"),
            ("javascript", "JS"),
            ("typescript", "TS"),
            ("cplusplus", "C++"),
            ("c", "C"),
            ("go", "Go"),
        ],
    },
    {
        "title": "FRONTEND & MOBILE",
        "color": SAGE,
        "tilt_deg": 11.0,
        "direction": -1,
        "tools": [
            ("flutter", "Flutter"),
            ("react", "React"),
            ("vuedotjs", "Vue.js"),
            ("tailwindcss", "Tailwind"),
            ("bootstrap", "Bootstrap"),
            ("html5", "HTML5"),
            ("css", "CSS"),
            ("vite", "Vite"),
            ("framer", "Motion"),
            ("materialdesign", "Material"),
            ("android", "Android"),
            ("apple", "iOS"),
        ],
    },
    {
        "title": "DATA, CLOUD & DEVOPS",
        "color": BUTTER,
        "tilt_deg": -13.0,
        "direction": 1,
        "tools": [
            ("mysql", "MySQL"),
            ("postgresql", "Postgres"),
            ("sqlite", "SQLite"),
            ("supabase", "Supabase"),
            ("redis", "Redis"),
            ("firebase", "Firebase"),
            ("docker", "Docker"),
            ("githubactions", "Actions"),
            ("nginx", "Nginx"),
            ("linux", "Linux"),
            ("git", "Git"),
            ("jira", "Jira"),
        ],
    },
]

# ---------------------------------------------------------------------------
# XML / Color / Math Helpers
# ---------------------------------------------------------------------------
def esc(text: Any) -> str:
    """Escape text for safe XML/SVG embedding."""
    return html.escape(str(text), quote=True)


def clamp(val: float, lo: float, hi: float) -> float:
    return max(lo, min(hi, val))


def hex_to_rgb(hex_color: str) -> tuple[int, int, int]:
    h = hex_color.lstrip("#")
    if len(h) == 3:
        h = "".join(c * 2 for c in h)
    return int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)


def rgb_to_hex(r: int, g: int, b: int) -> str:
    return f"#{int(clamp(r, 0, 255)):02X}{int(clamp(g, 0, 255)):02X}{int(clamp(b, 0, 255)):02X}"


def rel_luminance(hex_color: str) -> float:
    r, g, b = (c / 255.0 for c in hex_to_rgb(hex_color))
    def lin(c: float) -> float:
        return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4
    return 0.2126 * lin(r) + 0.7152 * lin(g) + 0.0722 * lin(b)


def darken_for_cream(hex_color: str) -> str:
    """Darken very light brand colours so they remain crisp on glossy cream spheres."""
    r, g, b = hex_to_rgb(hex_color)
    lum = rel_luminance(hex_color)
    if lum <= 0.36:
        return f"#{hex_color.lstrip('#').upper()}"
    factor = 0.42 if lum > 0.65 else 0.56
    return rgb_to_hex(int(r * factor), int(g * factor), int(b * factor))


def blend_hex(c1: str, c2: str, t: float) -> str:
    t = clamp(t, 0.0, 1.0)
    r1, g1, b1 = hex_to_rgb(c1)
    r2, g2, b2 = hex_to_rgb(c2)
    return rgb_to_hex(
        round(r1 + (r2 - r1) * t),
        round(g1 + (g2 - g1) * t),
        round(b1 + (b2 - b1) * t),
    )


def fmt_compact(n: int) -> str:
    if n >= 1_000_000:
        return f"{n / 1_000_000:.1f}M"
    if n >= 10_000:
        return f"{n / 1_000:.1f}k"
    return f"{n:,}"


def fmt_date_short(iso_date: str) -> str:
    try:
        d = dt.date.fromisoformat(iso_date[:10])
        return d.strftime("%b %d, %Y")
    except Exception:
        return iso_date


def fmt_date_range(start_iso: str, end_iso: str) -> str:
    try:
        d1 = dt.date.fromisoformat(start_iso[:10])
        d2 = dt.date.fromisoformat(end_iso[:10])
        if d1.year == d2.year:
            return f"{d1.strftime('%b %d')} - {d2.strftime('%b %d, %Y')}"
        return f"{d1.strftime('%b %d, %Y')} - {d2.strftime('%b %d, %Y')}"
    except Exception:
        return f"{start_iso} - {end_iso}"


# ---------------------------------------------------------------------------
# Font Subsetting & Exact hmtx Width Measurement
# ---------------------------------------------------------------------------
FONT_FILES = {
    ("Bricolage Grotesque", 500): FONTS_DIR / "bricolage-grotesque-latin-500-normal.woff",
    ("Bricolage Grotesque", 700): FONTS_DIR / "bricolage-grotesque-latin-700-normal.woff",
    ("Bricolage Grotesque", 800): FONTS_DIR / "bricolage-grotesque-latin-800-normal.woff",
    ("Fragment Mono", 400): FONTS_DIR / "fragment-mono-latin-400-normal.woff",
}


class FontManager:
    """Loads WOFF fonts, measures exact text widths from hmtx, and subsets per card."""

    def __init__(self) -> None:
        self.fonts: dict[tuple[str, int], TTFont] = {}
        self.cmaps: dict[tuple[str, int], dict[int, str]] = {}
        self.hmtx: dict[tuple[str, int], dict[str, tuple[int, int]]] = {}
        self.upm: dict[tuple[str, int], int] = {}
        for key, path in FONT_FILES.items():
            tt = TTFont(str(path))
            self.fonts[key] = tt
            self.cmaps[key] = tt.getBestCmap() or {}
            self.hmtx[key] = tt["hmtx"].metrics
            self.upm[key] = tt["head"].unitsPerEm

    def text_width(self, text: str, family: str, weight: int, size_px: float, letter_spacing: float = 0.0) -> float:
        key = (family, weight)
        cmap = self.cmaps[key]
        metrics = self.hmtx[key]
        upm = self.upm[key]
        space_glyph = cmap.get(32, "space")
        default_adv = metrics.get(space_glyph, (600, 0))[0]
        total_units = 0
        for ch in text:
            gname = cmap.get(ord(ch))
            if gname and gname in metrics:
                total_units += metrics[gname][0]
            else:
                total_units += default_adv
        px = (total_units / upm) * size_px
        if len(text) > 1 and letter_spacing:
            px += (len(text) - 1) * letter_spacing
        return px

    def wrap_text(self, text: str, family: str, weight: int, size_px: float, max_width: float) -> list[str]:
        words = text.split()
        if not words:
            return [""]
        lines: list[str] = []
        cur = words[0]
        for w in words[1:]:
            candidate = f"{cur} {w}"
            if self.text_width(candidate, family, weight, size_px) <= max_width:
                cur = candidate
            else:
                lines.append(cur)
                cur = w
        lines.append(cur)
        return lines

    def subset_woff_b64(self, family: str, weight: int, chars: set[str]) -> str:
        path = FONT_FILES[(family, weight)]
        tt = TTFont(str(path))
        opts = SubsetOptions()
        opts.flavor = "woff"
        opts.layout_features = ["kern", "liga"]
        subsetter = Subsetter(options=opts)
        text = "".join(sorted(chars | {" "}))
        subsetter.populate(text=text)
        subsetter.subset(tt)
        buf = io.BytesIO()
        tt.save(buf)
        return base64.b64encode(buf.getvalue()).decode("ascii")


class FontCollector:
    """Tracks exact characters used per font inside a single card."""

    def __init__(self, fm: FontManager) -> None:
        self.fm = fm
        self.used: dict[tuple[str, int], set[str]] = {}

    def track(self, text: str, family: str = "Bricolage Grotesque", weight: int = 500) -> str:
        key = (family, weight)
        s = self.used.setdefault(key, set())
        s.update(str(text))
        return str(text)

    def width(self, text: str, family: str, weight: int, size_px: float, letter_spacing: float = 0.0) -> float:
        self.track(text, family, weight)
        return self.fm.text_width(text, family, weight, size_px, letter_spacing)

    def font_face_css(self) -> str:
        blocks = []
        for (family, weight), chars in sorted(self.used.items()):
            if not chars:
                continue
            b64 = self.fm.subset_woff_b64(family, weight, chars)
            blocks.append(
                f"@font-face{{"
                f"font-family:'{family}';"
                f"font-weight:{weight};"
                f"font-style:normal;"
                f"src:url('data:font/woff;base64,{b64}') format('woff');"
                f"}}"
            )
        return "\n".join(blocks)


# ---------------------------------------------------------------------------
# SVG Wrapper & Icon Helpers
# ---------------------------------------------------------------------------
def load_icons() -> dict[str, dict[str, str]]:
    with ICONS_PATH.open("r", encoding="utf-8") as fh:
        return json.load(fh)


def icon_svg(
    icons: dict[str, dict[str, str]],
    slug: str,
    x: float,
    y: float,
    size: float,
    fill: str,
    opacity: float = 1.0,
) -> str:
    data = icons.get(slug)
    if not data:
        return ""
    scale = size / 24.0
    op_attr = f' opacity="{opacity:.3f}"' if opacity < 1.0 else ""
    return (
        f'<g transform="translate({x:.2f},{y:.2f}) scale({scale:.5f})"{op_attr}>'
        f'<path d="{esc(data["path"])}" fill="{esc(fill)}"/>'
        f"</g>"
    )


def wrap_svg(
    width: int,
    height: int,
    fc: FontCollector,
    css: str,
    defs: str,
    body: str,
    title: str = "",
) -> str:
    reduced_css = (
        "@media (prefers-reduced-motion: reduce){"
        "*,*::before,*::after{animation:none !important;transition:none !important;}"
        ".anim-only{display:none !important;}"
        ".static-show{opacity:1 !important;transform:none !important;}"
        "}"
    )
    if STATIC_MODE:
        reduced_css += (
            "\n*,*::before,*::after{animation:none !important;transition:none !important;}"
            "\n.anim-only{display:none !important;}"
            "\n.static-show{opacity:1 !important;transform:none !important;}"
        )
    full_css = f"{fc.font_face_css()}\n*{{\nbox-sizing:border-box;\n}}\n{css}\n{reduced_css}"
    title_el = f"<title>{esc(title)}</title>" if title else ""
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
        f'viewBox="0 0 {width} {height}" role="img" aria-label="{esc(title)}">\n'
        f"{title_el}\n"
        f"<defs>\n{defs}\n<style>\n{full_css}\n</style>\n</defs>\n"
        f"{body}\n"
        f"</svg>\n"
    )


def card_frame(width: int, height: int, radius: int = 18) -> str:
    return (
        f'<rect x="0.75" y="0.75" width="{width - 1.5:.2f}" height="{height - 1.5:.2f}" '
        f'rx="{radius}" fill="{BG_CARD}" stroke="{BORDER}" stroke-width="1.5"/>'
    )


# ---------------------------------------------------------------------------
# Data Fetching (GitHub GraphQL + Achievements Scraper + Avatar Sampler)
# ---------------------------------------------------------------------------
GRAPHQL_QUERY = """
query($login: String!) {
  user(login: $login) {
    name
    avatarUrl(size: 460)
    createdAt
    followers { totalCount }
    repositories(first: 100, ownerAffiliations: OWNER, isFork: false, orderBy: {field: UPDATED_AT, direction: DESC}) {
      totalCount
      nodes {
        name
        stargazerCount
        forkCount
        isPrivate
        languages(first: 10, orderBy: {field: SIZE, direction: DESC}) {
          edges {
            size
            node { name color }
          }
        }
      }
    }
    repositoriesContributedTo(first: 1, contributionTypes: [COMMIT, PULL_REQUEST, ISSUE, REPOSITORY]) {
      totalCount
    }
    contributionsCollection {
      totalCommitContributions
      totalPullRequestContributions
      totalIssueContributions
      restrictedContributionsCount
      contributionCalendar {
        totalContributions
        weeks {
          contributionDays {
            date
            contributionCount
            weekday
          }
        }
      }
    }
  }
}
"""


def http_get(url: str, headers: dict[str, str] | None = None, timeout: int = 15) -> bytes:
    req = urllib.request.Request(url, headers=headers or {"User-Agent": "ShaijoGeorge-Profile-Generator"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.read()


def scrape_achievements(username: str) -> tuple[list[dict[str, str]], bool]:
    """Scrape earned achievements and tiers from GitHub profile achievements tab."""
    url = f"https://github.com/{username}?tab=achievements"
    try:
        raw = http_get(url, headers={"User-Agent": "Mozilla/5.0"}).decode("utf-8", "ignore")
        matches = re.findall(r'alt="Achievement:\s*([^"]+)"(.*?)(?=alt="Achievement:|$)', raw, re.S)
        seen: set[str] = set()
        items: list[dict[str, str]] = []
        for name, chunk in matches:
            name = name.strip()
            if not name or name in seen:
                continue
            seen.add(name)
            tier_m = re.search(r"achievement-tier-label[^>]*>\s*([^<\s]+)", chunk)
            tier = tier_m.group(1).strip() if tier_m else "x1"
            items.append({"name": name, "tier": tier})
        if items:
            return items, True
    except Exception:
        pass
    return [
        {"name": "Pull Shark", "tier": "x3"},
        {"name": "Quickdraw", "tier": "x1"},
        {"name": "YOLO", "tier": "x1"},
    ], False


def fetch_avatar_and_tiles(avatar_url: str) -> tuple[str, list[dict[str, Any]], bool]:
    """Fetch GitHub avatar, encode circular PNG data URI, and sample ~450 colour tiles."""
    img: Image.Image | None = None
    live = False
    for url in [avatar_url, f"https://avatars.githubusercontent.com/{USERNAME}?size=320"]:
        if not url:
            continue
        try:
            data = http_get(url, timeout=15)
            img = Image.open(io.BytesIO(data)).convert("RGBA")
            live = True
            break
        except Exception:
            continue

    if img is None:
        # Procedural warm portrait fallback
        img = Image.new("RGBA", (240, 240), (15, 16, 18, 255))
        draw = ImageDraw.Draw(img)
        for y in range(240):
            for x in range(0, 240, 4):
                t = (x + y) / 480.0
                c = blend_hex(TANGERINE, BLUSH, t) if y < 120 else blend_hex(SAGE, BUTTER, t)
                r, g, b = hex_to_rgb(c)
                draw.rectangle([x, y, x + 3, y], fill=(r, g, b, 255))
        draw.ellipse([78, 52, 162, 136], fill=(243, 238, 230, 255))
        draw.ellipse([48, 146, 192, 250], fill=(255, 138, 61, 255))

    # Crop square & create circular avatar PNG at 220x220
    w, h = img.size
    side = min(w, h)
    left = (w - side) // 2
    top = (h - side) // 2
    sq = img.crop((left, top, left + side, top + side)).resize((220, 220), Image.Resampling.LANCZOS)

    mask = Image.new("L", (220, 220), 0)
    ImageDraw.Draw(mask).ellipse((0, 0, 219, 219), fill=255)
    circ = Image.new("RGBA", (220, 220), (0, 0, 0, 0))
    circ.paste(sq, (0, 0), mask)
    buf = io.BytesIO()
    circ.save(buf, format="PNG", optimize=True)
    avatar_b64 = "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode("ascii")

    # Sample ~450 tiles on a 24x24 grid masked to circle radius <= 12.0 (~452 tiles)
    grid_n = 24
    small = sq.convert("RGB").resize((grid_n, grid_n), Image.Resampling.BOX)
    tiles: list[dict[str, Any]] = []
    center = (grid_n - 1) / 2.0
    tile_r = 96.0
    cell_px = (tile_r * 2.0) / grid_n
    for gy in range(grid_n):
        for gx in range(grid_n):
            nx = (gx - center) / (grid_n / 2.0)
            ny = (gy - center) / (grid_n / 2.0)
            if nx * nx + ny * ny > 0.99:
                continue
            r, g, b = small.getpixel((gx, gy))
            seed = hashlib.sha256(f"{gx}:{gy}".encode()).digest()
            angle = (seed[0] / 255.0) * math.tau
            dist = 42.0 + (seed[1] / 255.0) * 76.0
            dx = math.cos(angle) * dist
            dy = math.sin(angle) * dist
            rot = ((seed[2] / 255.0) - 0.5) * 260.0
            delay = (seed[3] / 255.0) * 1.4
            tiles.append({
                "x": (gx - grid_n / 2.0) * cell_px,
                "y": (gy - grid_n / 2.0) * cell_px,
                "w": cell_px + 0.6,
                "color": rgb_to_hex(r, g, b),
                "dx": dx,
                "dy": dy,
                "rot": rot,
                "delay": delay,
            })
    return avatar_b64, tiles, live


def build_sample_weeks() -> list[dict[str, Any]]:
    """Generate realistic 53-week sample contribution calendar ending today."""
    today = dt.date.today()
    # Find Sunday of week 52 weeks ago
    days_since_sunday = (today.weekday() + 1) % 7
    end_sunday = today - dt.timedelta(days=days_since_sunday)
    start_sunday = end_sunday - dt.timedelta(weeks=52)
    weeks: list[dict[str, Any]] = []
    cur = start_sunday
    for w_idx in range(53):
        days = []
        for wd in range(7):
            if cur > today:
                break
            h = int(hashlib.md5(cur.isoformat().encode()).hexdigest()[:4], 16)
            # Weekday bias + seasonal wave for organic look
            wave = 0.55 + 0.45 * math.sin(w_idx * 0.28 + wd * 0.4)
            active = (h % 100) < (74 if wd in (1, 2, 3, 4) else 52)
            cnt = 0
            if active:
                cnt = max(1, int(((h >> 4) % 11) * wave + 1))
            if w_idx == 41 and wd == 3:
                cnt = 18  # clear busiest peak for visual inspection
            days.append({"date": cur.isoformat(), "contributionCount": cnt, "weekday": wd})
            cur += dt.timedelta(days=1)
        if days:
            weeks.append({"contributionDays": days})
    return weeks


def enrich_public_rest(data: dict[str, Any]) -> None:
    """Best-effort public REST/contributions fetch when GITHUB_TOKEN is not provided."""
    try:
        user_json = json.loads(http_get(f"https://api.github.com/users/{USERNAME}").decode("utf-8"))
        data["followers"] = user_json.get("followers", data["followers"])
        data["repos"] = user_json.get("public_repos", data["repos"])
        data["created_at"] = user_json.get("created_at", data["created_at"])
        data["avatar_url"] = user_json.get("avatar_url", data["avatar_url"])
    except Exception:
        pass

    try:
        repos_json = json.loads(
            http_get(f"https://api.github.com/users/{USERNAME}/repos?per_page=100&type=owner").decode("utf-8")
        )
        if isinstance(repos_json, list) and repos_json:
            stars = sum(int(r.get("stargazers_count", 0)) for r in repos_json if not r.get("fork"))
            data["stars"] = stars
            lang_counts: dict[str, int] = {}
            for r in repos_json:
                if r.get("fork"):
                    continue
                lang = r.get("language")
                if lang:
                    lang_counts[lang] = lang_counts.get(lang, 0) + max(1000, int(r.get("size", 10)) * 1024)
            if lang_counts:
                total_b = sum(lang_counts.values())
                data["languages"] = [
                    {"name": k, "bytes": v, "pct": v * 100.0 / total_b}
                    for k, v in sorted(lang_counts.items(), key=lambda kv: -kv[1])[:6]
                ]
    except Exception:
        pass

    try:
        chtml = http_get(
            f"https://github.com/users/{USERNAME}/contributions",
            headers={"User-Agent": "Mozilla/5.0", "X-Requested-With": "XMLHttpRequest"},
        ).decode("utf-8", "ignore")
        # Extract data-date and level; parse tooltips if present
        day_matches = re.findall(r'data-date="(\d{4}-\d{2}-\d{2})"[^>]*data-level="(\d)"', chtml)
        tip_map: dict[str, int] = {}
        for m in re.finditer(r'for="contribution-day-component-(\d+)-(\d+)"[^>]*>([^<]+)<', chtml):
            pass
        # Match by id -> tool-tip text
        id_to_date = dict(re.findall(r'id="(contribution-day-component-[^"]+)"[^>]*data-date="(\d{4}-\d{2}-\d{2})"', chtml))
        for cid, dt_str in id_to_date.items():
            tm = re.search(rf'for="{re.escape(cid)}"[^>]*>([^<]+)<', chtml)
            if tm:
                txt = tm.group(1).strip()
                if txt.startswith("No "):
                    tip_map[dt_str] = 0
                else:
                    nm = re.search(r"(\d+)\s+contribution", txt)
                    if nm:
                        tip_map[dt_str] = int(nm.group(1))
        if day_matches:
            level_est = {"0": 0, "1": 2, "2": 5, "3": 9, "4": 14}
            parsed_days = []
            for d_str, lvl in sorted(day_matches):
                cnt = tip_map.get(d_str, level_est.get(lvl, 0))
                wd = (dt.date.fromisoformat(d_str).weekday() + 1) % 7
                parsed_days.append({"date": d_str, "contributionCount": cnt, "weekday": wd})
            weeks: list[dict[str, Any]] = []
            cur_week: list[dict[str, Any]] = []
            for d_item in parsed_days:
                if d_item["weekday"] == 0 and cur_week:
                    weeks.append({"contributionDays": cur_week})
                    cur_week = []
                cur_week.append(d_item)
            if cur_week:
                weeks.append({"contributionDays": cur_week})
            data["weeks"] = weeks[-53:]
            hdr = re.search(r"([\d,]+)\s+contributions\s+in\s+the\s+last\s+year", chtml)
            if hdr:
                data["yearly_contributions"] = int(hdr.group(1).replace(",", ""))
            else:
                data["yearly_contributions"] = sum(d["contributionCount"] for w in data["weeks"] for d in w["contributionDays"])
    except Exception:
        pass


def compute_streaks(days: list[dict[str, Any]]) -> dict[str, Any]:
    if not days:
        today_s = dt.date.today().isoformat()
        return {
            "total": 0,
            "current": 0,
            "current_start": today_s,
            "current_end": today_s,
            "longest": 0,
            "longest_start": today_s,
            "longest_end": today_s,
            "first_date": today_s,
            "last_date": today_s,
        }

    total = sum(d["contributionCount"] for d in days)
    longest = 0
    longest_start = days[0]["date"]
    longest_end = days[0]["date"]
    run = 0
    run_start = days[0]["date"]
    for d in days:
        if d["contributionCount"] > 0:
            if run == 0:
                run_start = d["date"]
            run += 1
            if run >= longest:
                longest = run
                longest_start = run_start
                longest_end = d["date"]
        else:
            run = 0

    # Current streak: walk backwards from today (allowing today == 0 if yesterday > 0)
    idx = len(days) - 1
    if idx >= 0 and days[idx]["contributionCount"] == 0:
        idx -= 1
    cur = 0
    cur_end = days[idx]["date"] if idx >= 0 else days[-1]["date"]
    cur_start = cur_end
    while idx >= 0 and days[idx]["contributionCount"] > 0:
        cur += 1
        cur_start = days[idx]["date"]
        idx -= 1

    return {
        "total": total,
        "current": cur,
        "current_start": cur_start,
        "current_end": cur_end,
        "longest": longest,
        "longest_start": longest_start,
        "longest_end": longest_end,
        "first_date": days[0]["date"],
        "last_date": days[-1]["date"],
    }


def fetch_github_data() -> dict[str, Any]:
    """Fetch full GitHub stats via GraphQL when GITHUB_TOKEN is available, else sample/public fallback."""
    sample_weeks = build_sample_weeks()
    data: dict[str, Any] = {
        "is_sample": True,
        "sample_label": "sample data (set GITHUB_TOKEN for live API)",
        "avatar_url": f"https://avatars.githubusercontent.com/{USERNAME}?size=320",
        "created_at": "2022-01-06T10:22:50Z",
        "followers": 8,
        "stars": 2,
        "repos": 49,
        "contributed_to": 6,
        "commits": 940,
        "prs": 84,
        "issues": 21,
        "yearly_contributions": 1286,
        "weeks": sample_weeks,
        "languages": [
            {"name": "Dart", "bytes": 482000, "pct": 34.2},
            {"name": "PHP", "bytes": 395000, "pct": 28.0},
            {"name": "TypeScript", "bytes": 241000, "pct": 17.1},
            {"name": "Python", "bytes": 168000, "pct": 11.9},
            {"name": "JavaScript", "bytes": 78000, "pct": 5.5},
            {"name": "CSS", "bytes": 46000, "pct": 3.3},
        ],
    }

    if GITHUB_TOKEN:
        try:
            payload = json.dumps({"query": GRAPHQL_QUERY, "variables": {"login": USERNAME}}).encode("utf-8")
            req = urllib.request.Request(
                "https://api.github.com/graphql",
                data=payload,
                headers={
                    "Authorization": f"Bearer {GITHUB_TOKEN}",
                    "Content-Type": "application/json",
                    "User-Agent": "ShaijoGeorge-Profile-Generator",
                },
            )
            with urllib.request.urlopen(req, timeout=20) as resp:
                res = json.loads(resp.read().decode("utf-8"))
            user = (res.get("data") or {}).get("user")
            if user:
                data["is_sample"] = False
                data["sample_label"] = "live GitHub GraphQL"
                data["avatar_url"] = user.get("avatarUrl") or data["avatar_url"]
                data["created_at"] = user.get("createdAt") or data["created_at"]
                data["followers"] = (user.get("followers") or {}).get("totalCount", 0)
                repos_obj = user.get("repositories") or {}
                data["repos"] = repos_obj.get("totalCount", 0)
                repo_nodes = repos_obj.get("nodes") or []
                data["stars"] = sum(int(r.get("stargazerCount", 0)) for r in repo_nodes)
                data["contributed_to"] = (user.get("repositoriesContributedTo") or {}).get("totalCount", 0)

                cc = user.get("contributionsCollection") or {}
                data["commits"] = int(cc.get("totalCommitContributions", 0)) + int(cc.get("restrictedContributionsCount", 0))
                data["prs"] = int(cc.get("totalPullRequestContributions", 0))
                data["issues"] = int(cc.get("totalIssueContributions", 0))
                cal = cc.get("contributionCalendar") or {}
                data["yearly_contributions"] = int(cal.get("totalContributions", 0))
                if cal.get("weeks"):
                    data["weeks"] = cal["weeks"][-53:]

                lang_bytes: dict[str, int] = {}
                for r in repo_nodes:
                    for edge in ((r.get("languages") or {}).get("edges") or []):
                        lname = (edge.get("node") or {}).get("name")
                        lsize = int(edge.get("size", 0))
                        if lname and lsize > 0:
                            lang_bytes[lname] = lang_bytes.get(lname, 0) + lsize
                if lang_bytes:
                    total_b = sum(lang_bytes.values())
                    data["languages"] = [
                        {"name": k, "bytes": v, "pct": v * 100.0 / total_b}
                        for k, v in sorted(lang_bytes.items(), key=lambda kv: -kv[1])[:6]
                    ]
        except Exception as exc:
            print(f"[warn] GraphQL fetch failed, using fallback: {exc}", file=sys.stderr)

    if data["is_sample"]:
        enrich_public_rest(data)

    # Flatten days & compute streak metrics
    flat_days = [d for w in data["weeks"] for d in w.get("contributionDays", [])]
    data["days"] = flat_days
    data["streak"] = compute_streaks(flat_days)

    # Account age in years
    try:
        created = dt.date.fromisoformat(data["created_at"][:10])
        years = max(1.0, (dt.date.today() - created).days / 365.25)
    except Exception:
        years = 4.9
    data["years"] = round(years, 1)

    achievements, ach_live = scrape_achievements(USERNAME)
    data["achievements"] = achievements
    data["achievements_live"] = ach_live

    avatar_b64, tiles, av_live = fetch_avatar_and_tiles(data["avatar_url"])
    data["avatar_b64"] = avatar_b64
    data["avatar_tiles"] = tiles
    data["avatar_live"] = av_live
    return data


# ---------------------------------------------------------------------------
# Card 1: Header (1280 x 430)
# ---------------------------------------------------------------------------
def build_header(fm: FontManager, icons: dict[str, Any], data: dict[str, Any]) -> str:
    W, H = 1280, 430
    fc = FontCollector(fm)

    cx, cy = 218.0, 215.0
    # 52 weekly radial bars
    weeks = data["weeks"][-52:]
    week_totals = [sum(d["contributionCount"] for d in w.get("contributionDays", [])) for w in weeks]
    while len(week_totals) < 52:
        week_totals.insert(0, 0)
    max_wk = max(max(week_totals), 1)

    radial_bars = []
    for i, wt in enumerate(week_totals):
        ang = math.radians(i * (360.0 / 52.0) - 90.0)
        ratio = wt / max_wk
        r_in = 148.0
        r_out = r_in + 6.0 + ratio * 28.0
        x1 = cx + math.cos(ang) * r_in
        y1 = cy + math.sin(ang) * r_in
        x2 = cx + math.cos(ang) * r_out
        y2 = cy + math.sin(ang) * r_out
        heat_idx = 0 if wt == 0 else min(5, 1 + int(ratio * 4.99))
        col = HEAT_SCALE[heat_idx]
        radial_bars.append(
            f'<line x1="{x1:.2f}" y1="{y1:.2f}" x2="{x2:.2f}" y2="{y2:.2f}" '
            f'stroke="{col}" stroke-width="3.6" stroke-linecap="round" opacity="0.92"/>'
        )

    # 8 orbiting tech logos on dashed circle r=132
    orbit_slugs = ["php", "symfony", "flutter", "dart", "react", "python", "postgresql", "docker"]
    orbit_items = []
    for i, slug in enumerate(orbit_slugs):
        ang = math.radians(i * (360.0 / len(orbit_slugs)))
        ox = cx + math.cos(ang) * 132.0
        oy = cy + math.sin(ang) * 132.0
        raw_hex = icons.get(slug, {}).get("hex", "FF8A3D")
        col = "#" + raw_hex
        if rel_luminance(col) < 0.12:
            col = TEXT_PRIMARY
        counter_anim = ""
        if not STATIC_MODE:
            counter_anim = (
                f'<animateTransform attributeName="transform" type="rotate" '
                f'from="0 {ox:.2f} {oy:.2f}" to="-360 {ox:.2f} {oy:.2f}" '
                f'dur="32s" repeatCount="indefinite"/>'
            )
        orbit_items.append(
            f'<g>'
            f'{counter_anim}'
            f'<circle cx="{ox:.2f}" cy="{oy:.2f}" r="14" fill="{BG_ELEV}" stroke="{BORDER}" stroke-width="1.2"/>'
            f'{icon_svg(icons, slug, ox - 8, oy - 8, 16, col)}'
            f'</g>'
        )

    orbit_anim = ""
    if not STATIC_MODE:
        orbit_anim = (
            f'<animateTransform attributeName="transform" type="rotate" '
            f'from="0 {cx} {cy}" to="360 {cx} {cy}" dur="32s" repeatCount="indefinite"/>'
        )

    # Avatar 450 colour tiles + real photo cross-fade + scan sweep (14s loop)
    tile_els = []
    for idx, t in enumerate(data["avatar_tiles"]):
        tx = cx + t["x"]
        ty = cy + t["y"]
        delay = t["delay"]
        if STATIC_MODE:
            continue
        tile_els.append(
            f'<rect class="tile anim-only" x="{tx:.2f}" y="{ty:.2f}" width="{t["w"]:.2f}" height="{t["w"]:.2f}" '
            f'rx="1.2" fill="{t["color"]}" '
            f'style="--dx:{t["dx"]:.1f}px;--dy:{t["dy"]:.1f}px;--r:{t["rot"]:.1f}deg;animation-delay:{delay:.2f}s"/>'
        )

    # Spinning gradient ring
    ring_anim = ""
    if not STATIC_MODE:
        ring_anim = (
            f'<animateTransform attributeName="transform" type="rotate" '
            f'from="0 {cx} {cy}" to="360 {cx} {cy}" dur="9s" repeatCount="indefinite"/>'
        )

    # Status bubble
    status_txt = fc.track(PROFILE_CONFIG["status"], "Fragment Mono", 400)
    status_w = fc.width(status_txt, "Fragment Mono", 400, 12.0) + 34.0
    sb_x = cx - status_w / 2.0
    sb_y = cy + 94.0

    # Right side text & typewriter
    rx = 432.0
    prompt_a = fc.track("~/github $ ", "Fragment Mono", 400)
    prompt_b = fc.track("whoami", "Fragment Mono", 400)
    prompt_a_w = fc.width(prompt_a, "Fragment Mono", 400, 15.0)

    name_txt = fc.track(PROFILE_CONFIG["name"], "Bricolage Grotesque", 800)

    roles = PROFILE_CONFIG["roles"]
    for r in roles:
        fc.track(r, "Fragment Mono", 400)
    mono_char_w = fc.width("M", "Fragment Mono", 400, 22.0)
    n_roles = max(1, len(roles))
    slot_pct = 100.0 / n_roles
    cycle_s = 4.0 * n_roles
    role_svg_items = []
    for idx, role in enumerate(roles):
        rw = len(role) * mono_char_w
        if STATIC_MODE:
            if idx == 0:
                role_svg_items.append(
                    f'<text x="0" y="24" font-family="\'Fragment Mono\', monospace" font-size="22" '
                    f'fill="{BUTTER}">{esc(role)}</text>'
                    f'<rect x="{rw + 4:.2f}" y="4" width="12" height="24" rx="2" fill="{TANGERINE}"/>'
                )
            continue
        role_svg_items.append(
            f'<g class="role-slot role-{idx}">'
            f'<g clip-path="url(#roleClip{idx})">'
            f'<text x="0" y="24" font-family="\'Fragment Mono\', monospace" font-size="22" '
            f'fill="{BUTTER}">{esc(role)}</text>'
            f'</g>'
            f'<rect class="cursor-{idx}" x="2" y="4" width="12" height="24" rx="2" fill="{TANGERINE}"/>'
            f'</g>'
        )

    # Clip paths + keyframes dynamically scaled to len(roles)
    role_clips = []
    role_css = []
    if not STATIC_MODE:
        for idx, role in enumerate(roles):
            rw = len(role) * mono_char_w
            n_ch = max(1, len(role))
            p0 = idx * slot_pct
            p_type = p0 + slot_pct * 0.28
            p_hold = p0 + slot_pct * 0.76
            p_erase = p0 + slot_pct * 0.96
            p_end = p0 + slot_pct * 0.992
            role_clips.append(
                f'<clipPath id="roleClip{idx}"><rect class="clip-rect-{idx}" x="0" y="0" width="0" height="32"/></clipPath>'
            )
            role_css.append(
                f".role-{idx}{{opacity:0;animation:roleVis{idx} {cycle_s:.1f}s linear infinite;}}\n"
                f"@keyframes roleVis{idx}{{"
                f"0%,{max(0.0, p0 - 0.1):.2f}%{{opacity:0;}}"
                f"{p0:.2f}%,{p_end:.2f}%{{opacity:1;}}"
                f"{min(100.0, p_end + 0.1):.2f}%,100%{{opacity:0;}}"
                f"}}\n"
                f".clip-rect-{idx}{{animation:typeW{idx} {cycle_s:.1f}s steps({n_ch}, end) infinite;}}\n"
                f"@keyframes typeW{idx}{{"
                f"0%,{p0:.2f}%{{width:0px;}}"
                f"{p_type:.2f}%,{p_hold:.2f}%{{width:{rw:.2f}px;}}"
                f"{p_erase:.2f}%,100%{{width:0px;}}"
                f"}}\n"
                f".cursor-{idx}{{animation:curX{idx} {cycle_s:.1f}s steps({n_ch}, end) infinite, curBlink 0.7s steps(2, start) infinite;}}\n"
                f"@keyframes curX{idx}{{"
                f"0%,{p0:.2f}%{{transform:translateX(0px);}}"
                f"{p_type:.2f}%,{p_hold:.2f}%{{transform:translateX({rw:.2f}px);}}"
                f"{p_erase:.2f}%,100%{{transform:translateX(0px);}}"
                f"}}"
            )

    # Info lines (location, education, learning)
    loc_txt = fc.track(PROFILE_CONFIG["location"], "Bricolage Grotesque", 500)
    edu_txt = fc.track(PROFILE_CONFIG["education"], "Bricolage Grotesque", 500)
    lrn_txt = fc.track(PROFILE_CONFIG["learning"], "Bricolage Grotesque", 500)

    # Stat pills
    stats = [
        ("FOLLOWERS", fmt_compact(data["followers"]), TANGERINE),
        ("STARS", fmt_compact(data["stars"]), BUTTER),
        ("REPOS", fmt_compact(data["repos"]), SAGE),
        ("YEARLY CONTRIBS", fmt_compact(data["yearly_contributions"]), BLUSH),
    ]
    pill_w = 186.0
    pill_gap = 16.0
    stat_els = []
    for i, (lbl, val, acc) in enumerate(stats):
        px = rx + i * (pill_w + pill_gap)
        py = 334.0
        fc.track(val, "Bricolage Grotesque", 800)
        fc.track(lbl, "Fragment Mono", 400)
        stat_els.append(
            f'<g transform="translate({px:.1f},{py:.1f})">'
            f'<rect width="{pill_w:.1f}" height="68" rx="12" fill="{BG_ELEV}" stroke="{BORDER}" stroke-width="1.2"/>'
            f'<rect x="14" y="14" width="4" height="40" rx="2" fill="{acc}"/>'
            f'<text x="28" y="38" font-family="\'Bricolage Grotesque\', sans-serif" font-weight="800" font-size="25" fill="{TEXT_PRIMARY}">{esc(val)}</text>'
            f'<text x="28" y="56" font-family="\'Fragment Mono\', monospace" font-size="10.5" letter-spacing="0.8" fill="{TEXT_MUTED}">{esc(lbl)}</text>'
            f'</g>'
        )

    sample_badge = ""
    if data["is_sample"]:
        st = fc.track("SAMPLE MODE", "Fragment Mono", 400)
        sw = fc.width(st, "Fragment Mono", 400, 10.5) + 18
        sample_badge = (
            f'<g transform="translate({W - sw - 28:.1f},24)">'
            f'<rect width="{sw:.1f}" height="22" rx="6" fill="#2A1E15" stroke="{TANGERINE}" stroke-width="1"/>'
            f'<text x="{sw / 2:.1f}" y="14.5" text-anchor="middle" font-family="\'Fragment Mono\', monospace" font-size="10.5" fill="{TANGERINE}">{esc(st)}</text>'
            f'</g>'
        )

    defs = f"""
    <linearGradient id="spinRing" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="{TANGERINE}"/>
      <stop offset="50%" stop-color="{BUTTER}"/>
      <stop offset="100%" stop-color="{SAGE}"/>
    </linearGradient>
    <linearGradient id="scanSweep" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#FFFFFF" stop-opacity="0"/>
      <stop offset="45%" stop-color="{BUTTER}" stop-opacity="0.38"/>
      <stop offset="50%" stop-color="#FFFFFF" stop-opacity="0.62"/>
      <stop offset="55%" stop-color="{TANGERINE}" stop-opacity="0.32"/>
      <stop offset="100%" stop-color="#FFFFFF" stop-opacity="0"/>
    </linearGradient>
    <clipPath id="avatarClip">
      <circle cx="{cx}" cy="{cy}" r="96"/>
    </clipPath>
    {''.join(role_clips)}
    """

    css = f"""
    .tile {{
      transform-box: fill-box;
      transform-origin: center;
      animation: tileAssemble 14s cubic-bezier(0.22, 1, 0.36, 1) infinite;
    }}
    @keyframes tileAssemble {{
      0%, 4% {{
        transform: translate(var(--dx), var(--dy)) rotate(var(--r)) scale(0.35);
        opacity: 0;
      }}
      20%, 34% {{
        transform: translate(0px, 0px) rotate(0deg) scale(1);
        opacity: 1;
      }}
      44%, 74% {{
        transform: translate(0px, 0px) rotate(0deg) scale(1);
        opacity: 0;
      }}
      80% {{
        transform: translate(0px, 0px) rotate(0deg) scale(1);
        opacity: 1;
      }}
      94%, 100% {{
        transform: translate(var(--dx), var(--dy)) rotate(var(--r)) scale(0.35);
        opacity: 0;
      }}
    }}
    .avatar-photo {{
      animation: photoCrossfade 14s ease-in-out infinite;
    }}
    @keyframes photoCrossfade {{
      0%, 24% {{ opacity: 0; }}
      36%, 76% {{ opacity: 1; }}
      86%, 100% {{ opacity: 0; }}
    }}
    .avatar-scan {{
      animation: scanMove 14s ease-in-out infinite;
    }}
    @keyframes scanMove {{
      0%, 40% {{ transform: translate(-220px, -220px); opacity: 0; }}
      43% {{ opacity: 1; }}
      58% {{ transform: translate(220px, 220px); opacity: 1; }}
      62%, 100% {{ transform: translate(220px, 220px); opacity: 0; }}
    }}
    .pulse-dot {{
      animation: pulseGlow 2.2s ease-in-out infinite;
    }}
    @keyframes pulseGlow {{
      0%, 100% {{ opacity: 1; }}
      50% {{ opacity: 0.45; }}
    }}
    @keyframes curBlink {{
      0%, 49% {{ opacity: 1; }}
      50%, 100% {{ opacity: 0; }}
    }}
    {chr(10).join(role_css)}
    """

    body = f"""
    {card_frame(W, H)}
    <circle cx="{cx}" cy="{cy}" r="184" fill="{TANGERINE}" opacity="0.035"/>
    {''.join(radial_bars)}
    <circle cx="{cx}" cy="{cy}" r="132" fill="none" stroke="{BORDER}" stroke-width="1.2" stroke-dasharray="5 5"/>
    <g>
      {orbit_anim}
      {''.join(orbit_items)}
    </g>
    <g>
      {ring_anim}
      <circle cx="{cx}" cy="{cy}" r="103" fill="none" stroke="url(#spinRing)" stroke-width="4.5" stroke-dasharray="190 38 90 38"/>
    </g>
    <circle cx="{cx}" cy="{cy}" r="96" fill="{BG_ELEV}"/>
    <g clip-path="url(#avatarClip)">
      {''.join(tile_els)}
      <image class="avatar-photo static-show" href="{data['avatar_b64']}" x="{cx - 96}" y="{cy - 96}" width="192" height="192" preserveAspectRatio="xMidYMid slice"/>
      <rect class="avatar-scan anim-only" x="{cx - 120}" y="{cy - 120}" width="240" height="240" fill="url(#scanSweep)"/>
    </g>
    <circle cx="{cx}" cy="{cy}" r="96" fill="none" stroke="{BORDER}" stroke-width="1.5"/>

    <g transform="translate({sb_x:.2f},{sb_y:.2f})">
      <rect x="-3" y="-3" width="{status_w + 6:.1f}" height="32" rx="16" fill="{BG_CARD}"/>
      <rect width="{status_w:.1f}" height="26" rx="13" fill="{BG_ELEV2}" stroke="{BORDER}" stroke-width="1.2"/>
      <circle class="pulse-dot" cx="14" cy="13" r="4.5" fill="{SAGE}"/>
      <text x="25" y="17" font-family="'Fragment Mono', monospace" font-size="12" fill="{TEXT_PRIMARY}">{esc(status_txt)}</text>
    </g>

    {sample_badge}

    <text x="{rx}" y="72" font-family="'Fragment Mono', monospace" font-size="15" fill="{TANGERINE}">{esc(prompt_a)}<tspan fill="{TEXT_MUTED}">{esc(prompt_b)}</tspan></text>
    <text x="{rx}" y="140" font-family="'Bricolage Grotesque', sans-serif" font-weight="800" font-size="70" fill="{TEXT_PRIMARY}" letter-spacing="-1.2">{esc(name_txt)}</text>

    <g transform="translate({rx}, 162)">
      {''.join(role_svg_items)}
    </g>

    <g transform="translate({rx}, 224)">
      <!-- Location pin icon -->
      <path d="M8 1.5a5 5 0 0 0-5 5c0 3.7 5 8.5 5 8.5s5-4.8 5-8.5a5 5 0 0 0-5-5zm0 6.8a1.8 1.8 0 1 1 0-3.6 1.8 1.8 0 0 1 0 3.6z" fill="{TANGERINE}"/>
      <text x="24" y="13" font-family="'Bricolage Grotesque', sans-serif" font-weight="500" font-size="16" fill="{TEXT_PRIMARY}">{esc(loc_txt)}</text>
    </g>

    <g transform="translate({rx}, 256)">
      <!-- Graduation cap icon -->
      <path d="M8 2L1 5.5 8 9l7-3.5L8 2zm-4.5 5.2v3.6c0 1.4 2 2.7 4.5 2.7s4.5-1.3 4.5-2.7V7.2L8 9.5 3.5 7.2z" fill="{SAGE}"/>
      <text x="24" y="13" font-family="'Bricolage Grotesque', sans-serif" font-weight="500" font-size="16" fill="{TEXT_MUTED}">{esc(edu_txt)}</text>
    </g>

    <g transform="translate({rx}, 288)">
      <!-- Spark icon -->
      <path d="M8 1l1.9 4.7L15 7.5l-5.1 1.8L8 14l-1.9-4.7L1 7.5l5.1-1.8L8 1z" fill="{BUTTER}"/>
      <text x="24" y="13" font-family="'Bricolage Grotesque', sans-serif" font-weight="500" font-size="16" fill="{TEXT_MUTED}">{esc(lrn_txt)}</text>
    </g>

    {''.join(stat_els)}
    """
    return wrap_svg(W, H, fc, css, defs, body, title=f"{PROFILE_CONFIG['name']} GitHub Header")


# ---------------------------------------------------------------------------
# Card 2: About Chat App (1280 x 580)
# ---------------------------------------------------------------------------
def build_about_chat(fm: FontManager, data: dict[str, Any]) -> str:
    W, H = 1280, 580
    fc = FontCollector(fm)

    header_name = fc.track(PROFILE_CONFIG["name"], "Bricolage Grotesque", 700)
    header_sub = fc.track("online · usually replies in a commit", "Fragment Mono", 400)
    room_tag = fc.track("~/about.chat", "Fragment Mono", 400)
    room_w = fc.width(room_tag, "Fragment Mono", 400, 12.0) + 22.0

    messages = [
        ("L", "Hey Shaijo! What do you focus on as an engineer?"),
        ("R", "Multi-tenant B2B ERPs in PHP/Symfony & cross-platform apps in Flutter."),
        ("L", "What architecture challenges do you enjoy most?"),
        ("R", "Row-level tenant isolation, RBAC engines, and offline-first SQLite sync."),
        ("L", "What's your favourite part of shipping software?"),
        ("R", "Turning messy workflows into fast, reliable tools people actually use."),
        ("L", "What are you exploring right now?"),
        ("R", "Learning new technologies and building things that help people."),
    ]

    msg_els = []
    css_rules = []
    y_cursor = 88.0
    row_h = 59.0
    total_dur = 22.0

    for idx, (side, text) in enumerate(messages):
        fc.track(text, "Bricolage Grotesque", 500)
        tw = fc.width(text, "Bricolage Grotesque", 500, 15.0)
        bw = tw + 36.0
        bh = 42.0
        is_right = side == "R"
        bx = (W - 44.0 - bw) if is_right else 44.0
        by = y_cursor + idx * row_h

        fill = TANGERINE if is_right else BG_ELEV2
        txt_col = BG_CARD if is_right else TEXT_PRIMARY
        stroke_attr = "" if is_right else f' stroke="{BORDER}" stroke-width="1.2"'
        tail_x = (bx + bw - 8) if is_right else (bx + 8)
        typing_x = (W - 44.0 - 66.0) if is_right else 44.0
        dot_col = BG_CARD if is_right else TEXT_MUTED

        if STATIC_MODE:
            msg_els.append(
                f'<g transform="translate({bx:.1f},{by:.1f})">'
                f'<rect width="{bw:.1f}" height="{bh:.1f}" rx="16" fill="{fill}"{stroke_attr}/>'
                f'<text x="18" y="26" font-family="\'Bricolage Grotesque\', sans-serif" font-weight="500" font-size="15" fill="{txt_col}">{esc(text)}</text>'
                f'</g>'
            )
            continue

        # 22s timeline: each message takes 2.2s slot (0..17.6s), holds to 20.5s, resets
        t_start = 0.4 + idx * 2.15
        t_pop = t_start + 1.05
        p_s = (t_start / total_dur) * 100.0
        p_p = (t_pop / total_dur) * 100.0
        p_end = 93.0
        p_rst = 98.0

        css_rules.append(
            f".typ-{idx}{{opacity:0;animation:typAnim{idx} {total_dur}s ease-in-out infinite;}}\n"
            f"@keyframes typAnim{idx}{{"
            f"0%,{max(0.0, p_s - 0.5):.2f}%{{opacity:0;transform:translateY(4px);}}"
            f"{p_s:.2f}%,{max(p_s + 0.5, p_p - 0.8):.2f}%{{opacity:1;transform:translateY(0px);}}"
            f"{p_p:.2f}%,100%{{opacity:0;transform:translateY(-2px);}}"
            f"}}\n"
            f".msg-{idx}{{opacity:0;transform-box:fill-box;transform-origin:{'right' if is_right else 'left'} center;"
            f"animation:msgAnim{idx} {total_dur}s cubic-bezier(0.22,1,0.36,1) infinite;}}\n"
            f"@keyframes msgAnim{idx}{{"
            f"0%,{max(0.0, p_p - 0.5):.2f}%{{opacity:0;transform:translateY(8px) scale(0.95);}}"
            f"{min(92.0, p_p + 1.2):.2f}%,{p_end:.2f}%{{opacity:1;transform:translateY(0px) scale(1);}}"
            f"{p_rst:.2f}%,100%{{opacity:0;transform:translateY(-4px) scale(0.98);}}"
            f"}}"
        )

        # Typing indicator pill + 3 bouncing dots
        dots = []
        for d_i in range(3):
            dx_dot = 19 + d_i * 14
            dots.append(
                f'<circle class="tdot tdot-{d_i}" cx="{dx_dot}" cy="21" r="4" fill="{dot_col}"/>'
            )
        msg_els.append(
            f'<g class="typ-{idx} anim-only" transform="translate({typing_x:.1f},{by:.1f})">'
            f'<rect width="66" height="42" rx="16" fill="{fill}" opacity="0.88"{stroke_attr}/>'
            f'{"".join(dots)}'
            f'</g>'
            f'<g class="msg-{idx} static-show">'
            f'<g transform="translate({bx:.1f},{by:.1f})">'
            f'<rect width="{bw:.1f}" height="{bh:.1f}" rx="16" fill="{fill}"{stroke_attr}/>'
            f'<text x="18" y="26" font-family="\'Bricolage Grotesque\', sans-serif" font-weight="500" font-size="15" fill="{txt_col}">{esc(text)}</text>'
            f'</g>'
            f'</g>'
        )

    defs = f"""
    <clipPath id="miniAvClip"><circle cx="46" cy="36" r="19"/></clipPath>
    """
    css = f"""
    .tdot {{ animation: dotBounce 0.9s ease-in-out infinite; }}
    .tdot-1 {{ animation-delay: 0.15s; }}
    .tdot-2 {{ animation-delay: 0.30s; }}
    @keyframes dotBounce {{
      0%, 60%, 100% {{ transform: translateY(0px); opacity: 0.5; }}
      30% {{ transform: translateY(-5px); opacity: 1; }}
    }}
    .online-ping {{ animation: onlinePulse 2s ease-in-out infinite; }}
    @keyframes onlinePulse {{
      0%, 100% {{ opacity: 1; }}
      50% {{ opacity: 0.45; }}
    }}
    {chr(10).join(css_rules)}
    """

    body = f"""
    {card_frame(W, H)}
    <rect x="1" y="1" width="{W - 2}" height="70" rx="17" fill="{BG_ELEV}"/>
    <rect x="1" y="54" width="{W - 2}" height="18" fill="{BG_ELEV}"/>
    <line x1="1" y1="72" x2="{W - 1}" y2="72" stroke="{BORDER}" stroke-width="1.2"/>

    <image href="{data['avatar_b64']}" x="27" y="17" width="38" height="38" clip-path="url(#miniAvClip)" preserveAspectRatio="xMidYMid slice"/>
    <circle cx="46" cy="36" r="19" fill="none" stroke="{BORDER}" stroke-width="1.2"/>
    <circle class="online-ping" cx="60" cy="49" r="5.5" fill="{SAGE}" stroke="{BG_ELEV}" stroke-width="2"/>

    <text x="78" y="34" font-family="'Bricolage Grotesque', sans-serif" font-weight="700" font-size="18" fill="{TEXT_PRIMARY}">{esc(header_name)}</text>
    <text x="78" y="53" font-family="'Fragment Mono', monospace" font-size="12" fill="{SAGE}">{esc(header_sub)}</text>

    <g transform="translate({W - room_w - 26:.1f}, 23)">
      <rect width="{room_w:.1f}" height="26" rx="8" fill="{BG_CARD}" stroke="{BORDER}" stroke-width="1"/>
      <text x="{room_w / 2:.1f}" y="17" text-anchor="middle" font-family="'Fragment Mono', monospace" font-size="12" fill="{TEXT_MUTED}">{esc(room_tag)}</text>
    </g>

    {''.join(msg_els)}
    """
    return wrap_svg(W, H, fc, css, defs, body, title="About Shaijo George")


# ---------------------------------------------------------------------------
# Card 3: Tech Stack 3D Orbiting Spheres (1280 x 510)
# ---------------------------------------------------------------------------
def build_tech_stack(fm: FontManager, icons: dict[str, Any]) -> str:
    W, H = 1280, 510
    fc = FontCollector(fm)

    eyebrow = fc.track("TECH STACK · 36 TOOLS IN 3D ORBIT", "Fragment Mono", 400)
    heading = fc.track("Core Engineering Arsenal", "Bricolage Grotesque", 800)

    ring_centers = [225.0, 640.0, 1055.0]
    ring_cy = 304.0
    rx, ry = 166.0, 82.0
    dur_s = 18.0
    samples = 36

    defs_parts = [
        f"""
        <radialGradient id="creamBall" cx="34%" cy="28%" r="70%">
          <stop offset="0%" stop-color="#FFFFFF"/>
          <stop offset="38%" stop-color="#F6F1E9"/>
          <stop offset="76%" stop-color="#DDD4C6"/>
          <stop offset="100%" stop-color="#B7AD9E"/>
        </radialGradient>
        <radialGradient id="ballRim" cx="50%" cy="50%" r="50%">
          <stop offset="74%" stop-color="#000000" stop-opacity="0"/>
          <stop offset="100%" stop-color="#4A443B" stop-opacity="0.34"/>
        </radialGradient>
        <filter id="ballShadow" x="-30%" y="-30%" width="160%" height="180%">
          <feDropShadow dx="0" dy="4" stdDeviation="3.5" flood-color="#000000" flood-opacity="0.55"/>
        </filter>
        """
    ]

    ring_layers = []
    for r_idx, ring in enumerate(TECH_RINGS):
        cx = ring_centers[r_idx]
        tilt_rad = math.radians(ring["tilt_deg"])
        cos_t = math.cos(tilt_rad)
        sin_t = math.sin(tilt_rad)
        direction = ring["direction"]
        r_col = ring["color"]
        r_title = fc.track(ring["title"], "Fragment Mono", 400)

        # Compute tilted ellipse path in back (pi..2pi) and front (0..pi)
        def ellipse_pt(theta: float) -> tuple[float, float, float]:
            ex = rx * math.cos(theta)
            ey = ry * math.sin(theta)
            px = cx + ex * cos_t - ey * sin_t
            py = ring_cy + ex * sin_t + ey * cos_t
            z = math.sin(theta)  # >0 is front (bottom half), <=0 is back (top half)
            return px, py, z

        back_pts = [ellipse_pt(math.pi + (i / 36.0) * math.pi) for i in range(37)]
        front_pts = [ellipse_pt((i / 36.0) * math.pi) for i in range(37)]
        back_d = "M " + " L ".join(f"{p[0]:.1f},{p[1]:.1f}" for p in back_pts)
        front_d = "M " + " L ".join(f"{p[0]:.1f},{p[1]:.1f}" for p in front_pts)

        back_items = []
        front_items = []
        tools = ring["tools"]
        for t_idx, (slug, label) in enumerate(tools):
            fc.track(label, "Fragment Mono", 400)
            icon_hex = "#" + icons.get(slug, {}).get("hex", "1A1C20")
            logo_col = darken_for_cream(icon_hex)

            if STATIC_MODE:
                theta0 = (t_idx / len(tools)) * math.tau
                px, py, z = ellipse_pt(theta0)
                sc = 0.72 + 0.34 * ((z + 1.0) / 2.0)
                op = 0.55 + 0.45 * ((z + 1.0) / 2.0)
                item_g = (
                    f'<g transform="translate({px:.2f},{py:.2f}) scale({sc:.3f})" opacity="{op:.2f}">'
                    f'<g filter="url(#ballShadow)">'
                    f'<circle cx="0" cy="0" r="17" fill="url(#creamBall)"/>'
                    f'<circle cx="0" cy="0" r="17" fill="url(#ballRim)"/>'
                    f'<ellipse cx="-5.5" cy="-6.5" rx="5.5" ry="3" transform="rotate(-24 -5.5 -6.5)" fill="#FFFFFF" opacity="0.72"/>'
                    f'</g>'
                    f'{icon_svg(icons, slug, -9, -9, 18, logo_col)}'
                    f'<text x="0" y="26.5" text-anchor="middle" font-family="\'Fragment Mono\', monospace" font-size="8.5" fill="{TEXT_MUTED}">{esc(label)}</text>'
                    f'</g>'
                )
                if z > 0:
                    front_items.append(item_g)
                else:
                    back_items.append(item_g)
                continue

            # Build synchronized SMIL translate, scale, opacity, and front/back visibility
            trans_vals = []
            scale_vals = []
            op_vals = []
            vis_back = []
            vis_front = []
            key_times = []
            for s_i in range(samples + 1):
                frac = s_i / samples
                key_times.append(f"{frac:.4f}")
                theta = (t_idx / len(tools)) * math.tau + direction * frac * math.tau
                px, py, z = ellipse_pt(theta)
                sc = 0.70 + 0.36 * ((z + 1.0) / 2.0)
                op = 0.48 + 0.52 * ((z + 1.0) / 2.0)
                trans_vals.append(f"{px:.1f} {py:.1f}")
                scale_vals.append(f"{sc:.3f}")
                op_vals.append(f"{op:.2f}")
                vis_front.append("visible" if z > 0 else "hidden")
                vis_back.append("visible" if z <= 0 else "hidden")

            kt_str = ";".join(key_times)
            tr_str = ";".join(trans_vals)
            sc_str = ";".join(scale_vals)
            op_str = ";".join(op_vals)

            def make_ball(vis_list: list[str]) -> str:
                vis_str = ";".join(vis_list)
                return (
                    f'<g>'
                    f'<animate attributeName="visibility" values="{vis_str}" keyTimes="{kt_str}" calcMode="discrete" dur="{dur_s}s" repeatCount="indefinite"/>'
                    f'<animateTransform attributeName="transform" type="translate" values="{tr_str}" keyTimes="{kt_str}" dur="{dur_s}s" repeatCount="indefinite"/>'
                    f'<g>'
                    f'<animateTransform attributeName="transform" type="scale" values="{sc_str}" keyTimes="{kt_str}" dur="{dur_s}s" repeatCount="indefinite"/>'
                    f'<animate attributeName="opacity" values="{op_str}" keyTimes="{kt_str}" dur="{dur_s}s" repeatCount="indefinite"/>'
                    f'<g filter="url(#ballShadow)">'
                    f'<circle cx="0" cy="0" r="17" fill="url(#creamBall)"/>'
                    f'<circle cx="0" cy="0" r="17" fill="url(#ballRim)"/>'
                    f'<ellipse cx="-5.5" cy="-6.5" rx="5.5" ry="3" transform="rotate(-24 -5.5 -6.5)" fill="#FFFFFF" opacity="0.72"/>'
                    f'</g>'
                    f'{icon_svg(icons, slug, -9, -9, 18, logo_col)}'
                    f'<text x="0" y="26.5" text-anchor="middle" font-family="\'Fragment Mono\', monospace" font-size="8.5" fill="{TEXT_MUTED}">{esc(label)}</text>'
                    f'</g>'
                    f'</g>'
                )

            back_items.append(make_ball(vis_back))
            front_items.append(make_ball(vis_front))

        center_lbl = fc.track(f"0{r_idx + 1}", "Bricolage Grotesque", 800)
        ring_layers.append(
            f'<g>'
            f'<text x="{cx}" y="114" text-anchor="middle" font-family="\'Fragment Mono\', monospace" font-size="12.5" letter-spacing="1.4" fill="{r_col}">{esc(r_title)}</text>'
            f'<g class="ring-back">'
            f'<path d="{back_d}" fill="none" stroke="{r_col}" stroke-width="1.5" stroke-dasharray="4 5" opacity="0.35"/>'
            f'{"".join(back_items)}'
            f'</g>'
            f'<g class="ring-core">'
            f'<circle cx="{cx}" cy="{ring_cy}" r="28" fill="{BG_ELEV}" stroke="{r_col}" stroke-width="1.5" opacity="0.95"/>'
            f'<circle cx="{cx}" cy="{ring_cy}" r="36" fill="none" stroke="{r_col}" stroke-width="0.8" opacity="0.28"/>'
            f'<text x="{cx}" y="{ring_cy + 7}" text-anchor="middle" font-family="\'Bricolage Grotesque\', sans-serif" font-weight="800" font-size="19" fill="{r_col}">{esc(center_lbl)}</text>'
            f'</g>'
            f'<g class="ring-front">'
            f'<path d="{front_d}" fill="none" stroke="{r_col}" stroke-width="1.8" opacity="0.55"/>'
            f'{"".join(front_items)}'
            f'</g>'
            f'</g>'
        )

    body = f"""
    {card_frame(W, H)}
    <text x="36" y="42" font-family="'Fragment Mono', monospace" font-size="12" letter-spacing="1.5" fill="{TANGERINE}">{esc(eyebrow)}</text>
    <text x="36" y="76" font-family="'Bricolage Grotesque', sans-serif" font-weight="800" font-size="28" fill="{TEXT_PRIMARY}">{esc(heading)}</text>
    {''.join(ring_layers)}
    """
    return wrap_svg(W, H, fc, "", "\n".join(defs_parts), body, title="Tech Stack 3D Orbit")


# ---------------------------------------------------------------------------
# Card 4a: GitHub Stats Isometric 3D Bars + Gold Rank Coin (630 x 340)
# ---------------------------------------------------------------------------
def compute_rank(data: dict[str, Any]) -> tuple[str, float]:
    score = (
        min(data["commits"] / 1500.0, 1.0) * 35.0
        + min(data["prs"] / 150.0, 1.0) * 25.0
        + min(data["stars"] / 50.0, 1.0) * 15.0
        + min(data["followers"] / 50.0, 1.0) * 10.0
        + min(data["repos"] / 40.0, 1.0) * 15.0
    )
    if score >= 88:
        return "S", score
    if score >= 75:
        return "A+", score
    if score >= 60:
        return "A", score
    if score >= 45:
        return "A-", score
    if score >= 30:
        return "B+", score
    return "B", score


def build_stats_card(fm: FontManager, data: dict[str, Any]) -> str:
    W, H = 630, 340
    fc = FontCollector(fm)

    eyebrow = fc.track("GITHUB STATS", "Fragment Mono", 400)
    subtitle = fc.track(
        "Sample metrics · set GITHUB_TOKEN" if data["is_sample"] else f"@{USERNAME} · all-time & yearly",
        "Fragment Mono",
        400,
    )

    metrics = [
        ("Commits", data["commits"], TANGERINE),
        ("PRs", data["prs"], BUTTER),
        ("Issues", data["issues"], SAGE),
        ("Stars", data["stars"], BLUSH),
        ("Contrib", data["contributed_to"], "#E59866"),
    ]
    max_log = max(math.log10(max(1, v) + 1) for _, v, _ in metrics)
    max_log = max(max_log, 1.0)

    bars_svg = []
    bar_w = 22.0
    iso_dx = 12.0
    iso_dy = -8.0
    base_y = 266.0

    for idx, (label, val, col) in enumerate(metrics):
        fc.track(label, "Fragment Mono", 400)
        val_txt = fc.track(fmt_compact(val), "Bricolage Grotesque", 700)
        bx = 58.0 + idx * 68.0
        ratio = math.log10(max(0, val) + 1) / max_log
        bh = 24.0 + ratio * 136.0
        top_y = base_y - bh
        col_top = blend_hex(col, "#FFFFFF", 0.28)
        col_side = blend_hex(col, "#000000", 0.34)

        # Front face, right iso face, top iso face (local coordinates with y=0 at floor)
        front = f"M {bx},{-bh:.1f} L {bx + bar_w},{-bh:.1f} L {bx + bar_w},0 L {bx},0 Z"
        right = (
            f"M {bx + bar_w},{-bh:.1f} L {bx + bar_w + iso_dx},{-bh + iso_dy:.1f} "
            f"L {bx + bar_w + iso_dx},{iso_dy:.1f} L {bx + bar_w},0 Z"
        )
        top = (
            f"M {bx},{-bh:.1f} L {bx + iso_dx},{-bh + iso_dy:.1f} "
            f"L {bx + bar_w + iso_dx},{-bh + iso_dy:.1f} L {bx + bar_w},{-bh:.1f} Z"
        )

        delay = idx * 0.14
        bar_cls = "" if STATIC_MODE else "iso-bar"
        val_cls = "" if STATIC_MODE else "bar-val"
        bars_svg.append(
            f'<g>'
            f'<ellipse cx="{bx + bar_w * 0.68:.1f}" cy="{base_y + 2}" rx="20" ry="5" fill="#000000" opacity="0.45"/>'
            f'<g transform="translate(0,{base_y})">'
            f'<g class="{bar_cls}" style="transform-origin:0px 0px;animation-delay:{delay:.2f}s">'
            f'<path d="{front}" fill="{col}"/>'
            f'<path d="{right}" fill="{col_side}"/>'
            f'<path d="{top}" fill="{col_top}"/>'
            f'</g>'
            f'</g>'
            f'<text class="{val_cls}" x="{bx + bar_w / 2 + 4:.1f}" y="{top_y + iso_dy - 10:.1f}" text-anchor="middle" '
            f'font-family="\'Bricolage Grotesque\', sans-serif" font-weight="700" font-size="14" fill="{TEXT_PRIMARY}" '
            f'style="animation-delay:{delay + 0.15:.2f}s">{esc(val_txt)}</text>'
            f'<text x="{bx + bar_w / 2 + 4:.1f}" y="{base_y + 24}" text-anchor="middle" '
            f'font-family="\'Fragment Mono\', monospace" font-size="11" fill="{TEXT_MUTED}">{esc(label)}</text>'
            f'</g>'
        )

    # Gold 3D Rank Coin on right
    rank_grade, score = compute_rank(data)
    fc.track(rank_grade, "Bricolage Grotesque", 800)
    rank_lbl = fc.track("RANK", "Fragment Mono", 400)
    score_lbl = fc.track(f"score {int(round(score))}/100", "Fragment Mono", 400)

    coin_cx, coin_cy = 508.0, 174.0

    defs = f"""
    <linearGradient id="goldFace" x1="15%" y1="10%" x2="85%" y2="90%">
      <stop offset="0%" stop-color="#FFF3B8"/>
      <stop offset="35%" stop-color="#FFD45C"/>
      <stop offset="75%" stop-color="#D99B26"/>
      <stop offset="100%" stop-color="#9A6812"/>
    </linearGradient>
    <linearGradient id="goldRim" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#FFE694"/>
      <stop offset="50%" stop-color="#B87E14"/>
      <stop offset="100%" stop-color="#6B4608"/>
    </linearGradient>
    <linearGradient id="coinSheen" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="#FFFFFF" stop-opacity="0"/>
      <stop offset="50%" stop-color="#FFFFFF" stop-opacity="0.45"/>
      <stop offset="100%" stop-color="#FFFFFF" stop-opacity="0"/>
    </linearGradient>
    """
    css = """
    .iso-bar {
      animation: barRise 0.9s cubic-bezier(0.22, 1, 0.36, 1) both;
    }
    @keyframes barRise {
      0% { transform: scaleY(0.35); opacity: 0.9; }
      100% { transform: scaleY(1); opacity: 1; }
    }
    .bar-val {
      animation: valPop 0.6s ease-out both;
    }
    @keyframes valPop {
      0% { opacity: 0.75; transform: translateY(6px); }
      100% { opacity: 1; transform: translateY(0px); }
    }
    .gold-coin {
      transform-origin: 508px 174px;
      animation: coinFlip 6s ease-in-out infinite;
    }
    @keyframes coinFlip {
      0%, 74% { transform: scaleX(1) translateY(0px); }
      84% { transform: scaleX(0.08) translateY(-4px); }
      94%, 100% { transform: scaleX(1) translateY(0px); }
    }
    """

    body = f"""
    {card_frame(W, H)}
    <text x="32" y="38" font-family="'Fragment Mono', monospace" font-size="12" letter-spacing="1.4" fill="{TANGERINE}">{esc(eyebrow)}</text>
    <text x="32" y="59" font-family="'Fragment Mono', monospace" font-size="11.5" fill="{TEXT_MUTED}">{esc(subtitle)}</text>

    <!-- Isometric floor grid -->
    <line x1="42" y1="{base_y}" x2="392" y2="{base_y}" stroke="{BORDER}" stroke-width="1.2"/>
    <line x1="54" y1="{base_y + iso_dy}" x2="404" y2="{base_y + iso_dy}" stroke="{BORDER}" stroke-width="0.9" opacity="0.55"/>
    {''.join(bars_svg)}

    <!-- Vertical divider -->
    <line x1="414" y1="84" x2="414" y2="296" stroke="{BORDER}" stroke-width="1"/>

    <!-- Gold 3D Rank Coin -->
    <ellipse cx="{coin_cx}" cy="{coin_cy + 78}" rx="48" ry="9" fill="#000000" opacity="0.55"/>
    <g class="gold-coin">
      <circle cx="{coin_cx + 6}" cy="{coin_cy + 4}" r="60" fill="url(#goldRim)"/>
      <circle cx="{coin_cx}" cy="{coin_cy}" r="60" fill="url(#goldFace)" stroke="#FFE694" stroke-width="2"/>
      <circle cx="{coin_cx}" cy="{coin_cy}" r="49" fill="none" stroke="#8C5D0E" stroke-width="1.6" stroke-dasharray="4 3"/>
      <text x="{coin_cx}" y="{coin_cy + 14}" text-anchor="middle" font-family="'Bricolage Grotesque', sans-serif" font-weight="800" font-size="44" fill="#3A2502">{esc(rank_grade)}</text>
      <text x="{coin_cx}" y="{coin_cy - 26}" text-anchor="middle" font-family="'Fragment Mono', monospace" font-size="10" letter-spacing="1.4" fill="#5E3D07">{esc(rank_lbl)}</text>
    </g>
    <text x="{coin_cx}" y="{coin_cy + 104}" text-anchor="middle" font-family="'Fragment Mono', monospace" font-size="11.5" fill="{TEXT_MUTED}">{esc(score_lbl)}</text>
    """
    return wrap_svg(W, H, fc, css, defs, body, title="GitHub Stats")


# ---------------------------------------------------------------------------
# Card 4b: Most Used Languages 3D Donut (630 x 340)
# ---------------------------------------------------------------------------
def build_languages_card(fm: FontManager, data: dict[str, Any]) -> str:
    W, H = 630, 340
    fc = FontCollector(fm)

    eyebrow = fc.track("MOST USED LANGUAGES", "Fragment Mono", 400)
    subtitle = fc.track("By repository byte count", "Fragment Mono", 400)

    langs = data["languages"][:6]
    palette = [TANGERINE, BUTTER, SAGE, BLUSH, "#E07A5F", "#A29C94"]

    cx, cy = 178.0, 186.0
    rx, ry = 122.0, 66.0
    irx, iry = 58.0, 31.0
    depth = 24.0

    # Build slice geometry angles starting from -90 deg (top)
    angles = []
    cur_a = -math.pi / 2.0
    total_pct = sum(l["pct"] for l in langs) or 100.0
    for idx, lang in enumerate(langs):
        span = (lang["pct"] / total_pct) * math.tau
        angles.append((cur_a, cur_a + span, lang, palette[idx % len(palette)]))
        cur_a += span

    def pt_outer(a: float, y_off: float = 0.0) -> tuple[float, float]:
        return cx + rx * math.cos(a), cy + ry * math.sin(a) + y_off

    def pt_inner(a: float, y_off: float = 0.0) -> tuple[float, float]:
        return cx + irx * math.cos(a), cy + iry * math.sin(a) + y_off

    def slice_top_d(a1: float, a2: float) -> str:
        steps = max(8, int((a2 - a1) / 0.14))
        outer = [pt_outer(a1 + (a2 - a1) * (i / steps)) for i in range(steps + 1)]
        inner = [pt_inner(a2 - (a2 - a1) * (i / steps)) for i in range(steps + 1)]
        d = "M " + " L ".join(f"{x:.2f},{y:.2f}" for x, y in outer)
        d += " L " + " L ".join(f"{x:.2f},{y:.2f}" for x, y in inner) + " Z"
        return d

    def slice_outer_wall_d(a1: float, a2: float) -> str:
        steps = max(8, int((a2 - a1) / 0.14))
        top_arc = [pt_outer(a1 + (a2 - a1) * (i / steps), 0.0) for i in range(steps + 1)]
        bot_arc = [pt_outer(a2 - (a2 - a1) * (i / steps), depth) for i in range(steps + 1)]
        d = "M " + " L ".join(f"{x:.2f},{y:.2f}" for x, y in top_arc)
        d += " L " + " L ".join(f"{x:.2f},{y:.2f}" for x, y in bot_arc) + " Z"
        return d

    def slice_inner_wall_d(a1: float, a2: float) -> str:
        steps = max(6, int((a2 - a1) / 0.16))
        top_arc = [pt_inner(a1 + (a2 - a1) * (i / steps), 0.0) for i in range(steps + 1)]
        bot_arc = [pt_inner(a2 - (a2 - a1) * (i / steps), depth) for i in range(steps + 1)]
        d = "M " + " L ".join(f"{x:.2f},{y:.2f}" for x, y in top_arc)
        d += " L " + " L ".join(f"{x:.2f},{y:.2f}" for x, y in bot_arc) + " Z"
        return d

    # Draw back walls, then front outer walls, then top caps (lifting top slice #0!)
    slice_groups = []
    # Painter's sort by mid-angle sin (back first: sin < 0, front last: sin > 0)
    sorted_slices = sorted(
        enumerate(angles),
        key=lambda item: math.sin((item[1][0] + item[1][1]) / 2.0),
    )

    for s_idx, (a1, a2, lang, col) in sorted_slices:
        wall_col = blend_hex(col, "#000000", 0.40)
        inner_wall_col = blend_hex(col, "#000000", 0.55)
        cls = "top-slice" if s_idx == 0 else "donut-slice"
        delay = s_idx * 0.12

        # Inner hole wall visible on back half (sin < 0)
        inner_seg = ""
        # Sub-intervals where sin(a) <= 0
        for sub_i in range(16):
            sa = a1 + (a2 - a1) * (sub_i / 16.0)
            sb = a1 + (a2 - a1) * ((sub_i + 1) / 16.0)
            if math.sin((sa + sb) / 2.0) <= 0.05:
                inner_seg += f'<path d="{slice_inner_wall_d(sa, sb)}" fill="{inner_wall_col}"/>'

        # Outer wall visible on front half (sin >= 0)
        outer_seg = ""
        for sub_i in range(16):
            sa = a1 + (a2 - a1) * (sub_i / 16.0)
            sb = a1 + (a2 - a1) * ((sub_i + 1) / 16.0)
            if math.sin((sa + sb) / 2.0) >= -0.05:
                outer_seg += f'<path d="{slice_outer_wall_d(sa, sb)}" fill="{wall_col}"/>'

        slice_groups.append(
            f'<g class="{cls}" style="animation-delay:{delay:.2f}s">'
            f'{inner_seg}'
            f'{outer_seg}'
            f'<path d="{slice_top_d(a1, a2)}" fill="{col}" stroke="{BG_CARD}" stroke-width="1.2"/>'
            f'</g>'
        )

    # Legend on right
    legend_svg = []
    for idx, lang in enumerate(langs):
        col = palette[idx % len(palette)]
        ly = 98.0 + idx * 36.0
        lname = fc.track(lang["name"], "Bricolage Grotesque", 700)
        lpct = fc.track(f"{lang['pct']:.1f}%", "Fragment Mono", 400)
        bar_fill_w = max(8.0, (lang["pct"] / 100.0) * 230.0)
        legend_svg.append(
            f'<g transform="translate(342,{ly:.1f})">'
            f'<circle cx="6" cy="8" r="5" fill="{col}"/>'
            f'<text x="20" y="13" font-family="\'Bricolage Grotesque\', sans-serif" font-weight="700" font-size="14" fill="{TEXT_PRIMARY}">{esc(lname)}</text>'
            f'<text x="248" y="13" text-anchor="end" font-family="\'Fragment Mono\', monospace" font-size="12.5" fill="{col}">{esc(lpct)}</text>'
            f'<rect x="20" y="21" width="228" height="4" rx="2" fill="{BG_ELEV2}"/>'
            f'<rect x="20" y="21" width="{min(228.0, bar_fill_w):.1f}" height="4" rx="2" fill="{col}"/>'
            f'</g>'
        )

    top_lang_lbl = fc.track(langs[0]["name"] if langs else "Code", "Bricolage Grotesque", 700)
    css = """
    .donut-slice {
      animation: sliceDrop 0.7s cubic-bezier(0.22, 1, 0.36, 1) both;
    }
    @keyframes sliceDrop {
      0% { opacity: 0.85; transform: translateY(-10px); }
      100% { opacity: 1; transform: translateY(0px); }
    }
    .top-slice {
      animation: sliceDrop 0.7s cubic-bezier(0.22, 1, 0.36, 1) both, topLift 5s ease-in-out 0.9s infinite;
    }
    @keyframes topLift {
      0%, 25%, 75%, 100% { transform: translateY(0px); }
      45%, 60% { transform: translateY(-11px); }
    }
    """

    body = f"""
    {card_frame(W, H)}
    <text x="32" y="38" font-family="'Fragment Mono', monospace" font-size="12" letter-spacing="1.4" fill="{SAGE}">{esc(eyebrow)}</text>
    <text x="32" y="59" font-family="'Fragment Mono', monospace" font-size="11.5" fill="{TEXT_MUTED}">{esc(subtitle)}</text>

    <ellipse cx="{cx}" cy="{cy + depth + 12}" rx="126" ry="62" fill="#000000" opacity="0.48"/>
    {''.join(slice_groups)}
    <text x="{cx}" y="{cy + 4}" text-anchor="middle" font-family="'Bricolage Grotesque', sans-serif" font-weight="700" font-size="13" fill="{TEXT_MUTED}">{esc(top_lang_lbl)}</text>
    {''.join(legend_svg)}
    """
    return wrap_svg(W, H, fc, css, "", body, title="Most Used Languages")


# ---------------------------------------------------------------------------
# Card 5: Streak Card (1280 x 250)
# ---------------------------------------------------------------------------
def build_streak_card(fm: FontManager, data: dict[str, Any]) -> str:
    W, H = 1280, 250
    fc = FontCollector(fm)
    st = data["streak"]

    tot_num = fc.track(fmt_compact(data["yearly_contributions"]), "Bricolage Grotesque", 800)
    tot_lbl = fc.track("Total Contributions (1Y)", "Bricolage Grotesque", 700)
    tot_rng = fc.track(fmt_date_range(st["first_date"], st["last_date"]), "Fragment Mono", 400)

    cur_num = fc.track(str(st["current"]), "Bricolage Grotesque", 800)
    cur_lbl = fc.track("Current Streak", "Bricolage Grotesque", 700)
    cur_rng = fc.track(
        fmt_date_range(st["current_start"], st["current_end"]) if st["current"] > 0 else "Start a commit today",
        "Fragment Mono",
        400,
    )

    lng_num = fc.track(str(st["longest"]), "Bricolage Grotesque", 800)
    lng_lbl = fc.track("Longest Streak", "Bricolage Grotesque", 700)
    lng_rng = fc.track(fmt_date_range(st["longest_start"], st["longest_end"]), "Fragment Mono", 400)

    # Progress ring for current streak relative to longest (min 1)
    ring_r = 58.0
    circ = 2.0 * math.pi * ring_r
    pct = clamp(st["current"] / max(1, st["longest"]), 0.08 if st["current"] > 0 else 0.0, 1.0)
    dash_offset = circ * (1.0 - pct)

    defs = f"""
    <linearGradient id="streakGrad" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="{TANGERINE}"/>
      <stop offset="100%" stop-color="{BUTTER}"/>
    </linearGradient>
    """
    css = f"""
    .flame-outer {{
      transform-origin: 640px 56px;
      animation: flameFlicker 1.8s ease-in-out infinite;
    }}
    .flame-inner {{
      transform-origin: 640px 58px;
      animation: flameFlicker 1.3s ease-in-out 0.2s infinite reverse;
    }}
    @keyframes flameFlicker {{
      0%, 100% {{ transform: scale(1, 1) skewX(0deg); }}
      35% {{ transform: scale(1.06, 1.1) skewX(-3deg); }}
      70% {{ transform: scale(0.95, 1.04) skewX(3deg); }}
    }}
    .ring-prog {{
      animation: ringDraw 1.2s ease-out both;
    }}
    @keyframes ringDraw {{
      from {{ stroke-dashoffset: {circ:.1f}; }}
      to {{ stroke-dashoffset: {dash_offset:.1f}; }}
    }}
    """

    body = f"""
    {card_frame(W, H)}
    <line x1="426" y1="32" x2="426" y2="218" stroke="{BORDER}" stroke-width="1.2"/>
    <line x1="854" y1="32" x2="854" y2="218" stroke="{BORDER}" stroke-width="1.2"/>

    <!-- Total -->
    <text x="213" y="106" text-anchor="middle" font-family="'Bricolage Grotesque', sans-serif" font-weight="800" font-size="52" fill="{TEXT_PRIMARY}">{esc(tot_num)}</text>
    <text x="213" y="142" text-anchor="middle" font-family="'Bricolage Grotesque', sans-serif" font-weight="700" font-size="17" fill="{SAGE}">{esc(tot_lbl)}</text>
    <text x="213" y="170" text-anchor="middle" font-family="'Fragment Mono', monospace" font-size="12.5" fill="{TEXT_MUTED}">{esc(tot_rng)}</text>

    <!-- Current Streak + Ring + Flame -->
    <circle cx="640" cy="110" r="{ring_r}" fill="none" stroke="{BG_ELEV2}" stroke-width="7"/>
    <circle class="ring-prog" cx="640" cy="110" r="{ring_r}" fill="none" stroke="url(#streakGrad)" stroke-width="7"
      stroke-linecap="round" stroke-dasharray="{circ:.1f}" stroke-dashoffset="{dash_offset:.1f}"
      transform="rotate(-90 640 110)"/>
    <!-- Flame badge sitting on top of ring -->
    <circle cx="640" cy="52" r="16" fill="{BG_CARD}"/>
    <path class="flame-outer" d="M640 34c4.8 5.2 9.5 10.6 9.5 16.5a9.5 9.5 0 0 1-19 0c0-3.8 1.9-7.4 4.4-10.3.3 2.5 1.8 4.1 3.2 4.6-1-3.4.3-7.6 1.9-10.8z" fill="{TANGERINE}"/>
    <path class="flame-inner" d="M640 43c2.4 2.7 4.4 5.4 4.4 8.3a4.4 4.4 0 0 1-8.8 0c0-2.1 1-4.3 2.3-5.8.2 1.3 1 2.2 1.8 2.4-.5-1.7-.1-3.3.3-4.9z" fill="{BUTTER}"/>
    <text x="640" y="128" text-anchor="middle" font-family="'Bricolage Grotesque', sans-serif" font-weight="800" font-size="46" fill="{TEXT_PRIMARY}">{esc(cur_num)}</text>
    <text x="640" y="196" text-anchor="middle" font-family="'Bricolage Grotesque', sans-serif" font-weight="700" font-size="17" fill="{TANGERINE}">{esc(cur_lbl)}</text>
    <text x="640" y="220" text-anchor="middle" font-family="'Fragment Mono', monospace" font-size="12.5" fill="{TEXT_MUTED}">{esc(cur_rng)}</text>

    <!-- Longest Streak -->
    <text x="1067" y="106" text-anchor="middle" font-family="'Bricolage Grotesque', sans-serif" font-weight="800" font-size="52" fill="{BUTTER}">{esc(lng_num)}</text>
    <text x="1067" y="142" text-anchor="middle" font-family="'Bricolage Grotesque', sans-serif" font-weight="700" font-size="17" fill="{TEXT_PRIMARY}">{esc(lng_lbl)}</text>
    <text x="1067" y="170" text-anchor="middle" font-family="'Fragment Mono', monospace" font-size="12.5" fill="{TEXT_MUTED}">{esc(lng_rng)}</text>
    """
    return wrap_svg(W, H, fc, css, defs, body, title="GitHub Streak")


# ---------------------------------------------------------------------------
# Card 6: Contribution Tetris (1280 x 350)
# ---------------------------------------------------------------------------
def build_tetris(fm: FontManager, data: dict[str, Any]) -> str:
    W, H = 1280, 372
    fc = FontCollector(fm)

    eyebrow = fc.track("CONTRIBUTION TETRIS · 53 WEEKS", "Fragment Mono", 400)
    title_txt = fc.track(f"{data['yearly_contributions']:,} contributions dropped in", "Bricolage Grotesque", 800)
    less_txt = fc.track("Less", "Fragment Mono", 400)
    more_txt = fc.track("More", "Fragment Mono", 400)

    weeks = data["weeks"][-53:]
    n_weeks = len(weeks)
    grid_x0 = 76.0
    grid_y0 = 180.0
    pitch = 21.5
    cell = 17.5

    # Find max day & busiest day
    max_cnt = 1
    busiest = (0, 0, 0, "")
    last_cell = (0, 0)
    for w_i, w in enumerate(weeks):
        for d in w.get("contributionDays", []):
            cnt = int(d["contributionCount"])
            wd = int(d["weekday"])
            last_cell = (w_i, wd)
            if cnt >= max_cnt:
                max_cnt = cnt
                busiest = (w_i, wd, cnt, d["date"])

    def heat_color(cnt: int) -> str:
        if cnt <= 0:
            return HEAT_SCALE[0]
        r = cnt / max(1, max_cnt)
        idx = min(5, 1 + int(r * 4.99))
        return HEAT_SCALE[idx]

    # Month labels
    month_els = []
    last_m = -1
    for w_i, w in enumerate(weeks):
        days_w = w.get("contributionDays", [])
        if not days_w:
            continue
        try:
            d0 = dt.date.fromisoformat(days_w[0]["date"][:10])
            if d0.month != last_m and w_i < n_weeks - 1:
                last_m = d0.month
                m_lbl = fc.track(d0.strftime("%b"), "Fragment Mono", 400)
                mx = grid_x0 + w_i * pitch
                month_els.append(
                    f'<text x="{mx:.1f}" y="{grid_y0 - 12}" font-family="\'Fragment Mono\', monospace" font-size="11" fill="{TEXT_MUTED}">{esc(m_lbl)}</text>'
                )
        except Exception:
            pass

    # Weekday labels
    wd_els = []
    for wd_i, name in [(1, "Mon"), (3, "Wed"), (5, "Fri")]:
        fc.track(name, "Fragment Mono", 400)
        wy = grid_y0 + wd_i * pitch + 12.5
        wd_els.append(
            f'<text x="58" y="{wy:.1f}" text-anchor="end" font-family="\'Fragment Mono\', monospace" font-size="11" fill="{TEXT_MUTED}">{name}</text>'
        )

    # Cells + light sweep mask shapes
    cells_svg = []
    mask_rects = []
    css_delays = []
    total_dur = 16.0
    drop_span = 8.4  # columns 0..52 drop over 0..8.4s

    for w_i, w in enumerate(weeks):
        for d in w.get("contributionDays", []):
            wd = int(d["weekday"])
            cnt = int(d["contributionCount"])
            cx_cell = grid_x0 + w_i * pitch
            cy_cell = grid_y0 + wd * pitch
            col = heat_color(cnt)
            # Bottom rows settle slightly before top rows within column
            col_t = (w_i / max(1, n_weeks - 1)) * drop_span
            row_stagger = (6 - wd) * 0.035
            delay = col_t + row_stagger

            cls_extra = "today-cell" if (w_i, wd) == last_cell else ""
            if STATIC_MODE:
                cells_svg.append(
                    f'<rect class="{cls_extra}" x="{cx_cell:.1f}" y="{cy_cell:.1f}" width="{cell}" height="{cell}" rx="4" fill="{col}"/>'
                )
            else:
                cells_svg.append(
                    f'<rect class="t-cell {cls_extra}" x="{cx_cell:.1f}" y="{cy_cell:.1f}" width="{cell}" height="{cell}" rx="4" '
                    f'fill="{col}" style="animation-delay:{delay:.3f}s"/>'
                )
            if cnt > 0:
                mask_rects.append(
                    f'<rect x="{cx_cell:.1f}" y="{cy_cell:.1f}" width="{cell}" height="{cell}" rx="4" fill="#FFFFFF"/>'
                )

    # Busiest day tooltip (placed cleanly between crane and month labels)
    bw_i, b_wd, b_cnt, b_date = busiest
    bx = grid_x0 + bw_i * pitch + cell / 2.0
    by = grid_y0 + b_wd * pitch
    tip_str = fc.track(f"Peak: {b_cnt} · {fmt_date_short(b_date)}", "Fragment Mono", 400)
    tip_w = fc.width(tip_str, "Fragment Mono", 400, 11.0) + 18.0
    tip_x = clamp(bx - tip_w / 2.0, grid_x0, W - tip_w - 30.0)
    tip_y = 126.0

    # Today highlight pulse ring
    tw_i, t_wd = last_cell
    tx_c = grid_x0 + tw_i * pitch
    ty_c = grid_y0 + t_wd * pitch

    # Legend swatches
    leg_swatches = []
    leg_x0 = W - 190.0
    for i, hc in enumerate(HEAT_SCALE):
        leg_swatches.append(
            f'<rect x="{leg_x0 + i * 19:.1f}" y="38" width="14" height="14" rx="3.5" fill="{hc}" stroke="{BORDER}" stroke-width="0.8"/>'
        )

    # Gantry crane riding above the grid in sync (rail at y=86)
    rail_x0 = grid_x0
    rail_x1 = grid_x0 + max(0, n_weeks - 1) * pitch
    crane_end_x = rail_x1
    crane_svg = ""
    if STATIC_MODE:
        crane_svg = (
            f'<g transform="translate({crane_end_x:.1f}, 86)">'
            f'<rect x="-14" y="-8" width="28" height="14" rx="4" fill="{BUTTER}"/>'
            f'<circle cx="-7" cy="-1" r="2.2" fill="{BG_CARD}"/><circle cx="7" cy="-1" r="2.2" fill="{BG_CARD}"/>'
            f'<line x1="0" y1="6" x2="0" y2="24" stroke="{TEXT_MUTED}" stroke-width="2"/>'
            f'<path d="M-8 24 L0 19 L8 24 M-7 24 L-5 30 M7 24 L5 30" fill="none" stroke="{BUTTER}" stroke-width="2" stroke-linecap="round"/>'
            f'</g>'
        )
    else:
        crane_svg = (
            f'<g class="crane-trolley anim-only">'
            f'<rect x="-15" y="76" width="30" height="14" rx="4" fill="{BUTTER}"/>'
            f'<circle cx="-7" cy="83" r="2.2" fill="{BG_CARD}"/><circle cx="7" cy="83" r="2.2" fill="{BG_CARD}"/>'
            f'<line x1="0" y1="90" x2="0" y2="104" stroke="{TEXT_MUTED}" stroke-width="2"/>'
            f'<path d="M-8 104 L0 99 L8 104 M-7 104 L-5 110 M7 104 L5 110" fill="none" stroke="{BUTTER}" stroke-width="2" stroke-linecap="round"/>'
            f'<rect class="crane-block" x="-6" y="107" width="12" height="12" rx="3" fill="{TANGERINE}"/>'
            f'</g>'
        )

    defs = f"""
    <mask id="tetrisCellsMask">
      {''.join(mask_rects)}
    </mask>
    <linearGradient id="tetrisSweepGrad" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="#FFFFFF" stop-opacity="0"/>
      <stop offset="50%" stop-color="#FFFFFF" stop-opacity="0.72"/>
      <stop offset="100%" stop-color="#FFFFFF" stop-opacity="0"/>
    </linearGradient>
    """

    # Note: CSS animation-delay up to 8.6s on 16s cycle -> keyframe triggers at 0%..7% (drop), holds to 80%, clears 82..92%
    # Actually with individual animation-delay, at t=0 + delay the cell runs its cycle; to keep all cells clearing TOGETHER at ~13.2s,
    # we can animate the whole grid container clearing together (`@keyframes gridClear` 16s) while each cell drops with `animation-delay` (using `fill-mode: backwards` or 16s loop? Wait: if each cell has different delay on an infinite loop, they wrap at staggered times!).
    # BETTER: Put drop animation on `.t-cell` with `delay` = `col_t`, AND make the cycle sync cleanly: wait — if `grid` resets at 16s, a cell with `delay: 8s` and `dur: 16s` wraps at 24s!
    # SOLUTION: Give ALL cells `dur: 16s` AND `delay: 0s`? No — use CSS custom property `--drop-t`? CSS keyframes can't use vars in percentages, BUT we can group into 18 column-buckets (3 columns per bucket = 18 CSS classes `.col-b0`..`.col-b17`, each with exact keyframe percentage where it drops AND ALL clear together at `82%..92%` on the exact same `16s` clock!).
    # THAT IS SO CLEAN — 100% synchronized 16s loop with zero phase drift!
    bucket_css = []
    n_buckets = 18
    for b_i in range(n_buckets):
        p_drop_start = (b_i / n_buckets) * 52.0  # 0%..52% = 0..8.32s
        p_land = p_drop_start + 4.5
        p_bounce = p_land + 1.5
        bucket_css.append(
            f".cb-{b_i}{{transform-box:fill-box;transform-origin:center;animation:cbAnim{b_i} 16s cubic-bezier(0.22,1,0.36,1) infinite;}}\n"
            f"@keyframes cbAnim{b_i}{{"
            f"0%,{p_drop_start:.2f}%{{opacity:0;transform:translateY(-110px) scale(0.85);}}"
            f"{p_land:.2f}%{{opacity:1;transform:translateY(4px) scale(1.03);}}"
            f"{p_bounce:.2f}%,79%{{opacity:1;transform:translateY(0px) scale(1);}}"
            f"84%{{opacity:0.95;transform:translateY(0px) scale(1.26);}}"
            f"91%,100%{{opacity:0;transform:translateY(0px) scale(0.15);}}"
            f"}}"
        )

    # Re-tag cells with bucket class cb-0..cb-17
    cells_svg = []
    for w_i, w in enumerate(weeks):
        b_i = min(n_buckets - 1, int((w_i / max(1, n_weeks)) * n_buckets))
        for d in w.get("contributionDays", []):
            wd = int(d["weekday"])
            cnt = int(d["contributionCount"])
            cx_cell = grid_x0 + w_i * pitch
            cy_cell = grid_y0 + wd * pitch
            col = heat_color(cnt)
            cls_extra = " today-cell" if (w_i, wd) == last_cell else ""
            if STATIC_MODE:
                cells_svg.append(
                    f'<rect class="{cls_extra.strip()}" x="{cx_cell:.1f}" y="{cy_cell:.1f}" width="{cell}" height="{cell}" rx="4" fill="{col}"/>'
                )
            else:
                cells_svg.append(
                    f'<rect class="cb-{b_i} static-show{cls_extra}" x="{cx_cell:.1f}" y="{cy_cell:.1f}" width="{cell}" height="{cell}" rx="4" fill="{col}"/>'
                )

    css = f"""
    .crane-trolley {{
      animation: craneRide 16s linear infinite;
    }}
    @keyframes craneRide {{
      0% {{ transform: translateX({rail_x0:.1f}px); opacity: 0; }}
      3% {{ opacity: 1; }}
      55% {{ transform: translateX({rail_x1:.1f}px); opacity: 1; }}
      60%, 92% {{ transform: translateX({rail_x1:.1f}px); opacity: 0.35; }}
      96%, 100% {{ transform: translateX({rail_x0:.1f}px); opacity: 0; }}
    }}
    .crane-block {{
      animation: craneBlockBounce 0.45s steps(2, end) infinite;
    }}
    @keyframes craneBlockBounce {{
      0%, 100% {{ opacity: 1; }}
      50% {{ opacity: 0.4; }}
    }}
    .tetris-sweep {{
      animation: tetrisSweep 16s ease-in-out infinite;
    }}
    @keyframes tetrisSweep {{
      0%, 58% {{ transform: translateX(-180px); opacity: 0; }}
      62% {{ opacity: 1; }}
      76% {{ transform: translateX(1260px); opacity: 1; }}
      80%, 100% {{ transform: translateX(1260px); opacity: 0; }}
    }}
    .today-pulse {{
      animation: todayRing 1.8s ease-in-out infinite;
    }}
    @keyframes todayRing {{
      0%, 100% {{ opacity: 1; stroke-width: 2; }}
      50% {{ opacity: 0.35; stroke-width: 3.5; }}
    }}
    {chr(10).join(bucket_css)}
    """

    body = f"""
    {card_frame(W, H)}
    <text x="36" y="38" font-family="'Fragment Mono', monospace" font-size="12" letter-spacing="1.4" fill="{TANGERINE}">{esc(eyebrow)}</text>
    <text x="36" y="68" font-family="'Bricolage Grotesque', sans-serif" font-weight="800" font-size="25" fill="{TEXT_PRIMARY}">{esc(title_txt)}</text>

    <!-- Less..More legend -->
    <text x="{leg_x0 - 10:.1f}" y="49" text-anchor="end" font-family="'Fragment Mono', monospace" font-size="11" fill="{TEXT_MUTED}">{esc(less_txt)}</text>
    {''.join(leg_swatches)}
    <text x="{leg_x0 + len(HEAT_SCALE) * 19 + 4:.1f}" y="49" font-family="'Fragment Mono', monospace" font-size="11" fill="{TEXT_MUTED}">{esc(more_txt)}</text>

    <!-- Crane Rail -->
    <line x1="{rail_x0 - 14:.1f}" y1="86" x2="{rail_x1 + 24:.1f}" y2="86" stroke="{BORDER}" stroke-width="3" stroke-linecap="round"/>
    {crane_svg}

    <!-- Busiest Day Tooltip -->
    <g transform="translate({tip_x:.1f},{tip_y:.1f})">
      <rect width="{tip_w:.1f}" height="22" rx="6" fill="{BG_ELEV2}" stroke="{TANGERINE}" stroke-width="1"/>
      <text x="{tip_w / 2:.1f}" y="14.5" text-anchor="middle" font-family="'Fragment Mono', monospace" font-size="11" fill="{BUTTER}">{esc(tip_str)}</text>
    </g>

    {''.join(month_els)}
    {''.join(wd_els)}
    {''.join(cells_svg)}

    <!-- Light sweep masked to filled squares -->
    <g mask="url(#tetrisCellsMask)" class="anim-only">
      <rect class="tetris-sweep" x="0" y="{grid_y0 - 8}" width="160" height="{7 * pitch + 16}" fill="url(#tetrisSweepGrad)"/>
    </g>

    <!-- Today pulse indicator -->
    <rect class="today-pulse" x="{tx_c - 2:.1f}" y="{ty_c - 2:.1f}" width="{cell + 4}" height="{cell + 4}" rx="5" fill="none" stroke="{BUTTER}" stroke-width="2"/>
    """
    return wrap_svg(W, H, fc, css, defs, body, title="Contribution Tetris")


# ---------------------------------------------------------------------------
# Card 7: Contribution Activity 60-Day 3D Extruded Ribbon (1280 x 360)
# ---------------------------------------------------------------------------
def build_activity_ribbon(fm: FontManager, data: dict[str, Any]) -> str:
    W, H = 1280, 360
    fc = FontCollector(fm)

    days60 = data["days"][-60:]
    while len(days60) < 60:
        days60.insert(0, {"date": dt.date.today().isoformat(), "contributionCount": 0, "weekday": 0})

    eyebrow = fc.track("CONTRIBUTION ACTIVITY · LAST 60 DAYS", "Fragment Mono", 400)
    total60 = sum(d["contributionCount"] for d in days60)
    avg60 = total60 / 60.0
    title_txt = fc.track(f"{total60} contributions · {avg60:.1f}/day avg", "Bricolage Grotesque", 800)

    max_v = max(max(d["contributionCount"] for d in days60), 1)
    peak_i = max(range(60), key=lambda i: days60[i]["contributionCount"])
    peak_d = days60[peak_i]

    # Isometric perspective coordinates
    x_start, x_end = 84.0, 1170.0
    floor_y = 294.0
    dx_depth = 38.0
    dy_depth = -32.0
    max_h = 158.0

    front_pts = []
    back_pts = []
    for i, d in enumerate(days60):
        t = i / 59.0
        bx = x_start + t * (x_end - x_start)
        h_px = 4.0 + (d["contributionCount"] / max_v) * max_h
        front_pts.append((bx, floor_y - h_px))
        back_pts.append((bx + dx_depth, floor_y + dy_depth - h_px))

    # Isometric floor grid
    floor_grid = []
    for k in range(5):
        fy = floor_y + (k / 4.0) * dy_depth
        fx0 = x_start + (k / 4.0) * dx_depth
        fx1 = x_end + (k / 4.0) * dx_depth
        floor_grid.append(
            f'<line x1="{fx0:.1f}" y1="{fy:.1f}" x2="{fx1:.1f}" y2="{fy:.1f}" stroke="{BORDER}" stroke-width="1" opacity="0.55"/>'
        )
    for i in range(0, 60, 10):
        t = i / 59.0
        gx = x_start + t * (x_end - x_start)
        floor_grid.append(
            f'<line x1="{gx:.1f}" y1="{floor_y}" x2="{gx + dx_depth:.1f}" y2="{floor_y + dy_depth:.1f}" stroke="{BORDER}" stroke-width="1" opacity="0.45"/>'
        )
        lbl = fc.track(f"-{59 - i}d" if i < 59 else "Today", "Fragment Mono", 400)
        floor_grid.append(
            f'<text x="{gx:.1f}" y="{floor_y + 24}" text-anchor="middle" font-family="\'Fragment Mono\', monospace" font-size="11" fill="{TEXT_MUTED}">{esc(lbl)}</text>'
        )

    # 59 roof quads shaded butter (#FFD45C) to tangerine (#FF8A3D) by height
    roof_quads = []
    for i in range(59):
        fx0, fy0 = front_pts[i]
        fx1, fy1 = front_pts[i + 1]
        bx0, by0 = back_pts[i]
        bx1, by1 = back_pts[i + 1]
        h_norm = (days60[i]["contributionCount"] + days60[i + 1]["contributionCount"]) / (2.0 * max_v)
        q_col = blend_hex(TANGERINE, BUTTER, h_norm)
        roof_quads.append(
            f'<polygon points="{fx0:.1f},{fy0:.1f} {fx1:.1f},{fy1:.1f} {bx1:.1f},{by1:.1f} {bx0:.1f},{by0:.1f}" '
            f'fill="{q_col}" stroke="{q_col}" stroke-width="0.6" opacity="0.95"/>'
        )

    # Front face polygon
    front_face_pts = " ".join(f"{x:.1f},{y:.1f}" for x, y in front_pts)
    front_face_pts += f" {x_end:.1f},{floor_y:.1f} {x_start:.1f},{floor_y:.1f}"

    # Ridge path for animateMotion dot
    ridge_d = "M " + " L ".join(f"{x:.1f},{y:.1f}" for x, y in front_pts)

    # Peak tag
    px, py = front_pts[peak_i]
    peak_lbl = fc.track(f"Peak: {peak_d['contributionCount']} · {fmt_date_short(peak_d['date'])}", "Fragment Mono", 400)
    peak_w = fc.width(peak_lbl, "Fragment Mono", 400, 11.5) + 20.0
    tag_x = clamp(px - peak_w / 2.0, 40.0, W - peak_w - 40.0)
    tag_y = max(76.0, py - 46.0)

    motion_dot = ""
    if not STATIC_MODE:
        motion_dot = (
            f'<g class="anim-only">'
            f'<circle r="10" fill="{BUTTER}" opacity="0.28"><animateMotion path="{ridge_d}" dur="8s" repeatCount="indefinite"/></circle>'
            f'<circle r="4.8" fill="#FFFFFF" stroke="{TANGERINE}" stroke-width="2"><animateMotion path="{ridge_d}" dur="8s" repeatCount="indefinite"/></circle>'
            f'</g>'
        )

    defs = f"""
    <linearGradient id="ribbonFront" x1="0%" y1="0%" x2="0%" y2="100%">
      <stop offset="0%" stop-color="{TANGERINE}" stop-opacity="0.78"/>
      <stop offset="55%" stop-color="{TANGERINE}" stop-opacity="0.28"/>
      <stop offset="100%" stop-color="{BG_CARD}" stop-opacity="0.06"/>
    </linearGradient>
    """
    css = f"""
    .ribbon-group {{
      transform-box: view-box;
      transform-origin: 640px {floor_y}px;
      animation: ribbonRise 1.0s cubic-bezier(0.22, 1, 0.36, 1) both;
    }}
    @keyframes ribbonRise {{
      0% {{ transform: scaleY(0.35); opacity: 0.85; }}
      100% {{ transform: scaleY(1); opacity: 1; }}
    }}
    """

    body = f"""
    {card_frame(W, H)}
    <text x="36" y="38" font-family="'Fragment Mono', monospace" font-size="12" letter-spacing="1.4" fill="{TANGERINE}">{esc(eyebrow)}</text>
    <text x="36" y="68" font-family="'Bricolage Grotesque', sans-serif" font-weight="800" font-size="25" fill="{TEXT_PRIMARY}">{esc(title_txt)}</text>

    {''.join(floor_grid)}

    <g class="ribbon-group">
      {''.join(roof_quads)}
      <polygon points="{front_face_pts}" fill="url(#ribbonFront)"/>
      <path d="{ridge_d}" fill="none" stroke="{BUTTER}" stroke-width="2.2" stroke-linejoin="round"/>
      {motion_dot}
      <line x1="{px:.1f}" y1="{tag_y + 24:.1f}" x2="{px:.1f}" y2="{py:.1f}" stroke="{BUTTER}" stroke-width="1.2" stroke-dasharray="3 3"/>
      <circle cx="{px:.1f}" cy="{py:.1f}" r="4.5" fill="{BUTTER}"/>
      <g transform="translate({tag_x:.1f},{tag_y:.1f})">
        <rect width="{peak_w:.1f}" height="24" rx="7" fill="{BG_ELEV2}" stroke="{BUTTER}" stroke-width="1.1"/>
        <text x="{peak_w / 2:.1f}" y="15.5" text-anchor="middle" font-family="'Fragment Mono', monospace" font-size="11.5" fill="{BUTTER}">{esc(peak_lbl)}</text>
      </g>
    </g>
    """
    return wrap_svg(W, H, fc, css, defs, body, title="Contribution Activity")


# ---------------------------------------------------------------------------
# Card 8: Trophy Cabinet (1280 x 330)
# ---------------------------------------------------------------------------
def build_trophies(fm: FontManager, data: dict[str, Any]) -> str:
    W, H = 1280, 330
    fc = FontCollector(fm)

    eyebrow = fc.track("TROPHY CABINET · AUTO-RANKED MILESTONES", "Fragment Mono", 400)
    heading = fc.track("Engineering Honors", "Bricolage Grotesque", 800)

    specs = [
        ("COMMITS", data["commits"], [100, 500, 1000, 2500]),
        ("STARS", data["stars"], [1, 10, 50, 200]),
        ("PULL REQS", data["prs"], [10, 40, 100, 250]),
        ("REPOS", data["repos"], [5, 15, 35, 60]),
        ("FOLLOWERS", data["followers"], [5, 20, 50, 150]),
        ("ISSUES", data["issues"], [5, 20, 50, 120]),
        ("YEARS", data["years"], [1, 2, 4, 6]),
    ]

    metal_pal = {
        "GOLD": ("#FFF3B8", "#FFD45C", "#B87E14"),
        "SILVER": ("#FFFFFF", "#C9CDD4", "#6E7480"),
        "BRONZE": ("#FFD1B3", "#E08B58", "#8A4622"),
    }

    defs_parts = []
    for m_name, (c0, c1, c2) in metal_pal.items():
        turntable = ""
        if not STATIC_MODE:
            turntable = (
                '<animate attributeName="x1" values="-40%;60%;-40%" dur="5.5s" repeatCount="indefinite"/>'
                '<animate attributeName="x2" values="60%;160%;60%" dur="5.5s" repeatCount="indefinite"/>'
            )
        defs_parts.append(
            f'<linearGradient id="metal{m_name}" x1="0%" y1="0%" x2="100%" y2="0%">'
            f'{turntable}'
            f'<stop offset="0%" stop-color="{c2}"/>'
            f'<stop offset="35%" stop-color="{c1}"/>'
            f'<stop offset="52%" stop-color="{c0}"/>'
            f'<stop offset="70%" stop-color="{c1}"/>'
            f'<stop offset="100%" stop-color="{c2}"/>'
            f'</linearGradient>'
        )

    defs_parts.append(
        f'<linearGradient id="spotCone" x1="0%" y1="0%" x2="0%" y2="100%">'
        f'<stop offset="0%" stop-color="#FFF5D6" stop-opacity="0.16"/>'
        f'<stop offset="100%" stop-color="#FFF5D6" stop-opacity="0"/>'
        f'</linearGradient>'
    )

    bays = []
    bay_w = 166.0
    gap = 10.0
    x0 = (W - (len(specs) * bay_w + (len(specs) - 1) * gap)) / 2.0

    for idx, (label, raw_val, thresh) in enumerate(specs):
        # Determine tier & rank
        if raw_val >= thresh[2]:
            metal, rank = "GOLD", "S" if raw_val >= thresh[3] else "A"
            next_t = thresh[3] if raw_val < thresh[3] else thresh[3]
        elif raw_val >= thresh[1]:
            metal, rank = "SILVER", "B"
            next_t = thresh[2]
        else:
            metal, rank = "BRONZE", "C"
            next_t = thresh[1]

        prog = clamp(raw_val / max(1, next_t), 0.08, 1.0)
        bx = x0 + idx * (bay_w + gap)
        cx_b = bx + bay_w / 2.0
        accent = metal_pal[metal][1]

        lbl_s = fc.track(label, "Fragment Mono", 400)
        val_s = fc.track(f"{raw_val:g}" if isinstance(raw_val, float) else fmt_compact(int(raw_val)), "Bricolage Grotesque", 700)
        tier_s = fc.track(metal, "Fragment Mono", 400)
        fc.track(rank, "Bricolage Grotesque", 800)

        delay = idx * 0.25
        bays.append(
            f'<g>'
            # Spotlight beam
            f'<polygon points="{cx_b - 18:.1f},84 {cx_b + 18:.1f},84 {cx_b + 66:.1f},244 {cx_b - 66:.1f},244" fill="url(#spotCone)"/>'
            f'<rect x="{cx_b - 14:.1f}" y="82" width="28" height="4" rx="2" fill="{accent}" opacity="0.65"/>'
            # Floating 3D Trophy
            f'<g class="trophy-float" style="animation-delay:{delay:.2f}s">'
            # Handles
            f'<path d="M{cx_b - 22:.1f},128 C{cx_b - 37:.1f},128 {cx_b - 37:.1f},152 {cx_b - 18:.1f},154" fill="none" stroke="{metal_pal[metal][1]}" stroke-width="3.2" stroke-linecap="round"/>'
            f'<path d="M{cx_b + 22:.1f},128 C{cx_b + 37:.1f},128 {cx_b + 37:.1f},152 {cx_b + 18:.1f},154" fill="none" stroke="{metal_pal[metal][1]}" stroke-width="3.2" stroke-linecap="round"/>'
            # Chalice body
            f'<path d="M{cx_b - 23:.1f},120 L{cx_b + 23:.1f},120 L{cx_b + 17:.1f},162 Q{cx_b},{178} {cx_b - 17:.1f},162 Z" fill="url(#metal{metal})"/>'
            f'<ellipse cx="{cx_b:.1f}" cy="120" rx="23" ry="5.5" fill="{metal_pal[metal][0]}"/>'
            # Stem & Base
            f'<rect x="{cx_b - 4.5:.1f}" y="170" width="9" height="20" fill="url(#metal{metal})"/>'
            f'<path d="M{cx_b - 16:.1f},190 L{cx_b + 16:.1f},190 L{cx_b + 20:.1f},199 L{cx_b - 20:.1f},199 Z" fill="url(#metal{metal})"/>'
            # Engraved Rank
            f'<text x="{cx_b:.1f}" y="154" text-anchor="middle" font-family="\'Bricolage Grotesque\', sans-serif" font-weight="800" font-size="22" fill="#2A1C06" opacity="0.82">{esc(rank)}</text>'
            f'</g>'
            # 3D Pedestal
            f'<polygon points="{cx_b - 44:.1f},220 {cx_b + 44:.1f},220 {cx_b + 54:.1f},230 {cx_b - 54:.1f},230" fill="#262930"/>'
            f'<rect x="{cx_b - 54:.1f}" y="230" width="108" height="16" rx="2" fill="#181A20" stroke="{BORDER}" stroke-width="1"/>'
            f'<rect x="{cx_b - 54:.1f}" y="230" width="108" height="2.5" fill="{accent}" opacity="0.75"/>'
            # Labels + progress bar
            f'<text x="{cx_b:.1f}" y="264" text-anchor="middle" font-family="\'Fragment Mono\', monospace" font-size="10.5" letter-spacing="0.8" fill="{accent}">{esc(tier_s)} · {esc(lbl_s)}</text>'
            f'<text x="{cx_b:.1f}" y="286" text-anchor="middle" font-family="\'Bricolage Grotesque\', sans-serif" font-weight="700" font-size="18" fill="{TEXT_PRIMARY}">{esc(val_s)}</text>'
            f'<rect x="{cx_b - 44:.1f}" y="296" width="88" height="5" rx="2.5" fill="{BG_ELEV2}"/>'
            f'<rect x="{cx_b - 44:.1f}" y="296" width="{88 * prog:.1f}" height="5" rx="2.5" fill="{accent}"/>'
            f'</g>'
        )

    css = """
    .trophy-float {
      animation: trophyBob 3.4s ease-in-out infinite;
    }
    @keyframes trophyBob {
      0%, 100% { transform: translateY(0px); }
      50% { transform: translateY(-7px); }
    }
    """

    body = f"""
    {card_frame(W, H)}
    <text x="36" y="38" font-family="'Fragment Mono', monospace" font-size="12" letter-spacing="1.4" fill="{BUTTER}">{esc(eyebrow)}</text>
    <text x="36" y="68" font-family="'Bricolage Grotesque', sans-serif" font-weight="800" font-size="25" fill="{TEXT_PRIMARY}">{esc(heading)}</text>
    {''.join(bays)}
    """
    return wrap_svg(W, H, fc, css, "\n".join(defs_parts), body, title="Trophy Cabinet")


# ---------------------------------------------------------------------------
# Card 9: GitHub Achievements Hexagon Badges (1280 x 260)
# ---------------------------------------------------------------------------
def achievement_glyph(name: str, cx: float, cy: float, col: str) -> str:
    low = name.lower()
    if "shark" in low:
        return (
            f'<g transform="translate({cx},{cy})">'
            f'<path d="M-22 10 Q-10 -22 14 -20 Q6 -2 18 10 Z" fill="{col}"/>'
            f'<path d="M-24 14 Q-12 8 0 14 T24 14" fill="none" stroke="{TEXT_PRIMARY}" stroke-width="2.6" stroke-linecap="round"/>'
            f'</g>'
        )
    if "quickdraw" in low:
        return (
            f'<g transform="translate({cx},{cy})">'
            f'<circle cx="0" cy="0" r="18" fill="none" stroke="{col}" stroke-width="2.2" stroke-dasharray="5 3"/>'
            f'<path d="M3 -16 L-9 2 L1 2 L-4 16 L11 -3 L1 -3 Z" fill="{BUTTER}"/>'
            f'</g>'
        )
    if "yolo" in low:
        return (
            f'<g transform="translate({cx},{cy})">'
            f'<path d="M0 -20 L5 -5 L20 0 L5 5 L0 20 L-5 5 L-20 0 L-5 -5 Z" fill="{col}"/>'
            f'<circle cx="0" cy="0" r="6" fill="{BG_CARD}"/>'
            f'</g>'
        )
    if "star" in low:
        return (
            f'<g transform="translate({cx},{cy})">'
            f'<polygon points="0,-20 5,-6 20,-6 8,3 13,18 0,9 -13,18 -8,3 -20,-6 -5,-6" fill="{col}"/>'
            f'</g>'
        )
    # Generic award glyph
    return (
        f'<g transform="translate({cx},{cy})">'
        f'<circle cx="0" cy="-4" r="14" fill="none" stroke="{col}" stroke-width="3"/>'
        f'<path d="M-7 8 L-9 21 L0 16 L9 21 L7 8" fill="{col}"/>'
        f'</g>'
    )


def hex_points(cx: float, cy: float, r: float) -> str:
    pts = []
    for i in range(6):
        ang = math.radians(60 * i - 90)
        pts.append(f"{cx + r * math.cos(ang):.2f},{cy + r * math.sin(ang):.2f}")
    return " ".join(pts)


def build_achievements(fm: FontManager, data: dict[str, Any]) -> str:
    W, H = 1280, 260
    fc = FontCollector(fm)

    eyebrow = fc.track("GITHUB ACHIEVEMENTS", "Fragment Mono", 400)
    sub = fc.track(f"Earned on @{USERNAME} · scraped from profile", "Fragment Mono", 400)

    achs = data["achievements"][:6]
    accents = [TANGERINE, BUTTER, SAGE, BLUSH, TANGERINE, SAGE]
    n = len(achs)
    spacing = 240.0
    x_start = (W - (n - 1) * spacing) / 2.0

    badges_svg = []
    css_rules = []
    for idx, ach in enumerate(achs):
        cx = x_start + idx * spacing
        cy = 148.0
        col = accents[idx % len(accents)]
        name_s = fc.track(ach["name"], "Bricolage Grotesque", 700)
        tier_s = ach.get("tier", "x1")
        has_tier = tier_s and tier_s.lower() != "x1"

        tier_chip = ""
        if has_tier:
            fc.track(tier_s, "Fragment Mono", 400)
            tier_chip = (
                f'<g transform="translate({cx + 26:.1f},{cy + 22:.1f})">'
                f'<rect width="34" height="22" rx="11" fill="{BUTTER}" stroke="{BG_CARD}" stroke-width="2"/>'
                f'<text x="17" y="15" text-anchor="middle" font-family="\'Fragment Mono\', monospace" font-weight="700" font-size="11.5" fill="{BG_CARD}">{esc(tier_s)}</text>'
                f'</g>'
            )

        if not STATIC_MODE:
            delay = idx * 1.4
            css_rules.append(
                f".ach-{idx}{{transform-origin:{cx:.1f}px {cy:.1f}px;"
                f"animation:achSpinIn 0.8s cubic-bezier(0.22,1,0.36,1) {idx * 0.15:.2f}s both, "
                f"achFlip 9s ease-in-out {delay + 1.5:.2f}s infinite;}}"
            )

        badges_svg.append(
            f'<g>'
            f'<g class="ach-{idx}">'
            f'<polygon points="{hex_points(cx, cy, 56)}" fill="{BG_ELEV2}" stroke="{col}" stroke-width="2.4"/>'
            f'<polygon points="{hex_points(cx, cy, 46)}" fill="{BG_CARD}" stroke="{BORDER}" stroke-width="1"/>'
            f'{achievement_glyph(ach["name"], cx, cy, col)}'
            f'{tier_chip}'
            f'</g>'
            f'<text x="{cx:.1f}" y="{cy + 78:.1f}" text-anchor="middle" font-family="\'Bricolage Grotesque\', sans-serif" font-weight="700" font-size="16" fill="{TEXT_PRIMARY}">{esc(name_s)}</text>'
            f'</g>'
        )

    css = f"""
    @keyframes achSpinIn {{
      0% {{ opacity: 0.92; transform: scale(0.86) rotate(-14deg); }}
      100% {{ opacity: 1; transform: scale(1) rotate(0deg); }}
    }}
    @keyframes achFlip {{
      0%, 82%, 100% {{ transform: scaleX(1); }}
      90% {{ transform: scaleX(0.08); }}
    }}
    {chr(10).join(css_rules)}
    """

    body = f"""
    {card_frame(W, H)}
    <text x="36" y="38" font-family="'Fragment Mono', monospace" font-size="12" letter-spacing="1.4" fill="{BLUSH}">{esc(eyebrow)}</text>
    <text x="36" y="60" font-family="'Fragment Mono', monospace" font-size="12" fill="{TEXT_MUTED}">{esc(sub)}</text>
    {''.join(badges_svg)}
    """
    return wrap_svg(W, H, fc, css, "", body, title="GitHub Achievements")


# ---------------------------------------------------------------------------
# Card 10: Competitive Programming (1280 x 260)
# ---------------------------------------------------------------------------
def build_competitive(fm: FontManager, icons: dict[str, Any]) -> str:
    W, H = 1280, 260
    fc = FontCollector(fm)

    eyebrow = fc.track("COMPETITIVE PROGRAMMING", "Fragment Mono", 400)
    sub = fc.track("Problem solving & algorithmic practice · platform handles & counts coming soon", "Fragment Mono", 400)

    platforms = PROFILE_CONFIG["coding_platforms"]
    cw, ch = 286.0, 152.0
    gap = 18.0
    x0 = (W - (4 * cw + 3 * gap)) / 2.0
    y0 = 82.0

    cards_svg = []
    clips_svg = []
    for idx, p in enumerate(platforms):
        px = x0 + idx * (cw + gap)
        col = p["color"]
        name_s = fc.track(p["name"], "Bricolage Grotesque", 800)
        count_s = fc.track(f"{p['count']} {p['unit']}" if p["count"] > 0 else "Pending", "Bricolage Grotesque", 800)
        note_s = fc.track(p["note"], "Fragment Mono", 400)
        chip_s = fc.track(p["handle"], "Fragment Mono", 400)
        chip_w = fc.width(chip_s, "Fragment Mono", 400, 10.5) + 16.0
        prog = clamp(p["count"] / max(1, p["target"]), 0.08, 1.0)

        clips_svg.append(f'<clipPath id="cpClip{idx}"><rect x="0" y="0" width="{cw}" height="{ch}" rx="16"/></clipPath>')
        delay = idx * 0.65

        name_size = 18.0
        while fc.width(name_s, "Bricolage Grotesque", 800, name_size) > (cw - chip_w - 72.0) and name_size > 14.0:
            name_size -= 0.5

        cards_svg.append(
            f'<g transform="translate({px:.1f},{y0:.1f})">'
            f'<g class="cp-bob" style="animation-delay:{delay:.2f}s">'
            f'<g clip-path="url(#cpClip{idx})">'
            f'<rect width="{cw}" height="{ch}" rx="16" fill="{col}"/>'
            # Big faded logo watermark
            f'{icon_svg(icons, p["key"], cw - 102, ch - 96, 108, BG_CARD, opacity=0.10)}'
            # Shine sweep
            f'<rect class="cp-shine anim-only" x="-120" y="-20" width="90" height="220" transform="skewX(-22)" fill="#FFFFFF" opacity="0.24" style="animation-delay:{idx * 1.4:.1f}s"/>'
            f'</g>'
            f'<rect width="{cw}" height="{ch}" rx="16" fill="none" stroke="#FFFFFF" stroke-opacity="0.22" stroke-width="1"/>'
            # Top row
            f'{icon_svg(icons, p["key"], 18, 18, 22, BG_CARD)}'
            f'<text x="46" y="34.5" font-family="\'Bricolage Grotesque\', sans-serif" font-weight="800" font-size="{name_size:.1f}" fill="{BG_CARD}">{esc(name_s)}</text>'
            f'<rect x="{cw - chip_w - 14:.1f}" y="17" width="{chip_w:.1f}" height="21" rx="10.5" fill="{BG_CARD}" opacity="0.16"/>'
            f'<text x="{cw - chip_w / 2 - 14:.1f}" y="31" text-anchor="middle" font-family="\'Fragment Mono\', monospace" font-size="10.5" fill="{BG_CARD}">{esc(chip_s)}</text>'
            # Center count
            f'<text x="18" y="88" font-family="\'Bricolage Grotesque\', sans-serif" font-weight="800" font-size="30" fill="{BG_CARD}">{esc(count_s)}</text>'
            f'<text x="18" y="110" font-family="\'Fragment Mono\', monospace" font-size="10.5" fill="{BG_CARD}" opacity="0.78">{esc(note_s)}</text>'
            # Bottom progress bar
            f'<rect x="18" y="128" width="{cw - 36:.1f}" height="7" rx="3.5" fill="{BG_CARD}" opacity="0.22"/>'
            f'<rect x="18" y="128" width="{(cw - 36) * prog:.1f}" height="7" rx="3.5" fill="{BG_CARD}" opacity="0.88"/>'
            f'</g>'
            f'</g>'
        )

    css = """
    .cp-bob {
      animation: cpBob 4.0s ease-in-out infinite;
    }
    @keyframes cpBob {
      0%, 100% { transform: translateY(0px); }
      50% { transform: translateY(-5px); }
    }
    .cp-shine {
      animation: cpShine 7.5s ease-in-out infinite;
    }
    @keyframes cpShine {
      0%, 62% { transform: translateX(0px) skewX(-22deg); opacity: 0; }
      74% { opacity: 0.28; }
      90%, 100% { transform: translateX(460px) skewX(-22deg); opacity: 0; }
    }
    """

    body = f"""
    {card_frame(W, H)}
    <text x="36" y="38" font-family="'Fragment Mono', monospace" font-size="12" letter-spacing="1.4" fill="{TANGERINE}">{esc(eyebrow)}</text>
    <text x="36" y="60" font-family="'Fragment Mono', monospace" font-size="12" fill="{TEXT_MUTED}">{esc(sub)}</text>
    {''.join(cards_svg)}
    """
    return wrap_svg(W, H, fc, css, "\n".join(clips_svg), body, title="Competitive Programming")


# ---------------------------------------------------------------------------
# Card 11: Pinned Project Half Cards (4 cards, each 630 x 235)
# ---------------------------------------------------------------------------
def build_project_card(fm: FontManager, icons: dict[str, Any], proj: dict[str, Any], idx: int) -> str:
    W, H = 630, 235
    fc = FontCollector(fm)

    col = proj["color"]
    name_s = fc.track(proj["slug"], "Bricolage Grotesque", 800)
    pub_s = fc.track("Public", "Fragment Mono", 400)
    l1 = fc.track(proj["line1"], "Bricolage Grotesque", 500)
    l2 = fc.track(proj["line2"], "Bricolage Grotesque", 500)
    lang_s = fc.track(proj["language"], "Fragment Mono", 400)

    pub_w = fc.width(pub_s, "Fragment Mono", 400, 11.5) + 20.0
    lang_w = fc.width(lang_s, "Fragment Mono", 400, 12.0) + 32.0

    # Tech-logo chips positioned after language pill
    chips = []
    chip_x = 30.0 + lang_w + 10.0
    for slug, t_lbl in proj["tech"]:
        fc.track(t_lbl, "Fragment Mono", 400)
        tw = fc.width(t_lbl, "Fragment Mono", 400, 11.5)
        cw = tw + 34.0
        chips.append(
            f'<g transform="translate({chip_x:.1f}, 178)">'
            f'<rect width="{cw:.1f}" height="28" rx="14" fill="{BG_CARD}" opacity="0.88"/>'
            f'{icon_svg(icons, slug, 10, 6.5, 15, col)}'
            f'<text x="30" y="18" font-family="\'Fragment Mono\', monospace" font-size="11.5" fill="{TEXT_PRIMARY}">{esc(t_lbl)}</text>'
            f'</g>'
        )
        chip_x += cw + 8.0

    defs = f'<clipPath id="projClip"><rect x="0" y="0" width="{W}" height="{H}" rx="18"/></clipPath>'
    css = f"""
    .proj-shine {{
      animation: projSweep 8s ease-in-out {idx * 1.3:.1f}s infinite;
    }}
    @keyframes projSweep {{
      0%, 66% {{ transform: translateX(0px) skewX(-24deg); opacity: 0; }}
      76% {{ opacity: 0.22; }}
      94%, 100% {{ transform: translateX(860px) skewX(-24deg); opacity: 0; }}
    }}
    """

    body = f"""
    <a href="{esc(proj['url'])}" target="_blank">
      <g clip-path="url(#projClip)">
        <rect width="{W}" height="{H}" rx="18" fill="{col}"/>
        {icon_svg(icons, proj['tech'][0][0], W - 180, H - 150, 195, BG_CARD, opacity=0.09)}
        <rect class="proj-shine anim-only" x="-160" y="-20" width="120" height="{H + 40}" fill="#FFFFFF" opacity="0.22"/>
      </g>
      <rect x="0.75" y="0.75" width="{W - 1.5:.2f}" height="{H - 1.5:.2f}" rx="18" fill="none" stroke="#FFFFFF" stroke-opacity="0.25" stroke-width="1.5"/>

      <!-- Repo icon + Name + Public chip -->
      <path d="M32 30h12a2 2 0 0 1 2 2v16a2 2 0 0 1-2 2H32a3 3 0 0 1-3-3V33a3 3 0 0 1 3-3zm0 3v12h12V33H32zm2 14a1 1 0 0 0 0 2h10v-2H34z" fill="{BG_CARD}"/>
      <text x="56" y="47" font-family="'Bricolage Grotesque', sans-serif" font-weight="800" font-size="25" fill="{BG_CARD}">{esc(name_s)}</text>
      <rect x="{W - pub_w - 28:.1f}" y="27" width="{pub_w:.1f}" height="24" rx="12" fill="{BG_CARD}" opacity="0.16"/>
      <text x="{W - pub_w / 2 - 28:.1f}" y="43" text-anchor="middle" font-family="'Fragment Mono', monospace" font-size="11.5" fill="{BG_CARD}">{esc(pub_s)}</text>

      <!-- Two-line description -->
      <text x="30" y="98" font-family="'Bricolage Grotesque', sans-serif" font-weight="500" font-size="17" fill="{BG_CARD}" opacity="0.90">{esc(l1)}</text>
      <text x="30" y="124" font-family="'Bricolage Grotesque', sans-serif" font-weight="500" font-size="17" fill="{BG_CARD}" opacity="0.90">{esc(l2)}</text>

      <!-- Language pill + tech-logo chips -->
      <rect x="30" y="178" width="{lang_w:.1f}" height="28" rx="14" fill="{BG_CARD}"/>
      <circle cx="44" cy="192" r="4.5" fill="{col}"/>
      <text x="54" y="196" font-family="'Fragment Mono', monospace" font-size="12" fill="{TEXT_PRIMARY}">{esc(lang_s)}</text>
      {''.join(chips)}
    </a>
    """
    return wrap_svg(W, H, fc, css, defs, body, title=f"Project: {proj['slug']}")


# ---------------------------------------------------------------------------
# Card 12: Link Button (172 x 60) + Footer (1280 x 88)
# ---------------------------------------------------------------------------
def build_link_button(fm: FontManager, icons: dict[str, Any], link: dict[str, str], idx: int) -> str:
    W, H = 172, 60
    fc = FontCollector(fm)

    lbl = fc.track(link["label"], "Bricolage Grotesque", 700)
    accent = link["accent"]
    tw = fc.width(lbl, "Bricolage Grotesque", 700, 15.0)
    total_content_w = 20.0 + 9.0 + tw
    start_x = (W - total_content_w) / 2.0

    defs = f"""
    <linearGradient id="btnGlow{idx}" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="{accent}" stop-opacity="0"/>
      <stop offset="50%" stop-color="{accent}" stop-opacity="1"/>
      <stop offset="100%" stop-color="{accent}" stop-opacity="0"/>
    </linearGradient>
    """
    css = f"""
    .glow-line {{
      transform-origin: {W / 2:.1f}px 55px;
      animation: glowPulse 3.2s ease-in-out {idx * 0.35:.2f}s infinite;
    }}
    @keyframes glowPulse {{
      0%, 100% {{ transform: scaleX(0.55); opacity: 0.55; }}
      50% {{ transform: scaleX(1.0); opacity: 1; }}
    }}
    """

    body = f"""
    <a href="{esc(link['url'])}" target="_blank">
      {card_frame(W, H, radius=14)}
      {icon_svg(icons, link['icon'], start_x, 19, 20, accent)}
      <text x="{start_x + 29:.1f}" y="35" font-family="'Bricolage Grotesque', sans-serif" font-weight="700" font-size="15" fill="{TEXT_PRIMARY}">{esc(lbl)}</text>
      <rect class="glow-line" x="18" y="53" width="{W - 36}" height="3" rx="1.5" fill="url(#btnGlow{idx})"/>
    </a>
    """
    return wrap_svg(W, H, fc, css, defs, body, title=link["label"])


def build_footer(fm: FontManager) -> str:
    W, H = 1280, 88
    fc = FontCollector(fm)

    prompt = fc.track("shaijo@github:~$ ", "Fragment Mono", 400)
    msg = fc.track("Thanks for stopping by — let's build something that scales.", "Fragment Mono", 400)
    prompt_w = fc.width(prompt, "Fragment Mono", 400, 16.5)
    msg_w = fc.width(msg, "Fragment Mono", 400, 16.5)
    total_w = prompt_w + msg_w + 16.0
    x0 = (W - total_w) / 2.0
    msg_x = x0 + prompt_w
    n_chars = len(msg)

    defs = f"""
    <clipPath id="footerTypeClip">
      <rect class="f-clip" x="0" y="0" width="{msg_w if STATIC_MODE else 0:.2f}" height="34"/>
    </clipPath>
    """
    css = f"""
    .f-clip {{
      animation: footType 10s steps({n_chars}, end) infinite;
    }}
    @keyframes footType {{
      0%, 4% {{ width: 0px; }}
      42%, 86% {{ width: {msg_w:.2f}px; }}
      94%, 100% {{ width: 0px; }}
    }}
    .f-cur {{
      animation: footCurX 10s steps({n_chars}, end) infinite, footBlink 0.75s steps(2, start) infinite;
    }}
    @keyframes footCurX {{
      0%, 4% {{ transform: translateX(0px); }}
      42%, 86% {{ transform: translateX({msg_w:.2f}px); }}
      94%, 100% {{ transform: translateX(0px); }}
    }}
    @keyframes footBlink {{
      0%, 49% {{ opacity: 1; }}
      50%, 100% {{ opacity: 0; }}
    }}
    """

    cur_x_static = msg_w + 4 if STATIC_MODE else 4
    body = f"""
    {card_frame(W, H, radius=18)}
    <text x="{x0:.1f}" y="50" font-family="'Fragment Mono', monospace" font-size="16.5" fill="{TANGERINE}">{esc(prompt)}</text>
    <g transform="translate({msg_x:.1f}, 28)">
      <g clip-path="url(#footerTypeClip)">
        <text x="0" y="22" font-family="'Fragment Mono', monospace" font-size="16.5" fill="{TEXT_PRIMARY}">{esc(msg)}</text>
      </g>
      <rect class="f-cur" x="{cur_x_static if STATIC_MODE else 4:.2f}" y="4" width="10" height="21" rx="2" fill="{TANGERINE}"/>
    </g>
    """
    return wrap_svg(W, H, fc, css, defs, body, title="Footer")


# ---------------------------------------------------------------------------
# Main Render Pipeline
# ---------------------------------------------------------------------------
def main() -> None:
    CARDS_DIR.mkdir(parents=True, exist_ok=True)
    fm = FontManager()
    icons = load_icons()
    data = fetch_github_data()

    outputs: dict[str, str] = {
        "01-header.svg": build_header(fm, icons, data),
        "02-about.svg": build_about_chat(fm, data),
        "03-tech-stack.svg": build_tech_stack(fm, icons),
        "04a-stats.svg": build_stats_card(fm, data),
        "04b-languages.svg": build_languages_card(fm, data),
        "05-streak.svg": build_streak_card(fm, data),
        "06-tetris.svg": build_tetris(fm, data),
        "07-activity.svg": build_activity_ribbon(fm, data),
        "08-trophies.svg": build_trophies(fm, data),
        "09-achievements.svg": build_achievements(fm, data),
        "10-competitive.svg": build_competitive(fm, icons),
        "13-footer.svg": build_footer(fm),
    }

    for idx, proj in enumerate(PROFILE_CONFIG["projects"], start=1):
        outputs[f"11-project-{idx}.svg"] = build_project_card(fm, icons, proj, idx - 1)

    for idx, link in enumerate(PROFILE_CONFIG["links"]):
        outputs[f"12-btn-{link['id']}.svg"] = build_link_button(fm, icons, link, idx)

    for fname, svg_src in outputs.items():
        out_path = CARDS_DIR / fname
        out_path.write_text(svg_src, encoding="utf-8")
        print(f"Wrote {out_path.relative_to(ROOT_DIR.parent)} ({len(svg_src):,} bytes)")

    print(
        f"Done ({len(outputs)} SVGs, mode={'STATIC' if STATIC_MODE else 'ANIMATED'}, "
        f"data={'SAMPLE' if data['is_sample'] else 'LIVE'})."
    )


if __name__ == "__main__":
    main()
