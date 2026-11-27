"""Deterministic Mature Pixel RPG SVG Generator (Obsidian & Antique Brass) for @codebypython.

Reads `metrics.json` and renders 6 self-contained, zero-emoji, zero-neon, XML-valid
16-bit Tactical Pixel RPG `<svg>` panels into `assets/`:
  1. `hero-pixel-rpg.svg`              (880x284)
  2. `telemetry-pixel-rpg.svg`         (880x210)
  3. `featured-quests-pixel-rpg.svg`   (880x368)
  4. `tech-arsenal-pixel-rpg.svg`      (880x210)
  5. `contrib-chronicle-pixel-rpg.svg` (880x200)
  6. `rpg-divider.svg`                 (880x18)
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import math
import pathlib
import sys
from typing import Any, Dict, List, Optional, Sequence, Tuple
from xml.sax.saxutils import escape as _xml_escape

REPO_ROOT = pathlib.Path(__file__).resolve().parent.parent
DEFAULT_METRICS_PATH = REPO_ROOT / "metrics.json"
DEFAULT_ASSETS_DIR = REPO_ROOT / "assets"

FONT_STACK = "'JetBrains Mono','Cascadia Mono','Fira Code','Consolas','Courier New',monospace"

# Obsidian & Antique Brass Tactical RPG Palette (Zero Neon / Zero Rainbow)
OBSIDIAN_VOID = "#0B0F15"
OBSIDIAN_PANEL = "#111722"
OBSIDIAN_HEADER = "#0D131C"
OBSIDIAN_CARD = "#161E2C"
OBSIDIAN_INSET = "#0C1119"
STEEL_BORDER = "#263346"
STEEL_SUBTLE = "#1E293A"

BRASS_GOLD = "#D4A853"
BRASS_BRIGHT = "#E5C175"
BRASS_DEEP = "#8C6A2B"

STEEL_BLUE = "#4FA3D1"
STEEL_ICE = "#7CC0E5"
STEEL_DEEP = "#254E6B"

SAGE_EMERALD = "#3E9B74"
SAGE_DEEP = "#235C44"

PLATINUM_SILVER = "#94A3B8"
COPPER_BRONZE = "#B87D56"

TEXT_PRIMARY = "#F1F5F9"
TEXT_SECONDARY = "#CBD5E1"
TEXT_MUTED = "#8696AD"

MATURE_LANG_COLORS: Dict[str, str] = {
    "Python": STEEL_BLUE,
    "TypeScript": BRASS_GOLD,
    "JavaScript": SAGE_EMERALD,
    "C# / PowerShell": PLATINUM_SILVER,
    "MATLAB": COPPER_BRONZE,
}

FALLBACK_MATURE_ACCENTS: Tuple[str, ...] = (
    STEEL_BLUE,
    BRASS_GOLD,
    SAGE_EMERALD,
    PLATINUM_SILVER,
    COPPER_BRONZE,
)


def esc(value: Any) -> str:
    """Escape text and attribute values safely for strict XML 1.0."""
    return _xml_escape(str(value), {'"': "&quot;", "'": "&apos;"})


def fmt_int(value: int) -> str:
    """Format integer with comma separators."""
    return f"{int(value):,}"


def shared_rpg_css() -> str:
    """Return calm, restrained CSS micro-animations (zero rainbow border chasing)."""
    return """
    .txt { font-family: 'JetBrains Mono','Cascadia Mono','Fira Code','Consolas','Courier New',monospace; }
    @keyframes calmPulse {
      0%, 100% { opacity: 1; }
      50%      { opacity: 0.48; }
    }
    @keyframes lampGlow {
      0%, 100% { opacity: 0.75; }
      50%      { opacity: 1.0; }
    }
    @keyframes cursorBlink {
      0%, 49%  { opacity: 1; }
      50%, 100%{ opacity: 0; }
    }
    @keyframes steamRise {
      0%   { transform: translateY(0px); opacity: 0.72; }
      50%  { transform: translateY(-4px); opacity: 0.38; }
      100% { transform: translateY(-8px); opacity: 0.04; }
    }
    @keyframes scanSweep {
      0%   { transform: translateY(0px); opacity: 0.38; }
      50%  { transform: translateY(36px); opacity: 0.16; }
      100% { transform: translateY(0px); opacity: 0.38; }
    }
    .beacon-pulse { animation: calmPulse 3.2s ease-in-out infinite; }
    .lamp-aura { animation: lampGlow 4.4s ease-in-out infinite; }
    .star-a { animation: calmPulse 4.2s ease-in-out infinite; }
    .star-b { animation: calmPulse 3.5s ease-in-out infinite; animation-delay: -1.6s; }
    .cursor-blink { animation: cursorBlink 1.1s steps(2, end) infinite; }
    .steam-1 { animation: steamRise 3.0s ease-in-out infinite; }
    .steam-2 { animation: steamRise 3.0s ease-in-out infinite; animation-delay: -1.0s; }
    .steam-3 { animation: steamRise 3.0s ease-in-out infinite; animation-delay: -2.0s; }
    .scan-beam { animation: scanSweep 4.8s ease-in-out infinite; }
    """.strip()


def render_pixel_sprite(
    rows: Sequence[str],
    palette: Dict[str, str],
    x0: int,
    y0: int,
    scale: int = 2,
    class_map: Optional[Dict[str, str]] = None,
) -> str:
    """Compile ASCII pixel rows into horizontal run-length merged crisp `<rect>` elements."""
    rects: List[str] = []
    cmap = class_map or {}
    for r_idx, row in enumerate(rows):
        c_idx = 0
        row_len = len(row)
        while c_idx < row_len:
            ch = row[c_idx]
            if ch in (" ", ".") or ch not in palette:
                c_idx += 1
                continue
            run_end = c_idx + 1
            while run_end < row_len and row[run_end] == ch:
                run_end += 1
            px = x0 + c_idx * scale
            py = y0 + r_idx * scale
            pw = (run_end - c_idx) * scale
            fill = palette[ch]
            cls = cmap.get(ch, "")
            cls_attr = f' class="{cls}"' if cls else ""
            rects.append(
                f'<rect x="{px}" y="{py}" width="{pw}" height="{scale}" fill="{fill}"{cls_attr}/>'
            )
            c_idx = run_end
    return "\n".join(rects)


def render_rpg_chassis(width: int, height: int, panel_id: str) -> str:
    """Render Tactical RPG double-bevel Obsidian & Antique Brass pixel frame."""
    w_outer = width - 6
    h_outer = height - 6
    w_inner = width - 12
    h_inner = height - 12

    # Stepped brass corner brackets + 2x2 rivets at all 4 corners
    r = width - 4
    b = height - 4
    corners = f"""
    <!-- Top-Left Brass Filigree -->
    <rect x="3" y="3" width="18" height="2" fill="{BRASS_GOLD}"/>
    <rect x="3" y="3" width="2" height="18" fill="{BRASS_GOLD}"/>
    <rect x="5" y="5" width="4" height="4" fill="{BRASS_DEEP}"/>
    <rect x="6" y="6" width="2" height="2" fill="{BRASS_BRIGHT}"/>
    <!-- Top-Right Brass Filigree -->
    <rect x="{r - 17}" y="3" width="18" height="2" fill="{BRASS_GOLD}"/>
    <rect x="{r - 1}" y="3" width="2" height="18" fill="{BRASS_GOLD}"/>
    <rect x="{r - 5}" y="5" width="4" height="4" fill="{BRASS_DEEP}"/>
    <rect x="{r - 4}" y="6" width="2" height="2" fill="{BRASS_BRIGHT}"/>
    <!-- Bottom-Left Brass Filigree -->
    <rect x="3" y="{b - 1}" width="18" height="2" fill="{BRASS_GOLD}"/>
    <rect x="3" y="{b - 17}" width="2" height="18" fill="{BRASS_GOLD}"/>
    <rect x="5" y="{b - 5}" width="4" height="4" fill="{BRASS_DEEP}"/>
    <rect x="6" y="{b - 4}" width="2" height="2" fill="{BRASS_BRIGHT}"/>
    <!-- Bottom-Right Brass Filigree -->
    <rect x="{r - 17}" y="{b - 1}" width="18" height="2" fill="{BRASS_GOLD}"/>
    <rect x="{r - 1}" y="{b - 17}" width="2" height="18" fill="{BRASS_GOLD}"/>
    <rect x="{r - 5}" y="{b - 5}" width="4" height="4" fill="{BRASS_DEEP}"/>
    <rect x="{r - 4}" y="{b - 4}" width="2" height="2" fill="{BRASS_BRIGHT}"/>
    <!-- Center Top & Bottom Brass Rivets -->
    <rect x="{width // 2 - 8}" y="3" width="16" height="2" fill="{BRASS_DEEP}"/>
    <rect x="{width // 2 - 2}" y="3" width="4" height="2" fill="{BRASS_BRIGHT}"/>
    <rect x="{width // 2 - 8}" y="{b - 1}" width="16" height="2" fill="{BRASS_DEEP}"/>
    <rect x="{width // 2 - 2}" y="{b - 1}" width="4" height="2" fill="{BRASS_BRIGHT}"/>
    """.strip()

    return f"""
  <defs>
    <pattern id="pgrid-{panel_id}" width="16" height="16" patternUnits="userSpaceOnUse">
      <rect x="0" y="0" width="1" height="1" fill="#2A394F" fill-opacity="0.28"/>
    </pattern>
    <pattern id="scan-{panel_id}" width="8" height="4" patternUnits="userSpaceOnUse">
      <rect x="0" y="0" width="8" height="2" fill="#080B10" fill-opacity="0.18"/>
    </pattern>
  </defs>
  <rect x="0" y="0" width="{width}" height="{height}" fill="{OBSIDIAN_VOID}"/>
  <rect x="3" y="3" width="{w_outer}" height="{h_outer}" fill="{OBSIDIAN_PANEL}" stroke="{STEEL_BORDER}" stroke-width="2"/>
  <rect x="6" y="6" width="{w_inner}" height="{h_inner}" fill="url(#pgrid-{panel_id})" stroke="{STEEL_SUBTLE}" stroke-width="1"/>
  <g shape-rendering="crispEdges">
    {corners}
  </g>
""".strip()


def render_card_corner_rivets(cx: int, cy: int, cw: int, ch: int, color: str) -> str:
    """Render subtle 3x3 pixel RPG corner accents inside a card."""
    return (
        f'<rect x="{cx}" y="{cy}" width="6" height="2" fill="{color}"/>'
        f'<rect x="{cx}" y="{cy}" width="2" height="6" fill="{color}"/>'
        f'<rect x="{cx + cw - 6}" y="{cy}" width="6" height="2" fill="{color}"/>'
        f'<rect x="{cx + cw - 2}" y="{cy}" width="2" height="6" fill="{color}"/>'
        f'<rect x="{cx}" y="{cy + ch - 2}" width="6" height="2" fill="{BRASS_DEEP}"/>'
        f'<rect x="{cx + cw - 6}" y="{cy + ch - 2}" width="6" height="2" fill="{BRASS_DEEP}"/>'
    )


def normalize_metrics(raw: Dict[str, Any]) -> Dict[str, Any]:
    """Normalize `metrics.json` inputs and enforce the mature Obsidian & Brass palette."""
    username = str(raw.get("username") or "codebypython")
    display_name = str(raw.get("display_name") or "NGUYEN TRUNG KIEN")
    location = str(raw.get("location") or "DA NANG, VN // DUT")
    updated_at = str(raw.get("updated_at") or dt.date.today().isoformat())

    repos_raw = raw.get("repositories") if isinstance(raw.get("repositories"), dict) else {}
    pub_repos = int(repos_raw.get("public", raw.get("public_repos", 43)))
    priv_repos = int(repos_raw.get("private", raw.get("private_repos", 22)))
    tot_repos = int(repos_raw.get("total", raw.get("total_repos", pub_repos + priv_repos)))

    commits_raw = raw.get("commits") if isinstance(raw.get("commits"), dict) else {}
    y2025 = int(commits_raw.get("year_2025", raw.get("commits_2025", 341)))
    y2026 = int(commits_raw.get("year_2026", raw.get("commits_2026", 1017)))
    tot_25_26 = int(
        commits_raw.get("total_2025_2026", raw.get("commits_2025_2026", y2025 + y2026))
    )

    act_raw = raw.get("activity") if isinstance(raw.get("activity"), dict) else {}
    active_days = int(act_raw.get("active_days", raw.get("active_days", 352)))
    current_streak = int(act_raw.get("current_streak", raw.get("current_streak", 28)))
    longest_streak = int(act_raw.get("longest_streak", raw.get("longest_streak", 28)))
    window_days = max(1, int(act_raw.get("window_days", raw.get("window_days", 424))))
    consistency_pct = float(
        act_raw.get(
            "consistency_pct",
            round((active_days / max(window_days, 1)) * 100.0, 1),
        )
    )

    default_langs = [
        {"name": "Python", "percent": 44.5, "color": STEEL_BLUE},
        {"name": "TypeScript", "percent": 27.0, "color": BRASS_GOLD},
        {"name": "JavaScript", "percent": 14.5, "color": SAGE_EMERALD},
        {"name": "C# / PowerShell", "percent": 9.0, "color": PLATINUM_SILVER},
        {"name": "MATLAB", "percent": 5.0, "color": COPPER_BRONZE},
    ]
    raw_langs = raw.get("languages")
    langs: List[Dict[str, Any]] = []
    if isinstance(raw_langs, list) and raw_langs:
        for idx, item in enumerate(raw_langs[:5]):
            if isinstance(item, dict):
                lname = str(item.get("name", default_langs[idx]["name"]))
                # Always map to mature executive palette regardless of legacy hex in metrics.json
                mature_color = MATURE_LANG_COLORS.get(
                    lname, FALLBACK_MATURE_ACCENTS[idx % len(FALLBACK_MATURE_ACCENTS)]
                )
                langs.append(
                    {
                        "name": lname,
                        "percent": float(item.get("percent", 0.0)),
                        "color": mature_color,
                    }
                )
    elif isinstance(raw_langs, dict) and raw_langs:
        for d_item in default_langs:
            val = raw_langs.get(d_item["name"], d_item["percent"])
            langs.append(
                {"name": d_item["name"], "percent": float(val), "color": d_item["color"]}
            )
    if len(langs) < 5:
        existing_names = {item["name"] for item in langs}
        for d_item in default_langs:
            if d_item["name"] not in existing_names and len(langs) < 5:
                langs.append(dict(d_item))

    # Normalize 53-week contribution calendar (371 cells = 53 * 7)
    contrib_raw = raw.get("contributions") if isinstance(raw.get("contributions"), dict) else {}
    try:
        end_date = dt.date.fromisoformat(str(contrib_raw.get("range_end") or updated_at)[:10])
    except ValueError:
        end_date = dt.date(2026, 11, 28)

    days_since_sunday = (end_date.weekday() + 1) % 7
    current_sunday = end_date - dt.timedelta(days=days_since_sunday)
    start_sunday = current_sunday - dt.timedelta(weeks=52)

    daily_lookup: Dict[str, Tuple[int, bool]] = {}
    cal_list = contrib_raw.get("calendar")
    if isinstance(cal_list, list):
        for entry in cal_list:
            if isinstance(entry, dict) and entry.get("date"):
                d_iso = str(entry["date"])[:10]
                daily_lookup[d_iso] = (
                    max(0, int(entry.get("count", 0))),
                    bool(entry.get("future", False)),
                )
    elif isinstance(contrib_raw.get("weeks"), list):
        for week in contrib_raw["weeks"]:
            for day in week.get("contributionDays", []):
                if day.get("date"):
                    daily_lookup[str(day["date"])[:10]] = (
                        max(0, int(day.get("contributionCount", 0))),
                        False,
                    )
    elif isinstance(raw.get("daily_counts"), dict):
        for d_iso, cnt in raw["daily_counts"].items():
            daily_lookup[str(d_iso)[:10]] = (max(0, int(cnt)), False)

    grid_cells: List[Dict[str, Any]] = []
    computed_53w_total = 0
    cursor = start_sunday
    for _ in range(53 * 7):
        iso = cursor.isoformat()
        if iso in daily_lookup:
            cnt, is_future = daily_lookup[iso]
        else:
            is_future = cursor > end_date
            cnt = 0
        if not is_future:
            computed_53w_total += cnt
        grid_cells.append({"date": iso, "count": cnt, "future": is_future})
        cursor += dt.timedelta(days=1)

    total_53w = int(contrib_raw.get("total_last_53_weeks", computed_53w_total))
    range_start = str(contrib_raw.get("range_start") or start_sunday.isoformat())
    range_end = str(contrib_raw.get("range_end") or end_date.isoformat())

    return {
        "username": username,
        "display_name": display_name,
        "location": location,
        "updated_at": updated_at,
        "repositories": {"public": pub_repos, "private": priv_repos, "total": tot_repos},
        "commits": {
            "year_2025": y2025,
            "year_2026": y2026,
            "total_2025_2026": tot_25_26,
        },
        "activity": {
            "active_days": active_days,
            "current_streak": current_streak,
            "longest_streak": longest_streak,
            "window_days": window_days,
            "consistency_pct": consistency_pct,
        },
        "languages": langs,
        "contributions": {
            "range_start": range_start,
            "range_end": range_end,
            "total_last_53_weeks": total_53w,
            "calendar": grid_cells,
        },
    }


def _render_sanctum_diorama(x0: int, y0: int) -> str:
    """Render 16-bit Pixel RPG 'Architect's Sanctum' Diorama (76x60 grid @ 4px = 304x240)."""
    px_u = 4

    def p_rect(
        gx: int,
        gy: int,
        gw: int,
        gh: int,
        fill: str,
        cls: str = "",
        opacity: Optional[float] = None,
    ) -> str:
        cls_attr = f' class="{cls}"' if cls else ""
        op_attr = f' fill-opacity="{opacity}"' if opacity is not None else ""
        return (
            f'<rect x="{x0 + gx * px_u}" y="{y0 + gy * px_u}" '
            f'width="{gw * px_u}" height="{gh * px_u}" fill="{fill}"{op_attr}{cls_attr}/>'
        )

    parts: List[str] = [
        # Outer dark slate stone interior (76 x 60)
        p_rect(0, 0, 76, 60, "#090D13"),
        p_rect(1, 1, 74, 30, "#0F1622"),   # Upper study wall
        p_rect(1, 31, 74, 11, "#131C2B"),  # Wainscot architectural wood/slate Dado
        p_rect(1, 31, 74, 1, "#243246"),   # Dado rail
        # Rich Dark Walnut & Brass Inlay Desk Surface (gy=42..58)
        p_rect(1, 42, 74, 14, "#241913"),  # Walnut desktop
        p_rect(1, 42, 74, 1, "#3D2B20"),   # Top walnut bevel
        p_rect(1, 55, 74, 1, BRASS_DEEP),  # Subtle inlaid brass front molding
        p_rect(1, 56, 74, 3, "#160F0B"),   # Desk shadow apron
    ]

    # Top cornice molding with subtle antique brass studs
    parts.append(p_rect(1, 1, 74, 1, "#1D283A"))
    for sx in range(6, 72, 12):
        parts.append(p_rect(sx, 2, 2, 1, BRASS_DEEP))

    # 1. Left Arched Night Window (Da Nang Night Skyline & Calm Dragon Bridge: gx=3..23, gy=4..18)
    parts.extend(
        [
            p_rect(3, 5, 20, 14, "#253246"),   # Stone window casing
            p_rect(4, 4, 18, 1, "#253246"),    # Stepped arch crown
            p_rect(4, 6, 18, 12, "#08101C"),   # Midnight sky
            p_rect(5, 5, 16, 1, "#08101C"),
            # Warm parchment crescent moon
            p_rect(17, 7, 3, 3, BRASS_BRIGHT),
            p_rect(18, 7, 2, 2, "#08101C"),
            # Calm silver stars
            p_rect(7, 7, 1, 1, TEXT_PRIMARY, "star-a"),
            p_rect(11, 8, 1, 1, STEEL_ICE, "star-b"),
            p_rect(14, 6, 1, 1, TEXT_SECONDARY, "star-a"),
            # Da Nang skyline & Han River reflection
            p_rect(4, 14, 4, 4, "#131F33"),
            p_rect(8, 12, 4, 6, "#18263E"),
            p_rect(12, 15, 6, 3, "#101A2B"),
            p_rect(18, 13, 4, 5, "#18263E"),
            p_rect(9, 13, 1, 1, BRASS_GOLD),
            p_rect(10, 15, 1, 1, STEEL_BLUE),
            p_rect(13, 15, 4, 1, BRASS_GOLD),  # Calm golden Dragon Bridge arch
            p_rect(14, 17, 2, 1, BRASS_DEEP),  # Water shimmer
            p_rect(19, 14, 1, 1, BRASS_BRIGHT),
            # Window mullions & sill
            p_rect(13, 5, 1, 13, "#253246"),
            p_rect(4, 11, 18, 1, "#1D283A"),
            p_rect(2, 18, 22, 1, BRASS_DEEP),
        ]
    )

    # 2. Center Wall: Framed System Blueprint Schematic (gx=26..48, gy=5..16)
    parts.extend(
        [
            p_rect(26, 5, 22, 12, BRASS_DEEP),   # Antique brass frame
            p_rect(27, 6, 20, 10, "#0D1726"),    # Blueprint slate-blue paper
            # Architectural nodes & connectors inside frame
            p_rect(29, 8, 4, 2, STEEL_BLUE),
            p_rect(29, 12, 4, 2, SAGE_EMERALD),
            p_rect(33, 9, 3, 1, "#3A5472"),
            p_rect(33, 12, 3, 1, "#3A5472"),
            p_rect(36, 9, 4, 4, BRASS_GOLD),
            p_rect(37, 10, 2, 2, "#0D1726"),
            p_rect(40, 10, 3, 1, "#3A5472"),
            p_rect(43, 8, 3, 6, STEEL_ICE),
            p_rect(44, 9, 1, 4, "#0D1726"),
        ]
    )

    # 3. Right Wall: Mahogany Technical Library Bookshelf (gx=51..73, gy=4..19)
    parts.extend(
        [
            p_rect(51, 4, 22, 15, "#261A13"),    # Outer bookcase
            p_rect(52, 5, 20, 6, "#120D0A"),     # Upper shelf recess
            p_rect(52, 12, 20, 6, "#120D0A"),    # Lower shelf recess
            p_rect(51, 11, 22, 1, "#3B281D"),    # Mid shelf plank
            p_rect(51, 18, 22, 1, BRASS_DEEP),   # Brass shelf trim
            # Upper row bound volumes + brass spine bands
            p_rect(53, 6, 2, 5, "#284B63"),
            p_rect(55, 7, 2, 4, "#6B3A3A"),
            p_rect(57, 5, 3, 6, "#254E3E"),
            p_rect(58, 6, 1, 1, BRASS_GOLD),
            p_rect(60, 6, 2, 5, "#4A3B5C"),
            p_rect(63, 7, 3, 4, "#7A5828"),
            p_rect(68, 6, 3, 5, "#2C3E55"),
            p_rect(69, 7, 1, 1, BRASS_BRIGHT),
            # Lower row tomes + brass astrolabe/artifact
            p_rect(53, 13, 3, 5, "#34495E"),
            p_rect(54, 14, 1, 1, BRASS_GOLD),
            p_rect(56, 14, 2, 4, "#235C44"),
            p_rect(58, 13, 2, 5, "#6E472B"),
            p_rect(61, 13, 3, 5, "#1E354D"),
            # Small brass relic / hourglass on lower right shelf
            p_rect(67, 14, 3, 1, BRASS_GOLD),
            p_rect(68, 15, 1, 2, BRASS_BRIGHT),
            p_rect(67, 17, 3, 1, BRASS_GOLD),
        ]
    )

    # 4. Dual Calibrated Studio Monitors (Zero Gaming RGB Strips)
    # Monitor 1 (Left - Medical Vision X-Ray Analysis: gx=10..29, gy=21..41)
    parts.extend(
        [
            p_rect(18, 37, 4, 5, "#1E2836"),     # Stand column
            p_rect(15, 41, 10, 1, "#2D3B4F"),    # Stand base
            p_rect(10, 21, 20, 16, "#222E3F"),   # Matte precision bezel
            p_rect(11, 22, 18, 14, "#07101A"),   # Calibrated dark display
            p_rect(19, 36, 2, 1, BRASS_DEEP),    # Subtle brass brand mark
            # Pediatric Bone-Age Vision X-Ray + Grad-CAM readout
            p_rect(12, 23, 7, 1, STEEL_BLUE),
            p_rect(12, 25, 8, 9, "#0D1E30"),
            p_rect(14, 26, 4, 7, "#2B5B84"),
            p_rect(15, 27, 2, 5, STEEL_BLUE),
            p_rect(15, 29, 2, 2, BRASS_GOLD),    # Warm Grad-CAM attention region
            # Right side of Monitor 1: Clean MAE & Validation metrics
            p_rect(21, 24, 6, 1, PLATINUM_SILVER),
            p_rect(21, 26, 7, 2, "#132436"),
            p_rect(21, 26, 5, 2, SAGE_EMERALD),
            p_rect(21, 29, 7, 2, "#132436"),
            p_rect(21, 29, 6, 2, STEEL_BLUE),
            p_rect(21, 32, 5, 1, BRASS_GOLD),
            f'<rect x="{x0 + 12 * px_u}" y="{y0 + 25 * px_u}" width="{8 * px_u}" height="{px_u}" fill="{STEEL_ICE}" class="scan-beam"/>',
        ]
    )

    # Monitor 2 (Center - Legal RAG & Modular Backend IDE: gx=31..52, gy=20..41)
    parts.extend(
        [
            p_rect(40, 37, 4, 5, "#1E2836"),     # Stand column
            p_rect(37, 41, 10, 1, "#2D3B4F"),    # Stand base
            p_rect(31, 20, 22, 17, "#222E3F"),   # Matte precision bezel
            p_rect(32, 21, 20, 15, "#090E17"),   # IDE dark slate canvas
            p_rect(41, 36, 2, 1, BRASS_DEEP),    # Subtle brass brand mark
            # IDE header & file tree gutter
            p_rect(32, 21, 20, 2, "#121B29"),
            p_rect(33, 21, 4, 1, BRASS_GOLD),
            p_rect(38, 21, 4, 1, STEEL_BLUE),
            p_rect(32, 23, 3, 13, "#0E1522"),
            # Calm syntax lines (Steel Blue, Brass Gold, Sage Emerald, Silver)
            p_rect(36, 24, 5, 1, BRASS_GOLD),
            p_rect(42, 24, 7, 1, STEEL_BLUE),
            p_rect(37, 26, 8, 1, SAGE_EMERALD),
            p_rect(46, 26, 4, 1, TEXT_SECONDARY),
            p_rect(37, 28, 5, 1, STEEL_ICE),
            p_rect(43, 28, 6, 1, PLATINUM_SILVER),
            p_rect(36, 30, 9, 1, BRASS_GOLD),
            p_rect(37, 32, 6, 1, STEEL_BLUE),
            p_rect(44, 32, 5, 1, SAGE_EMERALD),
            p_rect(36, 34, 4, 1, PLATINUM_SILVER),
            p_rect(41, 34, 2, 1, BRASS_BRIGHT, "cursor-blink"),
        ]
    )

    # 5. Right Desk: Classic Emerald & Antique Brass Banker's Lamp + Open Chronicle Tome
    parts.extend(
        [
            # Delicate tapered warm light cone beneath shade (subtle low opacity)
            p_rect(58, 30, 8, 3, BRASS_BRIGHT, "lamp-aura", opacity=0.14),
            p_rect(57, 33, 10, 4, BRASS_GOLD, "lamp-aura", opacity=0.11),
            p_rect(56, 37, 12, 5, BRASS_GOLD, "lamp-aura", opacity=0.08),
            # Stepped Walnut & Antique Brass Lamp Base (gx=63..70, gy=40..42)
            p_rect(63, 41, 7, 1, BRASS_DEEP),
            p_rect(64, 40, 5, 1, BRASS_GOLD),
            # Slender Curved Antique Brass Neck (right-side swan neck: gx=68, gy=27..40)
            p_rect(68, 28, 1, 12, BRASS_GOLD),
            p_rect(64, 26, 5, 1, BRASS_GOLD),
            p_rect(67, 27, 2, 1, BRASS_DEEP),
            # Iconic Emerald-Glass & Brass-Trimmed Banker's Shade (gx=57..66, gy=26..29)
            p_rect(58, 26, 7, 1, SAGE_EMERALD),
            p_rect(57, 27, 9, 2, "#28614E"),
            p_rect(57, 29, 9, 1, BRASS_GOLD),     # Brass bottom rim of shade
            p_rect(59, 30, 5, 1, "#FFF3C4"),      # Warm bulb filament peek
            # Open Leather-Bound Engineering Chronicle / Codex on Desk (gx=55..70, gy=44..50)
            p_rect(55, 44, 15, 7, "#3B2419"),     # Leather book cover
            p_rect(56, 45, 6, 5, "#DFD3BC"),      # Left parchment page
            p_rect(63, 45, 6, 5, "#D5C7AD"),      # Right parchment page
            p_rect(62, 45, 1, 6, "#8C3B2B"),      # Ribbon bookmark
            p_rect(57, 46, 4, 1, "#5C4E3C"),      # Ink lines on parchment
            p_rect(57, 48, 4, 1, "#5C4E3C"),
            p_rect(64, 46, 4, 1, "#5C4E3C"),
            p_rect(64, 48, 3, 1, BRASS_DEEP),
        ]
    )

    # 6. Left Desk: Stoneware Espresso Cup + Gentle Rising Steam (gx=3..9, gy=33..43)
    parts.extend(
        [
            p_rect(5, 33, 1, 2, TEXT_SECONDARY, "steam-1"),
            p_rect(7, 32, 1, 2, PLATINUM_SILVER, "steam-2"),
            p_rect(6, 34, 1, 2, TEXT_PRIMARY, "steam-3"),
            p_rect(4, 37, 5, 5, "#2C3747"),      # Matte ceramic body
            p_rect(5, 37, 3, 1, "#6F4528"),      # Espresso crema
            p_rect(4, 39, 5, 1, BRASS_GOLD),     # Single brass band
            p_rect(9, 38, 1, 3, "#3D4B5E"),      # Cup handle
            p_rect(3, 42, 7, 1, "#18202C"),      # Slate coaster
        ]
    )

    # 7. Foreground Desk: Stitched Slate Desk Mat + Charcoal & Brass Custom Keyboard (gy=44..52)
    parts.extend(
        [
            p_rect(12, 44, 40, 9, "#101620"),    # Matte desk mat
            p_rect(12, 44, 40, 1, "#222E40"),    # Top stitched border
            p_rect(12, 52, 40, 1, "#222E40"),    # Bottom stitched border
            # Custom Anodized Charcoal & Brass 75% Mechanical Keyboard (gx=16..41, gy=45..50)
            p_rect(16, 45, 25, 6, "#1D2636"),    # CNC charcoal aluminum case
            p_rect(16, 45, 25, 1, BRASS_DEEP),   # Subtle top brass weight bar
            p_rect(17, 46, 23, 4, "#0C1119"),    # Switch plate
            # Keycaps: Calm slate/graphite alphas + single Antique Brass ESC & ENTER
            p_rect(17, 46, 2, 1, BRASS_GOLD),    # Brass ESC keycap
            p_rect(20, 46, 16, 1, "#2B384E"),    # Function row
            p_rect(37, 46, 3, 1, "#232F42"),
            p_rect(17, 47, 19, 1, "#32415A"),    # QWERTY row
            p_rect(37, 47, 3, 1, BRASS_GOLD),    # Brass ENTER keycap
            p_rect(17, 48, 22, 1, "#2B384E"),    # Home row
            p_rect(17, 49, 4, 1, "#232F42"),     # Left modifiers
            p_rect(22, 49, 11, 1, "#384963"),    # Slate spacebar
            p_rect(34, 49, 6, 1, "#232F42"),     # Right modifiers / arrows
            # Ergonomic Dark Slate Mouse (gx=45..49, gy=46..50)
            p_rect(45, 46, 4, 4, "#232F42"),
            p_rect(46, 46, 2, 1, BRASS_GOLD),    # Brass scroll wheel
        ]
    )

    return "\n    ".join(parts)


def compute_lifelong_skills(metrics: Dict[str, Any]) -> List[Tuple[str, int, int, str, int, int]]:
    """Compute honest lifelong-learning skill levels (scale 1..100) from study years + usage.

    Formula:
      LV = round(6.5 * ln(1 + years_studied) + 2.8 * ln(1 + (domain_commits + domain_days) / 30))
    Anchored so a 3rd-4th year undergraduate naturally lands around LV.12-LV.22/100,
    a 40-year veteran lands around LV.45/100, and LV.100 (~10,000 yrs) represents a
    playful reminder that software engineering mastery is a lifelong quest.
    """
    try:
        as_of = dt.date.fromisoformat(str(metrics.get("updated_at", ""))[:10])
    except ValueError:
        as_of = dt.date(2026, 11, 28)

    total_commits = max(0, int(metrics.get("commits", {}).get("total_2025_2026", 0)))
    active_days = max(0, int(metrics.get("activity", {}).get("active_days", 0)))
    lang_pct_map: Dict[str, float] = {
        str(item.get("name", "")): max(0.0, float(item.get("percent", 0.0)))
        for item in metrics.get("languages", [])
        if isinstance(item, dict)
    }

    skill_defs = [
        ("PYTHON & AI LABS", dt.date(2023, 9, 1), "Python", STEEL_BLUE, 32, 114),
        ("WEB FRONTEND (JS)", dt.date(2024, 6, 1), "JavaScript", SAGE_EMERALD, 290, 114),
        ("BACKEND API (TS)", dt.date(2025, 1, 15), "TypeScript", STEEL_BLUE, 32, 142),
        ("SCRIPTING & OPS", dt.date(2025, 6, 1), "C# / PowerShell", BRASS_GOLD, 290, 142),
    ]

    results: List[Tuple[str, int, int, str, int, int]] = []
    for label, start_date, lang_key, color, sx, sy in skill_defs:
        elapsed_days = max(90, (as_of - start_date).days)
        years_studied = elapsed_days / 365.25
        share = lang_pct_map.get(lang_key, 10.0) / 100.0
        domain_usage = (total_commits + active_days) * share
        raw_lv = 6.5 * math.log1p(years_studied) + 2.8 * math.log1p(domain_usage / 30.0)
        lv = max(1, min(99, round(raw_lv)))
        lit_pips = max(1, min(12, round((lv / 100.0) * 12)))
        results.append((label, lit_pips, lv, color, sx, sy))

    return results


def generate_hero_svg(metrics: Dict[str, Any]) -> str:
    """Render `assets/hero-pixel-rpg.svg` (880x284) with Undergrad Identity, Lifelong LV Bars & Sanctum Diorama."""
    width, height = 880, 284
    location = esc(metrics["location"])
    repos = metrics["repositories"]
    pub_cnt = int(repos.get("public", 0))
    priv_cnt = int(repos.get("private", 0))
    scene_svg = _render_sanctum_diorama(x0=556, y0=22)

    # 2x2 Pixel RPG Lifelong-Learning Competency Bars (scale / 100)
    stat_specs = compute_lifelong_skills(metrics)
    stat_svg: List[str] = []
    for label, lit_pips, score, color, sx, sy in stat_specs:
        pips: List[str] = []
        for p_idx in range(12):
            if p_idx < lit_pips - 1:
                p_fill = color
            elif p_idx == lit_pips - 1:
                p_fill = BRASS_BRIGHT if color == BRASS_GOLD else color
            else:
                p_fill = "#1B2536"
            pips.append(
                f'<rect x="{sx + p_idx * 9}" y="{sy + 6}" width="7" height="7" fill="{p_fill}"/>'
            )
        bar_w = max(2, round(120 * (score / 100.0)))
        stat_svg.append(
            f'<text x="{sx}" y="{sy + 1}" fill="{TEXT_SECONDARY}" font-size="8.6" font-weight="700" class="txt">{esc(label)}</text>'
            f'<text x="{sx + 236}" y="{sy + 1}" fill="{BRASS_GOLD}" font-size="8.4" font-weight="800" text-anchor="end" class="txt">LV.{score:02d}/100</text>'
            f'<g shape-rendering="crispEdges">{"".join(pips)}'
            f'<rect x="{sx + 114}" y="{sy + 6}" width="122" height="7" fill="#131B28" stroke="{STEEL_SUBTLE}" stroke-width="1"/>'
            f'<rect x="{sx + 115}" y="{sy + 7}" width="{bar_w}" height="5" fill="{color}"/>'
            f'</g>'
        )

    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" role="img" aria-label="Nguyen Trung Kien (@codebypython) - IT Undergraduate (DUT) Software Engineering Overview">
  <title>NGUYEN TRUNG KIEN // @CODEBYPYTHON - IT Undergraduate (DUT) // Software Engineering Track</title>
  <style>
    {shared_rpg_css()}
  </style>
  {render_rpg_chassis(width, height, "hero")}

  <!-- Left Dossier Column -->
  <g shape-rendering="crispEdges">
    <rect x="20" y="18" width="524" height="248" fill="{OBSIDIAN_CARD}" stroke="{STEEL_BORDER}" stroke-width="1"/>
    <rect x="20" y="18" width="524" height="24" fill="{OBSIDIAN_HEADER}"/>
    <rect x="20" y="42" width="524" height="1" fill="{STEEL_BORDER}"/>
    {render_card_corner_rivets(20, 18, 524, 248, BRASS_GOLD)}
    <!-- Calm Emerald Status Beacon -->
    <rect x="30" y="26" width="8" height="8" fill="{SAGE_EMERALD}" class="beacon-pulse"/>
    <rect x="32" y="28" width="4" height="4" fill="#CBEFE0"/>
    <!-- Right Header Emblem Pips (Brass / Steel / Sage) -->
    <rect x="492" y="27" width="10" height="6" fill="{BRASS_GOLD}"/>
    <rect x="506" y="27" width="10" height="6" fill="{STEEL_BLUE}"/>
    <rect x="520" y="27" width="10" height="6" fill="{SAGE_EMERALD}"/>

    <!-- Stepped Antique Brass & Steel Title Rule -->
    <rect x="28" y="92" width="496" height="2" fill="{STEEL_BORDER}"/>
    <rect x="28" y="92" width="168" height="2" fill="{BRASS_GOLD}"/>
    <rect x="200" y="91" width="6" height="4" fill="{BRASS_BRIGHT}"/>

    <!-- Character Competency Stat Well -->
    <rect x="26" y="100" width="512" height="66" fill="{OBSIDIAN_INSET}" stroke="{STEEL_SUBTLE}" stroke-width="1"/>
    <rect x="26" y="100" width="3" height="66" fill="{BRASS_GOLD}"/>
    <rect x="278" y="106" width="1" height="54" fill="{STEEL_SUBTLE}"/>

    <!-- Console Readout Box -->
    <rect x="26" y="174" width="512" height="82" fill="#090D14" stroke="{STEEL_BORDER}" stroke-width="1"/>
    <rect x="26" y="174" width="512" height="18" fill="#111826"/>
    <rect x="34" y="180" width="6" height="6" fill="{BRASS_GOLD}"/>
    <rect x="44" y="180" width="6" height="6" fill="{STEEL_BLUE}"/>
    <rect x="54" y="180" width="6" height="6" fill="{SAGE_EMERALD}"/>
    <rect x="26" y="174" width="3" height="82" fill="{STEEL_BLUE}"/>
    <!-- Calm Blinking Block Cursor -->
    <rect x="478" y="236" width="7" height="11" fill="{BRASS_BRIGHT}" class="cursor-blink"/>
  </g>

  <!-- Crisp Typography Layer -->
  <text x="46" y="34" fill="{SAGE_EMERALD}" font-size="10.2" font-weight="700" letter-spacing="0.5" class="txt">[STUDENT :: {location}]</text>
  <text x="480" y="34" fill="{TEXT_MUTED}" font-size="9.5" font-weight="700" text-anchor="end" class="txt">YEAR 3-4 // K23-DUT</text>

  <!-- Honest Student Prefix + Track -->
  <text x="28" y="59" fill="{BRASS_GOLD}" font-size="9.6" font-weight="800" letter-spacing="0.5" class="txt">IT UNDERGRADUATE (DUT) <tspan fill="{TEXT_MUTED}">// SOFTWARE ENGINEERING TRACK</tspan></text>

  <text x="30" y="83" fill="#05070B" font-size="20.5" font-weight="800" letter-spacing="0.4" class="txt">NGUYEN TRUNG KIEN // @CODEBYPYTHON</text>
  <text x="28" y="81" fill="{TEXT_PRIMARY}" font-size="20.5" font-weight="800" letter-spacing="0.4" class="txt">NGUYEN TRUNG KIEN <tspan fill="{BRASS_GOLD}">//</tspan> <tspan fill="{STEEL_BLUE}">@CODEBYPYTHON</tspan></text>

  <!-- 2x2 Lifelong-Learning Competency Bars -->
  {"".join(stat_svg)}

  <!-- Console Readout -->
  <text x="68" y="186" fill="{TEXT_MUTED}" font-size="9.2" font-weight="600" class="txt">kien@dut-k23-study:~/lifelong-learning</text>
  <text x="36" y="208" fill="{STEEL_BLUE}" font-size="9.6" font-weight="600" class="txt">$ calc_lv --scale=100 --curve=ln(years_studied)+ln(usage)</text>
  <text x="36" y="226" fill="{TEXT_SECONDARY}" font-size="9.6" class="txt"><tspan fill="{SAGE_EMERALD}" font-weight="700">[NOTE]</tspan> LV.100 ~= 10,000 YRS // LEARNING NEVER ENDS</text>
  <text x="36" y="245" fill="{BRASS_GOLD}" font-size="9.6" font-weight="600" class="txt">$ sync_hub --public={pub_cnt} --private={priv_cnt} --track=intern-fresher</text>

  <!-- Right Pixel-Art Study Desk Viewport -->
  <g shape-rendering="crispEdges">
    <rect x="554" y="20" width="308" height="244" fill="#070A10" stroke="{BRASS_DEEP}" stroke-width="2"/>
    {scene_svg}
    <rect x="556" y="22" width="304" height="240" fill="url(#scan-hero)"/>
    {render_card_corner_rivets(554, 20, 308, 244, BRASS_BRIGHT)}
  </g>
</svg>
"""


# 8x8 Pixel RPG Telemetry & Module Sprites (Obsidian, Brass, Steel, Sage)
TELEMETRY_ICONS: Dict[str, Tuple[str, ...]] = {
    "repos": (
        "..BBBB..",
        ".BBBBBB.",
        "BB..BBBB",
        "BBBBBBBB",
        "BB.CC.BB",
        "BB.CC.BB",
        ".BBBBBB.",
        "..BBBB..",
    ),
    "commits": (
        "...GG...",
        "..GGGG..",
        "..G..G..",
        "GGGGGGGG",
        "..G..G..",
        "..GGGG..",
        "...BB...",
        "...BB...",
    ),
    "streak": (
        "..BBBB..",
        ".BWWWWB.",
        "BWBBBBWB",
        ".BBBBBB.",
        "..BBBB..",
        "...BB...",
        "..CCCC..",
        ".CCCCCC.",
    ),
    "langs": (
        "CC.BB.GG",
        "CC.BB.GG",
        "........",
        "PP.KK.CC",
        "PP.KK.CC",
        "........",
        "BBBBBBBB",
        "CCCCCCCC",
    ),
}

ICON_PALETTE: Dict[str, str] = {
    "B": BRASS_GOLD,
    "H": BRASS_BRIGHT,
    "D": BRASS_DEEP,
    "C": STEEL_BLUE,
    "I": STEEL_ICE,
    "G": SAGE_EMERALD,
    "P": PLATINUM_SILVER,
    "K": COPPER_BRONZE,
    "W": TEXT_PRIMARY,
}


def generate_telemetry_svg(metrics: Dict[str, Any]) -> str:
    """Render `assets/telemetry-pixel-rpg.svg` (880x210)."""
    width, height = 880, 210
    repos = metrics["repositories"]
    commits = metrics["commits"]
    activity = metrics["activity"]
    langs = metrics["languages"]
    updated_at = esc(metrics["updated_at"])

    pub_r = repos["public"]
    priv_r = repos["private"]
    tot_r = max(1, repos["total"])
    pub_segs = max(1, min(16, round((pub_r / tot_r) * 16))) if pub_r > 0 else 0

    y26 = commits["year_2026"]
    y25 = commits["year_2025"]
    tot_c = max(1, commits["total_2025_2026"])
    y26_segs = max(1, min(16, round((y26 / tot_c) * 16))) if y26 > 0 else 0

    uptime_pct = min(100.0, max(0.0, float(activity["consistency_pct"])))
    up_segs = max(1, min(16, round((uptime_pct / 100.0) * 16)))

    def seg_bar(x0: int, y0: int, lit: int, c_lit: str, c_alt: str) -> str:
        out = []
        for idx in range(16):
            fill = c_lit if idx < lit else c_alt
            out.append(
                f'<rect x="{x0 + idx * 10}" y="{y0}" width="8" height="10" fill="{fill}"/>'
            )
        return "".join(out)

    lang_rows_svg: List[str] = []
    for idx, item in enumerate(langs[:5]):
        ry = 76 + idx * 23
        lname = esc(item["name"])
        pct = float(item["percent"])
        lcolor = esc(item["color"])
        lit_count = max(1, min(12, round((pct / 100.0) * 12))) if pct > 0 else 0
        leds = []
        for s_i in range(12):
            s_fill = lcolor if s_i < lit_count else "#1D2738"
            leds.append(
                f'<rect x="{740 + s_i * 6}" y="{ry - 7}" width="4" height="8" fill="{s_fill}"/>'
            )
        lang_rows_svg.append(
            f'<text x="638" y="{ry}" fill="{TEXT_SECONDARY}" font-size="9.5" font-weight="700" class="txt">{lname}</text>'
            f'<g shape-rendering="crispEdges">{"".join(leds)}</g>'
            f'<text x="856" y="{ry}" fill="{lcolor}" font-size="9.5" font-weight="700" text-anchor="end" class="txt">{pct:.1f}%</text>'
        )

    icon_repos = render_pixel_sprite(TELEMETRY_ICONS["repos"], ICON_PALETTE, 28, 56, 2)
    icon_commits = render_pixel_sprite(TELEMETRY_ICONS["commits"], ICON_PALETTE, 232, 56, 2)
    icon_streak = render_pixel_sprite(TELEMETRY_ICONS["streak"], ICON_PALETTE, 436, 56, 2)
    icon_langs = render_pixel_sprite(TELEMETRY_ICONS["langs"], ICON_PALETTE, 644, 54, 2)

    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" role="img" aria-label="EXP Telemetry - Live Engineering Metrics">
  <title>EXP TELEMETRY // ENGINEERING METRICS</title>
  <style>
    {shared_rpg_css()}
  </style>
  {render_rpg_chassis(width, height, "telemetry")}

  <!-- Dual-Label Top Header Strip -->
  <g shape-rendering="crispEdges">
    <rect x="16" y="14" width="848" height="24" fill="{OBSIDIAN_HEADER}" stroke="{STEEL_BORDER}" stroke-width="1"/>
    <rect x="24" y="22" width="8" height="8" fill="{BRASS_GOLD}"/>
    <rect x="36" y="24" width="4" height="4" fill="{STEEL_BLUE}"/>
  </g>
  <text x="48" y="30" fill="{BRASS_GOLD}" font-size="11.2" font-weight="800" letter-spacing="0.5" class="txt">EXP TELEMETRY <tspan fill="{TEXT_MUTED}">//</tspan> <tspan fill="{TEXT_PRIMARY}">ENGINEERING METRICS</tspan></text>
  <text x="852" y="30" fill="{TEXT_MUTED}" font-size="9.8" font-weight="700" text-anchor="end" class="txt">[VERIFIED SYNC :: {updated_at}]</text>

  <!-- Panel 1: Repositories -->
  <g shape-rendering="crispEdges">
    <rect x="16" y="46" width="196" height="148" fill="{OBSIDIAN_CARD}" stroke="{STEEL_BORDER}" stroke-width="1"/>
    <rect x="16" y="46" width="196" height="3" fill="{STEEL_BLUE}"/>
    {render_card_corner_rivets(16, 46, 196, 148, BRASS_GOLD)}
    {icon_repos}
    {seg_bar(28, 134, pub_segs, STEEL_BLUE, BRASS_DEEP)}
  </g>
  <text x="50" y="68" fill="{STEEL_BLUE}" font-size="10.2" font-weight="800" class="txt">REPOSITORY INDEX</text>
  <text x="28" y="108" fill="{TEXT_PRIMARY}" font-size="28" font-weight="800" class="txt">{fmt_int(repos['total'])}</text>
  <text x="28" y="124" fill="{TEXT_MUTED}" font-size="9.4" font-weight="700" class="txt">OWNED REPOSITORIES</text>
  <text x="28" y="164" fill="{STEEL_BLUE}" font-size="10" font-weight="700" class="txt">PUBLIC: {fmt_int(pub_r)}</text>
  <text x="28" y="180" fill="{BRASS_GOLD}" font-size="10" font-weight="700" class="txt">PRIVATE: {fmt_int(priv_r)}</text>

  <!-- Panel 2: 2025-2026 Commits -->
  <g shape-rendering="crispEdges">
    <rect x="220" y="46" width="196" height="148" fill="{OBSIDIAN_CARD}" stroke="{STEEL_BORDER}" stroke-width="1"/>
    <rect x="220" y="46" width="196" height="3" fill="{SAGE_EMERALD}"/>
    {render_card_corner_rivets(220, 46, 196, 148, BRASS_GOLD)}
    {icon_commits}
    {seg_bar(232, 134, y26_segs, SAGE_EMERALD, BRASS_GOLD)}
  </g>
  <text x="254" y="68" fill="{SAGE_EMERALD}" font-size="10.2" font-weight="800" class="txt">2025-2026 COMMITS</text>
  <text x="232" y="108" fill="{TEXT_PRIMARY}" font-size="28" font-weight="800" class="txt">{fmt_int(commits['total_2025_2026'])}</text>
  <text x="232" y="124" fill="{TEXT_MUTED}" font-size="9.4" font-weight="700" class="txt">VERIFIED CONTRIBUTIONS</text>
  <text x="232" y="164" fill="{SAGE_EMERALD}" font-size="10" font-weight="700" class="txt">2026 TOTAL: {fmt_int(y26)}</text>
  <text x="232" y="180" fill="{BRASS_GOLD}" font-size="10" font-weight="700" class="txt">2025 TOTAL: {fmt_int(y25)}</text>

  <!-- Panel 3: Active Days & Streak -->
  <g shape-rendering="crispEdges">
    <rect x="424" y="46" width="196" height="148" fill="{OBSIDIAN_CARD}" stroke="{STEEL_BORDER}" stroke-width="1"/>
    <rect x="424" y="46" width="196" height="3" fill="{BRASS_GOLD}"/>
    {render_card_corner_rivets(424, 46, 196, 148, BRASS_GOLD)}
    {icon_streak}
    {seg_bar(436, 134, up_segs, BRASS_GOLD, "#1D2738")}
  </g>
  <text x="458" y="68" fill="{BRASS_GOLD}" font-size="10.2" font-weight="800" class="txt">CADENCE &amp; STREAK</text>
  <text x="436" y="108" fill="{TEXT_PRIMARY}" font-size="28" font-weight="800" class="txt">{fmt_int(activity['active_days'])}D</text>
  <text x="436" y="124" fill="{TEXT_MUTED}" font-size="9.4" font-weight="700" class="txt">CONSISTENCY :: {uptime_pct:.1f}%</text>
  <text x="436" y="164" fill="{BRASS_BRIGHT}" font-size="10" font-weight="700" class="txt">CURRENT STREAK: {activity['current_streak']}D</text>
  <text x="436" y="180" fill="{STEEL_BLUE}" font-size="10" font-weight="700" class="txt">LONGEST STREAK: {activity['longest_streak']}D</text>

  <!-- Panel 4: Language Distribution -->
  <g shape-rendering="crispEdges">
    <rect x="628" y="46" width="236" height="148" fill="{OBSIDIAN_CARD}" stroke="{STEEL_BORDER}" stroke-width="1"/>
    <rect x="628" y="46" width="236" height="3" fill="{PLATINUM_SILVER}"/>
    {render_card_corner_rivets(628, 46, 236, 148, BRASS_GOLD)}
    {icon_langs}
  </g>
  <text x="666" y="64" fill="{TEXT_PRIMARY}" font-size="10.2" font-weight="800" class="txt">LANGUAGE DISTRIBUTION</text>
  {"".join(lang_rows_svg)}
</svg>
"""


QUEST_SPRITES: Dict[str, Tuple[str, ...]] = {
    "scales": (
        "....BB....",
        ".BBBBBBBB.",
        "..B.BB.B..",
        ".CCCBBCCC.",
        "C...BB...C",
        "CCC.BB.CCC",
        "....BB....",
        "...BBBB...",
        "..BBBBBB..",
        ".DDDDDDDD.",
    ),
    "xray": (
        "CC......CC",
        "C.GGGGGG.C",
        "..G.GG.G..",
        "..GGGGGG..",
        "..GGBBGG..",
        "..GGGGGG..",
        "...GGGG...",
        "...G..G...",
        "C..G..G..C",
        "CC......CC",
    ),
    "agent": (
        "...BBBB...",
        ".BBDDDDBB.",
        "BB.CCCC.BB",
        "B..CWWC..B",
        "BB.CCCC.BB",
        ".BBDDDDBB.",
        "...BBBB...",
        ".CC.BB.CC.",
        "CC..BB..CC",
        "....HH....",
    ),
    "shield": (
        ".DDDDDDDD.",
        "DBBBBBBBBD",
        "DB.GGGG.BD",
        "DB.GGGG.BD",
        "DB.BBBB.BD",
        ".DB.BB.BD.",
        "..DB..BD..",
        "...DBBD...",
        "....DD....",
        "..........",
    ),
    "jwt": (
        "..CCCCCC..",
        ".CC....CC.",
        ".CC.BB.CC.",
        "..CCCCCC..",
        "....CC....",
        "....CCCC..",
        "....CC....",
        "....CCCCC.",
        "....CC....",
        "...BBBB...",
    ),
    "corpus": (
        ".BBBBBBBB.",
        "BWWWWWWWWB",
        "BWCCCCCCWB",
        "BWWWWWWWWB",
        ".BBBBBBBB.",
        ".DDDDDDDD.",
        "DWWWWWWWWD",
        "DWGGGGGGWD",
        ".DDDDDDDD.",
        "..BBBBBB..",
    ),
}


def generate_featured_quests_svg(metrics: Dict[str, Any]) -> str:
    """Render `assets/featured-quests-pixel-rpg.svg` (880x368) with Honest Student Project Cards."""
    _ = metrics
    width, height = 880, 368

    quests = [
        {
            "title": "vietlaw-edtech-enterprise",
            "badge": "[FULL-STACK PROJECT]",
            "accent": BRASS_GOLD,
            "tag_color": BRASS_BRIGHT,
            "sprite": "scales",
            "line1": "Legal EdTech Web App (NestJS + React)",
            "line2": "Accessible WCAG 2.1 AA UI & CI Checks",
            "tags": ["NESTJS", "REACT", "TYPESCRIPT"],
        },
        {
            "title": "public-infra-system-danang",
            "badge": "[FULL-STACK PROJECT]",
            "accent": STEEL_BLUE,
            "tag_color": STEEL_ICE,
            "sprite": "shield",
            "line1": "Da Nang Public Infrastructure System",
            "line2": "Web Platform + Python AI Service Module",
            "tags": ["PYTHON", "AI-SERVICE", "DOCKER"],
        },
        {
            "title": "NestJS-tutorial-clone-medium",
            "badge": "[BACKEND LAB]",
            "accent": SAGE_EMERALD,
            "tag_color": SAGE_EMERALD,
            "sprite": "jwt",
            "line1": "Modular Stateless JWT & TypeORM API",
            "line2": "Clean Subsystem Boundaries & E2E Tests",
            "tags": ["NESTJS", "TYPEORM", "JWT-E2E"],
        },
        {
            "title": "secondhand-marketplace",
            "badge": "[FULL-STACK PROJECT]",
            "accent": STEEL_BLUE,
            "tag_color": STEEL_ICE,
            "sprite": "corpus",
            "line1": "Secondhand E-Commerce Web Application",
            "line2": "Product Listing, Search & User Flows",
            "tags": ["TYPESCRIPT", "WEB-APP", "REST"],
        },
        {
            "title": "PBL_LeafMed",
            "badge": "[COURSE PBL]",
            "accent": SAGE_EMERALD,
            "tag_color": SAGE_EMERALD,
            "sprite": "xray",
            "line1": "Plant Leaf Disease Recognition App",
            "line2": "University Project-Based Learning (PBL)",
            "tags": ["JAVASCRIPT", "VISION-PBL", "WEB"],
        },
        {
            "title": "sungrid & Nihongo-renshuu",
            "badge": "[WEB & STUDY APPS]",
            "accent": BRASS_GOLD,
            "tag_color": BRASS_BRIGHT,
            "sprite": "agent",
            "line1": "Interactive Vite Grid & JLPT N3 App",
            "line2": "Frontend Practice & Spaced Repetition",
            "tags": ["TYPESCRIPT", "PYTHON", "VITE"],
        },
    ]

    cards_svg: List[str] = []
    col_xs = (16, 303, 590)
    row_ys = (48, 206)
    card_w, card_h = 274, 148

    for idx, q in enumerate(quests):
        cx = col_xs[idx % 3]
        cy = row_ys[idx // 3]
        accent = q["accent"]
        tag_c = q["tag_color"]
        sprite_svg = render_pixel_sprite(
            QUEST_SPRITES[q["sprite"]], ICON_PALETTE, cx + 12, cy + 11, 2
        )

        tag_elems: List[str] = []
        tx = cx + 12
        for t_label in q["tags"]:
            tw = len(t_label) * 6 + 12
            tag_elems.append(
                f'<rect x="{tx}" y="{cy + 118}" width="{tw}" height="18" fill="{OBSIDIAN_INSET}" stroke="{STEEL_BORDER}" stroke-width="1"/>'
                f'<text x="{tx + 6}" y="{cy + 130}" fill="{tag_c}" font-size="8.6" font-weight="700" class="txt">{esc(t_label)}</text>'
            )
            tx += tw + 6

        badge_text = q["badge"]
        b_w = round(len(badge_text) * 5.4) + 12
        bx = cx + card_w - b_w - 10
        q_title_size = "11.0" if len(q["title"]) > 22 else "12.0"

        cards_svg.append(
            f"""
  <g>
    <g shape-rendering="crispEdges">
      <rect x="{cx}" y="{cy}" width="{card_w}" height="{card_h}" fill="{OBSIDIAN_CARD}" stroke="{STEEL_BORDER}" stroke-width="1"/>
      <rect x="{cx}" y="{cy}" width="{card_w}" height="3" fill="{accent}"/>
      {render_card_corner_rivets(cx, cy, card_w, card_h, accent)}
      <rect x="{bx}" y="{cy + 11}" width="{b_w}" height="17" fill="{OBSIDIAN_INSET}" stroke="{accent}" stroke-width="1"/>
      {sprite_svg}
    </g>
    <text x="{bx + b_w // 2}" y="{cy + 23}" fill="{accent}" font-size="8.4" font-weight="800" text-anchor="middle" class="txt">{esc(badge_text)}</text>
    <text x="{cx + 12}" y="{cy + 50}" fill="{TEXT_PRIMARY}" font-size="{q_title_size}" font-weight="800" class="txt">{esc(q['title'])}</text>
    <text x="{cx + 12}" y="{cy + 74}" fill="{TEXT_SECONDARY}" font-size="9.9" font-weight="600" class="txt">{esc(q['line1'])}</text>
    <text x="{cx + 12}" y="{cy + 93}" fill="{TEXT_MUTED}" font-size="9.5" class="txt">{esc(q['line2'])}</text>
    {"".join(tag_elems)}
  </g>"""
        )

    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" role="img" aria-label="Project Log - Public Repositories">
  <title>PROJECT LOG // PUBLIC REPOSITORIES</title>
  <style>
    {shared_rpg_css()}
  </style>
  {render_rpg_chassis(width, height, "quests")}

  <!-- Dual-Label Header Strip -->
  <g shape-rendering="crispEdges">
    <rect x="16" y="14" width="848" height="24" fill="{OBSIDIAN_HEADER}" stroke="{STEEL_BORDER}" stroke-width="1"/>
    <rect x="24" y="22" width="8" height="8" fill="{BRASS_GOLD}"/>
    <rect x="36" y="24" width="4" height="4" fill="{SAGE_EMERALD}"/>
  </g>
  <text x="48" y="30" fill="{BRASS_GOLD}" font-size="11.2" font-weight="800" letter-spacing="0.5" class="txt">PROJECT LOG <tspan fill="{TEXT_MUTED}">//</tspan> <tspan fill="{TEXT_PRIMARY}">PUBLIC REPOSITORIES</tspan></text>
  <text x="852" y="30" fill="{BRASS_GOLD}" font-size="9.8" font-weight="700" text-anchor="end" class="txt">[FULL-STACK // BACKEND LAB // PBL]</text>
  {"".join(cards_svg)}
</svg>
"""


CHIP_SPRITES: Dict[str, Tuple[str, ...]] = {
    "pytorch": (
        "...BB...",
        "..BBBB..",
        ".BB..BB.",
        "BB.HH.BB",
        "BB.HH.BB",
        ".BBBBBB.",
        "..BBBB..",
        "........",
    ),
    "fastapi": (
        "....GG..",
        "...GGG..",
        "..GGGG..",
        ".GGGGGGG",
        "GGGGGG..",
        "...GGG..",
        "..GG....",
        "........",
    ),
    "nestjs": (
        "..KKKK..",
        ".KKKKKK.",
        "KK.BB.KK",
        "KK.BB.KK",
        "KK.HH.KK",
        ".KKKKKK.",
        "..KKKK..",
        "........",
    ),
    "ts": (
        "CCCCCCCC",
        "CCCCCCCC",
        "CCWWWWCC",
        "...WW...",
        "...WW...",
        "...WW...",
        "CCCCCCCC",
        "........",
    ),
    "react": (
        "..CCCC..",
        ".C....C.",
        "C..BB..C",
        "C..BB..C",
        ".C....C.",
        "..CCCC..",
        "........",
        "........",
    ),
    "db": (
        ".BBBBBB.",
        "BBBBBBBB",
        "BB.CC.BB",
        "BBBBBBBB",
        "BB.GG.BB",
        "BBBBBBBB",
        ".BBBBBB.",
        "........",
    ),
    "docker": (
        "..PP.PP.",
        ".PPPPPP.",
        "CCCCCCCC",
        "CCCCCCCC",
        ".CCCCCC.",
        "..CCCC..",
        "........",
        "........",
    ),
    "ps": (
        "GGGGGGGG",
        "G......G",
        "G.BB...G",
        "G..BB..G",
        "G.BB.GGG",
        "G......G",
        "GGGGGGGG",
        "........",
    ),
}


def generate_tech_arsenal_svg(metrics: Dict[str, Any]) -> str:
    """Render `assets/tech-arsenal-pixel-rpg.svg` (880x210) Equipped Core Tech Stack."""
    _ = metrics
    width, height = 880, 210

    modules = [
        ("SLOT.01", "PyTorch", "DEEP LEARNING & XAI", BRASS_GOLD, "pytorch"),
        ("SLOT.02", "FastAPI", "ASYNC PYTHON BACKEND", SAGE_EMERALD, "fastapi"),
        ("SLOT.03", "NestJS", "MODULAR ENTERPRISE API", COPPER_BRONZE, "nestjs"),
        ("SLOT.04", "TypeScript", "STRICT STATIC TYPING", STEEL_BLUE, "ts"),
        ("SLOT.05", "React / Next.js", "WCAG 2.1 WEB INTERFACES", STEEL_BLUE, "react"),
        ("SLOT.06", "SQLite FTS5 / PostgreSQL", "HYBRID SEARCH & RDBMS", BRASS_GOLD, "db"),
        ("SLOT.07", "Docker / GitHub Actions", "CONTAINERS & CI/CD PIPELINES", PLATINUM_SILVER, "docker"),
        ("SLOT.08", "PowerShell / C#", "WINDOWS & DEVOPS AUTOMATION", SAGE_EMERALD, "ps"),
    ]

    xs = (16, 230, 444, 658)
    chip_w, chip_h = 206, 62
    chips_svg: List[str] = []

    for idx, (slot_id, title, subtitle, accent, sp_key) in enumerate(modules):
        cx = xs[idx % 4]
        cy = 44 if idx < 4 else 132
        pin_y = cy + chip_h if idx < 4 else cy - 5

        pins = [
            f'<rect x="{cx + 18 + p * 16}" y="{pin_y}" width="8" height="5" fill="{BRASS_DEEP}"/>'
            for p in range(11)
        ]
        sprite = render_pixel_sprite(CHIP_SPRITES[sp_key], ICON_PALETTE, cx + 10, cy + 20, 2)
        title_size = "11" if len(title) <= 18 else "9.5"

        chips_svg.append(
            f"""
  <g>
    <g shape-rendering="crispEdges">
      {"".join(pins)}
      <rect x="{cx}" y="{cy}" width="{chip_w}" height="{chip_h}" fill="{OBSIDIAN_CARD}" stroke="{STEEL_BORDER}" stroke-width="1"/>
      <rect x="{cx}" y="{cy}" width="3" height="{chip_h}" fill="{accent}"/>
      <rect x="{cx + chip_w - 10}" y="{cy + 6}" width="4" height="4" fill="{accent}"/>
      {sprite}
    </g>
    <text x="{cx + 32}" y="{cy + 16}" fill="{accent}" font-size="8.6" font-weight="800" class="txt">{esc(slot_id)}</text>
    <text x="{cx + 32}" y="{cy + 34}" fill="{TEXT_PRIMARY}" font-size="{title_size}" font-weight="800" class="txt">{esc(title)}</text>
    <text x="{cx + 32}" y="{cy + 50}" fill="{TEXT_MUTED}" font-size="8.3" font-weight="700" class="txt">{esc(subtitle)}</text>
  </g>"""
        )

    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" role="img" aria-label="Equipped Arsenal - Core Tech Stack">
  <title>EQUIPPED ARSENAL // CORE TECH STACK</title>
  <style>
    {shared_rpg_css()}
  </style>
  {render_rpg_chassis(width, height, "arsenal")}

  <!-- Dual-Label Header Strip -->
  <g shape-rendering="crispEdges">
    <rect x="16" y="14" width="848" height="22" fill="{OBSIDIAN_HEADER}" stroke="{STEEL_BORDER}" stroke-width="1"/>
    <rect x="24" y="21" width="8" height="8" fill="{BRASS_GOLD}"/>
  </g>
  <text x="40" y="29" fill="{BRASS_GOLD}" font-size="11.2" font-weight="800" letter-spacing="0.5" class="txt">TECH STACK <tspan fill="{TEXT_MUTED}">//</tspan> <tspan fill="{TEXT_PRIMARY}">TOOLS IN PRACTICE</tspan></text>
  <text x="852" y="29" fill="{SAGE_EMERALD}" font-size="9.6" font-weight="700" text-anchor="end" class="txt">[COURSEWORK &amp; LAB STACK]</text>

  <!-- Calm Brass & Steel Architecture Bus Conduit -->
  <g shape-rendering="crispEdges">
    <rect x="16" y="114" width="848" height="10" fill="{OBSIDIAN_INSET}" stroke="{STEEL_SUBTLE}" stroke-width="1"/>
    <rect x="24" y="118" width="832" height="2" fill="#223044"/>
    <rect x="0" y="117" width="48" height="4" fill="{BRASS_GOLD}" fill-opacity="0.78">
      <animate attributeName="x" from="-48" to="880" dur="6.0s" repeatCount="indefinite"/>
    </rect>
    <rect x="0" y="118" width="36" height="2" fill="{STEEL_BLUE}" fill-opacity="0.72">
      <animate attributeName="x" from="880" to="-36" dur="7.5s" repeatCount="indefinite"/>
    </rect>
  </g>

  {"".join(chips_svg)}
</svg>
"""


MONTH_ABBR = ("", "JAN", "FEB", "MAR", "APR", "MAY", "JUN", "JUL", "AUG", "SEP", "OCT", "NOV", "DEC")


def _level_color(count: int, is_future: bool) -> Tuple[str, str]:
    """Map daily commit count `0..5+` to calm Obsidian -> Sage Emerald -> Antique Brass Gold."""
    if is_future:
        return ("#0D121B", "#141C29")
    if count <= 0:
        return ("#121924", "#1C2636")
    if count == 1:
        return ("#1B3B32", "#265246")
    if count == 2:
        return ("#28614E", "#367E66")
    if count == 3:
        return (SAGE_EMERALD, "#55B38B")
    if count == 4:
        return ("#B3873B", BRASS_GOLD)
    return (BRASS_GOLD, BRASS_BRIGHT)


def generate_contrib_chronicle_svg(metrics: Dict[str, Any]) -> str:
    """Render `assets/contrib-chronicle-pixel-rpg.svg` (880x200) 53-Week Chronicle Heatmap."""
    width, height = 880, 200
    contrib = metrics["contributions"]
    cells: List[Dict[str, Any]] = contrib["calendar"]
    total_53w = contrib["total_last_53_weeks"]
    r_start = esc(contrib["range_start"])
    r_end = esc(contrib["range_end"])

    grid_x0 = 60
    grid_y0 = 56
    cell_s = 11
    pitch = 14

    cell_rects: List[str] = []
    month_labels: List[str] = []
    active_coords: List[Tuple[int, int]] = []
    last_month = -1
    last_label_col = -4

    for idx, cell in enumerate(cells[: 53 * 7]):
        col = idx // 7
        row = idx % 7
        cx = grid_x0 + col * pitch
        cy = grid_y0 + row * pitch
        cnt = int(cell.get("count", 0))
        is_future = bool(cell.get("future", False))

        if row == 0:
            try:
                d_obj = dt.date.fromisoformat(str(cell["date"])[:10])
                if d_obj.month != last_month:
                    last_month = d_obj.month
                    if col - last_label_col >= 3:
                        month_labels.append(
                            f'<text x="{cx}" y="49" fill="{TEXT_MUTED}" font-size="9" font-weight="700" class="txt">{MONTH_ABBR[d_obj.month]}</text>'
                        )
                        last_label_col = col
            except ValueError:
                pass

        fill, border = _level_color(cnt, is_future)
        cell_rects.append(
            f'<rect x="{cx}" y="{cy}" width="{cell_s}" height="{cell_s}" fill="{fill}" stroke="{border}" stroke-width="1"/>'
        )
        if not is_future and cnt >= 5:
            cell_rects.append(
                f'<rect x="{cx + 4}" y="{cy + 4}" width="3" height="3" fill="#FFF6DC"/>'
            )
        if not is_future and cnt >= 1:
            active_coords.append((cx, cy))

    if not active_coords:
        active_coords = [(grid_x0 + c * pitch, grid_y0 + (c % 7) * pitch) for c in range(0, 53, 3)]

    if len(active_coords) > 24:
        step = (len(active_coords) - 1) / 23.0
        sampled = [active_coords[round(i * step)] for i in range(24)]
    else:
        sampled = list(active_coords)

    path_cmds = [f"M {sampled[0][0]} {sampled[0][1]}"] + [
        f"L {pt[0]} {pt[1]}" for pt in sampled[1:]
    ]
    motion_path = " ".join(path_cmds)

    legend_elems: List[str] = []
    for lvl in range(6):
        lx = 724 + lvl * 15
        l_fill, l_border = _level_color(lvl, False)
        legend_elems.append(
            f'<rect x="{lx}" y="169" width="11" height="11" fill="{l_fill}" stroke="{l_border}" stroke-width="1"/>'
        )

    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" role="img" aria-label="Campaign Chronicle - 53-Week Contribution Activity">
  <title>CAMPAIGN CHRONICLE // 53-WEEK CONTRIBUTION ACTIVITY</title>
  <style>
    {shared_rpg_css()}
  </style>
  {render_rpg_chassis(width, height, "contrib")}

  <!-- Dual-Label Header Strip -->
  <g shape-rendering="crispEdges">
    <rect x="16" y="12" width="848" height="22" fill="{OBSIDIAN_HEADER}" stroke="{STEEL_BORDER}" stroke-width="1"/>
    <rect x="24" y="19" width="8" height="8" fill="{SAGE_EMERALD}"/>
  </g>
  <text x="40" y="27" fill="{BRASS_GOLD}" font-size="11" font-weight="800" letter-spacing="0.5" class="txt">CAMPAIGN CHRONICLE <tspan fill="{TEXT_MUTED}">//</tspan> <tspan fill="{TEXT_PRIMARY}">53-WEEK CONTRIBUTION ACTIVITY</tspan></text>
  <text x="852" y="27" fill="{STEEL_BLUE}" font-size="9.6" font-weight="700" text-anchor="end" class="txt">{fmt_int(total_53w)} COMMITS [{r_start} .. {r_end}]</text>

  <!-- Month & Day Axis Labels -->
  {"".join(month_labels)}
  <text x="20" y="79" fill="{TEXT_MUTED}" font-size="8.8" font-weight="700" class="txt">MON</text>
  <text x="20" y="107" fill="{TEXT_MUTED}" font-size="8.8" font-weight="700" class="txt">WED</text>
  <text x="20" y="135" fill="{TEXT_MUTED}" font-size="8.8" font-weight="700" class="txt">FRI</text>

  <!-- 53 x 7 Crisp Pixel Calendar Cells -->
  <g shape-rendering="crispEdges">
    {"".join(cell_rects)}

    <!-- Calm Antique Brass Tactical Reticle -->
    <g>
      <rect x="-2" y="-2" width="15" height="15" fill="none" stroke="{BRASS_BRIGHT}" stroke-width="2"/>
      <rect x="-3" y="-3" width="3" height="3" fill="{BRASS_GOLD}"/>
      <rect x="11" y="-3" width="3" height="3" fill="{BRASS_GOLD}"/>
      <rect x="-3" y="11" width="3" height="3" fill="{BRASS_GOLD}"/>
      <rect x="11" y="11" width="3" height="3" fill="{BRASS_GOLD}"/>
      <animateMotion dur="16s" repeatCount="indefinite" calcMode="discrete" path="{motion_path}"/>
    </g>
  </g>

  <!-- Footer Legend Bar -->
  <g shape-rendering="crispEdges">
    <rect x="16" y="164" width="848" height="22" fill="{OBSIDIAN_HEADER}" stroke="{STEEL_BORDER}" stroke-width="1"/>
    <rect x="26" y="172" width="6" height="6" fill="{BRASS_GOLD}" class="beacon-pulse"/>
    {"".join(legend_elems)}
  </g>
  <text x="38" y="179" fill="{TEXT_SECONDARY}" font-size="9.4" font-weight="700" class="txt">TACTICAL CURSOR :: VERIFIED ACTIVE ENGINEERING DAYS</text>
  <text x="688" y="179" fill="{TEXT_MUTED}" font-size="9.2" font-weight="700" class="txt">LESS</text>
  <text x="818" y="179" fill="{BRASS_GOLD}" font-size="9.2" font-weight="700" class="txt">5+ MAX</text>
</svg>
"""


def generate_rpg_divider_svg() -> str:
    """Render `assets/rpg-divider.svg` (880x18) Ornamental Obsidian & Antique Brass Filigree Divider."""
    width, height = 880, 18
    studs: List[str] = []
    for sx in range(44, 404, 60):
        studs.append(f'<rect x="{sx}" y="8" width="6" height="2" fill="{BRASS_DEEP}"/>')
    for sx in range(476, width - 38, 60):
        studs.append(f'<rect x="{sx}" y="8" width="6" height="2" fill="{BRASS_DEEP}"/>')

    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" role="presentation" aria-hidden="true">
  <g shape-rendering="crispEdges">
    <rect x="0" y="0" width="{width}" height="{height}" fill="{OBSIDIAN_VOID}"/>
    <rect x="12" y="8" width="406" height="2" fill="{STEEL_BORDER}"/>
    <rect x="462" y="8" width="406" height="2" fill="{STEEL_BORDER}"/>
    <rect x="12" y="7" width="8" height="4" fill="{BRASS_DEEP}"/>
    <rect x="{width - 20}" y="7" width="8" height="4" fill="{BRASS_DEEP}"/>
    {"".join(studs)}
    <!-- Center Stepped Antique Brass Crest -->
    <rect x="424" y="7" width="6" height="4" fill="{BRASS_DEEP}"/>
    <rect x="432" y="5" width="16" height="8" fill="{OBSIDIAN_CARD}" stroke="{BRASS_GOLD}" stroke-width="1"/>
    <rect x="438" y="7" width="4" height="4" fill="{BRASS_BRIGHT}"/>
    <rect x="450" y="7" width="6" height="4" fill="{BRASS_DEEP}"/>
  </g>
</svg>
"""


def generate_all_assets(metrics_path: pathlib.Path, out_dir: pathlib.Path) -> List[pathlib.Path]:
    """Read `metrics.json` and write all 6 deterministic Pixel RPG SVG files."""
    raw_data = json.loads(metrics_path.read_text(encoding="utf-8"))
    metrics = normalize_metrics(raw_data)
    out_dir.mkdir(parents=True, exist_ok=True)

    outputs: List[Tuple[str, str]] = [
        ("hero-pixel-rpg.svg", generate_hero_svg(metrics)),
        ("telemetry-pixel-rpg.svg", generate_telemetry_svg(metrics)),
        ("featured-quests-pixel-rpg.svg", generate_featured_quests_svg(metrics)),
        ("tech-arsenal-pixel-rpg.svg", generate_tech_arsenal_svg(metrics)),
        ("contrib-chronicle-pixel-rpg.svg", generate_contrib_chronicle_svg(metrics)),
        ("rpg-divider.svg", generate_rpg_divider_svg()),
    ]

    written: List[pathlib.Path] = []
    for filename, svg_text in outputs:
        dest = out_dir / filename
        dest.write_text(svg_text.strip() + "\n", encoding="utf-8")
        written.append(dest)
    return written


def parse_args(argv: Optional[List[str]] = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Generate 6 deterministic Mature Pixel RPG SVG panels from metrics.json."
    )
    parser.add_argument(
        "metrics_positional",
        nargs="?",
        default=None,
        help="Optional positional path to metrics.json.",
    )
    parser.add_argument(
        "-m",
        "--metrics",
        type=pathlib.Path,
        default=None,
        help="Path to input metrics.json (default: <repo>/metrics.json).",
    )
    parser.add_argument(
        "-o",
        "--out-dir",
        type=pathlib.Path,
        default=DEFAULT_ASSETS_DIR,
        help="Output directory for generated SVGs (default: <repo>/assets).",
    )
    return parser.parse_args(argv)


def main(argv: Optional[List[str]] = None) -> int:
    args = parse_args(argv)
    metrics_path = (
        args.metrics
        or (pathlib.Path(args.metrics_positional) if args.metrics_positional else None)
        or DEFAULT_METRICS_PATH
    )
    if not metrics_path.exists():
        print(f"[FAIL] Metrics file not found: {metrics_path}", file=sys.stderr)
        return 1

    written = generate_all_assets(metrics_path=metrics_path, out_dir=args.out_dir)
    print(f"[OK] Generated {len(written)} Mature Pixel RPG SVG assets from {metrics_path.name}:")
    for p in written:
        print(
            f"  - {p.relative_to(REPO_ROOT) if p.is_relative_to(REPO_ROOT) else p} ({p.stat().st_size:,} bytes)"
        )
    return 0


if __name__ == "__main__":
    sys.exit(main())
