"""Deterministic Pixel RGB Cyber-Arcade SVG Generator for @codebypython.

Reads `metrics.json` and renders 6 self-contained, zero-emoji, XML-valid
pixel-art `<svg>` HUD panels into `assets/`:
  1. `hero-pixel-rgb.svg`      (880x270)
  2. `telemetry-rgb.svg`       (880x210)
  3. `featured-quests-rgb.svg` (880x360)
  4. `tech-arsenal-rgb.svg`    (880x210)
  5. `contrib-arcade-rgb.svg`  (880x200)
  6. `rgb-divider.svg`         (880x16)
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import pathlib
import sys
from typing import Any, Dict, List, Optional, Sequence, Tuple
from xml.sax.saxutils import escape as _xml_escape

REPO_ROOT = pathlib.Path(__file__).resolve().parent.parent
DEFAULT_METRICS_PATH = REPO_ROOT / "metrics.json"
DEFAULT_ASSETS_DIR = REPO_ROOT / "assets"

FONT_STACK = "'JetBrains Mono','Cascadia Mono','Fira Code','Consolas','Courier New',monospace"

RGB_SPECTRUM: Tuple[str, ...] = (
    "#FF2A85",  # Neon Magenta
    "#FF8A00",  # Arcade Amber
    "#FFE600",  # Cyber Gold
    "#00F59B",  # Matrix Emerald
    "#00D2FF",  # Electric Cyan
    "#8B5CF6",  # Hyper Violet
)

OBSIDIAN_VOID = "#0B0D14"
OBSIDIAN_PANEL = "#121624"
OBSIDIAN_CARD = "#161B2E"
OBSIDIAN_ELEVATED = "#1C233B"
OBSIDIAN_BORDER = "#26304D"
TEXT_PRIMARY = "#F8FAFC"
TEXT_SECONDARY = "#CBD5E1"
TEXT_MUTED = "#8A99B8"


def esc(value: Any) -> str:
    """Escape text and attribute values safely for strict XML 1.0."""
    return _xml_escape(str(value), {'"': "&quot;", "'": "&apos;"})


def fmt_int(value: int) -> str:
    """Format integer with comma separators."""
    return f"{int(value):,}"


def shared_rgb_css() -> str:
    """Return XML-safe CSS keyframes for RGB spectrum border chase and HUD animations."""
    return """
    .txt { font-family: 'JetBrains Mono','Cascadia Mono','Fira Code','Consolas','Courier New',monospace; }
    @keyframes rgbStroke {
      0%   { stroke: #FF2A85; }
      16%  { stroke: #FF8A00; }
      33%  { stroke: #FFE600; }
      50%  { stroke: #00F59B; }
      66%  { stroke: #00D2FF; }
      83%  { stroke: #8B5CF6; }
      100% { stroke: #FF2A85; }
    }
    @keyframes rgbFill {
      0%   { fill: #FF2A85; }
      16%  { fill: #FF8A00; }
      33%  { fill: #FFE600; }
      50%  { fill: #00F59B; }
      66%  { fill: #00D2FF; }
      83%  { fill: #8B5CF6; }
      100% { fill: #FF2A85; }
    }
    @keyframes borderDash {
      0%   { stroke-dashoffset: 0; }
      100% { stroke-dashoffset: -120; }
    }
    @keyframes pulseGlow {
      0%, 100% { opacity: 1; }
      50%      { opacity: 0.35; }
    }
    @keyframes cursorBlink {
      0%, 49%  { opacity: 1; }
      50%, 100%{ opacity: 0; }
    }
    @keyframes steamRise {
      0%   { transform: translateY(0px); opacity: 0.85; }
      50%  { transform: translateY(-4px); opacity: 0.45; }
      100% { transform: translateY(-8px); opacity: 0.05; }
    }
    @keyframes botBlink {
      0%, 88%, 100% { opacity: 1; }
      92%, 96%      { opacity: 0.12; }
    }
    @keyframes scanSweep {
      0%   { transform: translateY(0px); opacity: 0.55; }
      50%  { transform: translateY(36px); opacity: 0.25; }
      100% { transform: translateY(0px); opacity: 0.55; }
    }
    .rgb-border-chase {
      animation: rgbStroke 7.2s linear infinite, borderDash 4.8s linear infinite;
    }
    .rgb-c0 { animation: rgbFill 4.8s linear infinite; animation-delay: 0.0s; }
    .rgb-c1 { animation: rgbFill 4.8s linear infinite; animation-delay: -0.8s; }
    .rgb-c2 { animation: rgbFill 4.8s linear infinite; animation-delay: -1.6s; }
    .rgb-c3 { animation: rgbFill 4.8s linear infinite; animation-delay: -2.4s; }
    .rgb-c4 { animation: rgbFill 4.8s linear infinite; animation-delay: -3.2s; }
    .rgb-c5 { animation: rgbFill 4.8s linear infinite; animation-delay: -4.0s; }
    .fan-p0 { animation: rgbFill 1.2s steps(6, end) infinite; animation-delay: 0.0s; }
    .fan-p1 { animation: rgbFill 1.2s steps(6, end) infinite; animation-delay: -0.3s; }
    .fan-p2 { animation: rgbFill 1.2s steps(6, end) infinite; animation-delay: -0.6s; }
    .fan-p3 { animation: rgbFill 1.2s steps(6, end) infinite; animation-delay: -0.9s; }
    .led-pulse { animation: pulseGlow 2.2s ease-in-out infinite; }
    .star-a { animation: pulseGlow 3.1s ease-in-out infinite; }
    .star-b { animation: pulseGlow 2.4s ease-in-out infinite; animation-delay: -1.1s; }
    .cursor-blink { animation: cursorBlink 1.0s steps(2, end) infinite; }
    .steam-1 { animation: steamRise 2.4s ease-in-out infinite; }
    .steam-2 { animation: steamRise 2.4s ease-in-out infinite; animation-delay: -0.8s; }
    .steam-3 { animation: steamRise 2.4s ease-in-out infinite; animation-delay: -1.6s; }
    .bot-eye { animation: botBlink 4.2s steps(2, end) infinite; }
    .scan-beam { animation: scanSweep 3.6s ease-in-out infinite; }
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


def render_arcade_chassis(width: int, height: int, panel_id: str) -> str:
    """Render matte obsidian arcade HUD outer frame, scanline pattern, and RGB chase perimeter."""
    w_in = width - 8
    h_in = height - 8
    # Corner chase LED coordinates around perimeter
    leds: List[str] = []
    top_xs = list(range(24, width - 24, 52))
    for idx, lx in enumerate(top_xs):
        c_idx = idx % 6
        color = RGB_SPECTRUM[c_idx]
        leds.append(
            f'<rect x="{lx}" y="3" width="14" height="2" fill="{color}" class="rgb-c{c_idx}"/>'
        )
        b_idx = (idx + 3) % 6
        b_color = RGB_SPECTRUM[b_idx]
        leds.append(
            f'<rect x="{lx}" y="{height - 5}" width="14" height="2" fill="{b_color}" class="rgb-c{b_idx}"/>'
        )

    return f"""
  <defs>
    <pattern id="scan-{panel_id}" width="8" height="4" patternUnits="userSpaceOnUse">
      <rect x="0" y="0" width="8" height="2" fill="#0B0D14" fill-opacity="0.24"/>
    </pattern>
    <pattern id="pgrid-{panel_id}" width="16" height="16" patternUnits="userSpaceOnUse">
      <rect x="0" y="0" width="1" height="1" fill="#2A3656" fill-opacity="0.32"/>
    </pattern>
  </defs>
  <rect x="0" y="0" width="{width}" height="{height}" fill="{OBSIDIAN_VOID}"/>
  <rect x="4" y="4" width="{w_in}" height="{h_in}" fill="{OBSIDIAN_PANEL}" stroke="{OBSIDIAN_BORDER}" stroke-width="2"/>
  <rect x="6" y="6" width="{width - 12}" height="{height - 12}" fill="url(#pgrid-{panel_id})"/>
  <rect x="4" y="4" width="{w_in}" height="{h_in}" fill="none" stroke="#00D2FF" stroke-width="2" stroke-dasharray="28 32" class="rgb-border-chase"/>
  <g shape-rendering="crispEdges">
    <rect x="4" y="4" width="10" height="2" fill="#FF2A85" class="rgb-c0"/>
    <rect x="4" y="4" width="2" height="10" fill="#FF2A85" class="rgb-c0"/>
    <rect x="{width - 14}" y="4" width="10" height="2" fill="#00F59B" class="rgb-c3"/>
    <rect x="{width - 6}" y="4" width="2" height="10" fill="#00F59B" class="rgb-c3"/>
    <rect x="4" y="{height - 6}" width="10" height="2" fill="#00D2FF" class="rgb-c4"/>
    <rect x="4" y="{height - 14}" width="2" height="10" fill="#00D2FF" class="rgb-c4"/>
    <rect x="{width - 14}" y="{height - 6}" width="10" height="2" fill="#FFE600" class="rgb-c2"/>
    <rect x="{width - 6}" y="{height - 14}" width="2" height="10" fill="#FFE600" class="rgb-c2"/>
    {"".join(leds)}
  </g>
""".strip()


def normalize_metrics(raw: Dict[str, Any]) -> Dict[str, Any]:
    """Normalize flexible `metrics.json` inputs into strict internal schema."""
    username = str(raw.get("username") or "codebypython")
    display_name = str(raw.get("display_name") or "NGUYEN TRUNG KIEN")
    location = str(raw.get("location") or "DA NANG, VN // DUT")
    updated_at = str(raw.get("updated_at") or dt.date.today().isoformat())

    repos_raw = raw.get("repositories") if isinstance(raw.get("repositories"), dict) else {}
    pub_repos = int(repos_raw.get("public", raw.get("public_repos", 46)))
    priv_repos = int(repos_raw.get("private", raw.get("private_repos", 16)))
    tot_repos = int(repos_raw.get("total", raw.get("total_repos", pub_repos + priv_repos)))

    commits_raw = raw.get("commits") if isinstance(raw.get("commits"), dict) else {}
    y2025 = int(commits_raw.get("year_2025", raw.get("commits_2025", 195)))
    y2026 = int(commits_raw.get("year_2026", raw.get("commits_2026", 688)))
    tot_25_26 = int(
        commits_raw.get("total_2025_2026", raw.get("commits_2025_2026", y2025 + y2026))
    )

    act_raw = raw.get("activity") if isinstance(raw.get("activity"), dict) else {}
    active_days = int(act_raw.get("active_days", raw.get("active_days", 342)))
    current_streak = int(act_raw.get("current_streak", raw.get("current_streak", 8)))
    longest_streak = int(act_raw.get("longest_streak", raw.get("longest_streak", 14)))
    window_days = max(1, int(act_raw.get("window_days", raw.get("window_days", 424))))
    consistency_pct = float(
        act_raw.get(
            "consistency_pct",
            round((active_days / max(window_days, 1)) * 100.0, 1),
        )
    )

    default_langs = [
        {"name": "Python", "percent": 44.5, "color": "#00D2FF"},
        {"name": "TypeScript", "percent": 27.0, "color": "#8B5CF6"},
        {"name": "JavaScript", "percent": 14.5, "color": "#FFE600"},
        {"name": "C# / PowerShell", "percent": 9.0, "color": "#00F59B"},
        {"name": "MATLAB", "percent": 5.0, "color": "#FF2A85"},
    ]
    raw_langs = raw.get("languages")
    langs: List[Dict[str, Any]] = []
    if isinstance(raw_langs, list) and raw_langs:
        for idx, item in enumerate(raw_langs[:5]):
            if isinstance(item, dict):
                langs.append(
                    {
                        "name": str(item.get("name", default_langs[idx]["name"])),
                        "percent": float(item.get("percent", 0.0)),
                        "color": str(
                            item.get("color", RGB_SPECTRUM[(idx + 4) % len(RGB_SPECTRUM)])
                        ),
                    }
                )
    elif isinstance(raw_langs, dict) and raw_langs:
        for idx, d_item in enumerate(default_langs):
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


def _render_workstation_scene(x0: int, y0: int) -> str:
    """Render integer-grid pixel-art AI Workstation scene (304x226 viewport, 4px pixel unit)."""
    px_u = 4

    def p_rect(gx: int, gy: int, gw: int, gh: int, fill: str, cls: str = "") -> str:
        cls_attr = f' class="{cls}"' if cls else ""
        return (
            f'<rect x="{x0 + gx * px_u}" y="{y0 + gy * px_u}" '
            f'width="{gw * px_u}" height="{gh * px_u}" fill="{fill}"{cls_attr}/>'
        )

    parts: List[str] = [
        # Viewport frame (76 x 56 grid = 304 x 224)
        p_rect(0, 0, 76, 56, "#080B13"),
        p_rect(1, 1, 74, 40, "#0D1322"),  # Upper studio wall
        p_rect(1, 41, 74, 14, "#151C2E"),  # Desk surface plane
        p_rect(1, 41, 74, 1, "#263354"),   # Back desk bevel
        p_rect(1, 52, 74, 3, "#0E1320"),   # Front desk apron
    ]

    # Ambient RGB wall acoustic panels + top LED strip
    for idx in range(6):
        parts.append(p_rect(3 + idx * 12, 2, 10, 1, RGB_SPECTRUM[idx], f"rgb-c{idx}"))

    # Night Cyber Window (gx=3..24, gy=5..17) - Da Nang night skyline + moon + stars
    parts.extend(
        [
            p_rect(3, 5, 22, 13, "#1E293B"),
            p_rect(4, 6, 20, 11, "#091122"),
            # Crescent pixel moon
            p_rect(19, 7, 3, 3, "#FFE600"),
            p_rect(20, 7, 2, 2, "#091122"),
            # Twinkling stars
            p_rect(6, 8, 1, 1, "#F8FAFC", "star-a"),
            p_rect(11, 7, 1, 1, "#00D2FF", "star-b"),
            p_rect(15, 9, 1, 1, "#FF2A85", "star-a"),
            p_rect(8, 11, 1, 1, "#00F59B", "star-b"),
            # City skyline silhouette + bridge lights
            p_rect(4, 14, 4, 3, "#162038"),
            p_rect(8, 12, 5, 5, "#1B2845"),
            p_rect(13, 15, 6, 2, "#162038"),
            p_rect(19, 13, 5, 4, "#1B2845"),
            p_rect(9, 13, 1, 1, "#FFE600"),
            p_rect(11, 14, 1, 1, "#00D2FF"),
            p_rect(14, 15, 4, 1, "#FF8A00", "rgb-c1"),  # Dragon Bridge arch glow
            p_rect(21, 14, 1, 1, "#FF2A85"),
            p_rect(13, 5, 1, 13, "#1E293B"),  # Window mullion
        ]
    )

    # Dual-Monitor AI Workstation
    # Monitor 1 (Left - Medical Vision / Neural Heatmap: gx=9..28, gy=20..35)
    parts.extend(
        [
            p_rect(17, 36, 3, 5, "#28344E"),  # Stand neck
            p_rect(14, 40, 9, 1, "#364669"),  # Stand base
            p_rect(9, 20, 20, 16, "#2A3652"),  # Outer bezel
            p_rect(10, 21, 18, 14, "#071324"),  # Screen canvas
            p_rect(9, 35, 20, 1, "#00D2FF", "rgb-c4"),  # Bottom RGB bezel bar
            # X-Ray Bone-Age / Vision Heatmap pixels inside Monitor 1
            p_rect(11, 22, 7, 1, "#00D2FF"),
            p_rect(11, 24, 8, 9, "#0D253F"),
            p_rect(13, 25, 4, 7, "#00A8E8"),
            p_rect(14, 26, 2, 5, "#00F59B"),
            p_rect(14, 28, 2, 2, "#FFE600"),
            p_rect(15, 28, 1, 1, "#FF2A85"),  # Grad-CAM hotspot
            # Right half of Monitor 1: Loss & MAE telemetry bars
            p_rect(20, 23, 6, 1, "#8B5CF6"),
            p_rect(20, 25, 7, 2, "#132D46"),
            p_rect(20, 25, 5, 2, "#00F59B"),
            p_rect(20, 28, 7, 2, "#132D46"),
            p_rect(20, 28, 6, 2, "#00D2FF"),
            p_rect(20, 31, 4, 1, "#FFE600"),
            p_rect(25, 31, 2, 1, "#FF2A85"),
            # Animated vertical vision scanbeam
            f'<rect x="{x0 + 11 * px_u}" y="{y0 + 24 * px_u}" width="{7 * px_u}" height="{px_u}" fill="#00F59B" class="scan-beam"/>',
        ]
    )

    # Monitor 2 (Center-Right - Legal RAG / Code IDE: gx=30..50, gy=19..35)
    parts.extend(
        [
            p_rect(39, 36, 3, 5, "#28344E"),  # Stand neck
            p_rect(36, 40, 9, 1, "#364669"),  # Stand base
            p_rect(30, 19, 21, 17, "#2A3652"),  # Outer bezel
            p_rect(31, 20, 19, 15, "#090D1A"),  # IDE dark canvas
            p_rect(30, 35, 21, 1, "#FF2A85", "rgb-c0"),  # Bottom RGB bezel bar
            # IDE sidebar + tab bar
            p_rect(31, 20, 19, 2, "#151D33"),
            p_rect(32, 20, 4, 1, "#00F59B"),
            p_rect(37, 20, 4, 1, "#8B5CF6"),
            p_rect(31, 22, 3, 13, "#101629"),
            # Syntax highlighted code lines
            p_rect(35, 23, 5, 1, "#FF2A85"),
            p_rect(41, 23, 6, 1, "#00D2FF"),
            p_rect(36, 25, 8, 1, "#00F59B"),
            p_rect(45, 25, 3, 1, "#FFE600"),
            p_rect(36, 27, 4, 1, "#8B5CF6"),
            p_rect(41, 27, 7, 1, "#CBD5E1"),
            p_rect(35, 29, 9, 1, "#FF8A00"),
            p_rect(36, 31, 6, 1, "#00D2FF"),
            p_rect(43, 31, 5, 1, "#00F59B"),
            p_rect(35, 33, 4, 1, "#FFE600"),
            p_rect(40, 33, 2, 1, "#00F59B", "cursor-blink"),
        ]
    )

    # Pixel Coffee Mug + Animated Rising Steam (gx=3..8, gy=35..42)
    parts.extend(
        [
            p_rect(4, 32, 1, 2, "#CBD5E1", "steam-1"),
            p_rect(6, 31, 1, 2, "#94A3B8", "steam-2"),
            p_rect(5, 33, 1, 2, "#E2E8F0", "steam-3"),
            p_rect(3, 36, 5, 6, "#334155"),  # Mug body
            p_rect(4, 36, 3, 1, "#78350F"),  # Espresso crema
            p_rect(3, 38, 5, 2, "#FF8A00"),  # Arcade stripe on mug
            p_rect(8, 37, 1, 3, "#475569"),  # Mug handle
            p_rect(2, 42, 7, 1, "#1E293B"),  # Coaster
        ]
    )

    # Pixel Bot Companion (gx=51..57, gy=32..41)
    parts.extend(
        [
            p_rect(54, 30, 1, 2, "#64748B"),              # Antenna stem
            p_rect(54, 29, 1, 1, "#FF2A85", "rgb-c0"),    # Pulsing antenna orb
            p_rect(51, 32, 7, 6, "#3B4B6B"),              # Bot head chassis
            p_rect(52, 33, 5, 4, "#090E1A"),              # Bot dark visor
            p_rect(53, 34, 1, 2, "#00F59B", "bot-eye"),   # Left glowing eye
            p_rect(55, 34, 1, 2, "#00F59B", "bot-eye"),   # Right glowing eye
            p_rect(52, 38, 5, 3, "#2A3652"),              # Bot torso
            p_rect(53, 39, 3, 1, "#00D2FF", "rgb-c4"),    # Bot chest core
            p_rect(52, 41, 2, 1, "#1E293B"),              # Left foot
            p_rect(55, 41, 2, 1, "#1E293B"),              # Right foot
        ]
    )

    # Glowing RGB Tempered-Glass PC Rig with 3 Animated RGB Fans (gx=59..73, gy=14..41)
    parts.extend(
        [
            p_rect(59, 14, 14, 27, "#24304B"),  # Tower chassis
            p_rect(60, 15, 8, 25, "#080C16"),   # Tempered glass side window
            p_rect(69, 15, 3, 25, "#131A2B"),   # Front mesh intake column
            p_rect(60, 41, 3, 1, "#334155"),    # Case left foot
            p_rect(69, 41, 3, 1, "#334155"),    # Case right foot
            # Internal CPU AIO cooler + RAM RGB sticks + GPU RGB lightbar
            p_rect(62, 19, 3, 3, "#1E293B"),
            p_rect(63, 20, 1, 1, "#00F59B", "rgb-c3"),  # AIO pump core
            p_rect(66, 18, 1, 5, "#FF2A85", "rgb-c0"),  # RGB DDR5 stick 1
            p_rect(67, 18, 1, 5, "#00D2FF", "rgb-c4"),  # RGB DDR5 stick 2
            p_rect(60, 27, 8, 2, "#1E293B"),            # GPU shroud
            p_rect(61, 27, 6, 1, "#8B5CF6", "rgb-c5"),  # GPU RGB strip
            p_rect(60, 35, 8, 5, "#111827"),            # PSU shroud
            p_rect(61, 37, 5, 1, "#00F59B", "rgb-c2"),  # PSU RGB accent
        ]
    )

    # 3 Stacked Front RGB Fans (gy=16, 24, 32 at gx=69..71) with spinning pixel phases
    for fan_y in (16, 24, 32):
        parts.extend(
            [
                p_rect(69, fan_y, 1, 2, "#FF2A85", "fan-p0"),
                p_rect(70, fan_y, 2, 1, "#00F59B", "fan-p1"),
                p_rect(71, fan_y + 1, 1, 2, "#00D2FF", "fan-p2"),
                p_rect(69, fan_y + 2, 2, 1, "#FFE600", "fan-p3"),
                p_rect(70, fan_y + 1, 1, 1, "#F8FAFC"),  # Fan hub bearing
                p_rect(69, fan_y + 4, 3, 1, "#1E293B"),  # Fan frame divider
            ]
        )

    # Extended RGB Desk Mat + Mechanical RGB Keyboard + Wireless RGB Mouse (gy=43..50)
    parts.extend(
        [
            p_rect(12, 43, 45, 8, "#0B0F1C"),             # Desk mat surface
            p_rect(12, 43, 45, 1, "#00D2FF", "rgb-c4"),   # Desk mat top RGB fiber
            p_rect(12, 50, 45, 1, "#FF2A85", "rgb-c0"),   # Desk mat bottom RGB fiber
            # Mechanical 75% Keyboard (gx=17..42, gy=44..49)
            p_rect(17, 44, 25, 5, "#1E293B"),             # CNC aluminum case
            p_rect(18, 45, 23, 3, "#090D16"),             # Plate
        ]
    )
    # Per-key RGB wave across keyboard rows
    for k_idx, kx in enumerate(range(18, 40, 2)):
        c_top = k_idx % 6
        c_mid = (k_idx + 2) % 6
        parts.append(p_rect(kx, 45, 1, 1, RGB_SPECTRUM[c_top], f"rgb-c{c_top}"))
        parts.append(p_rect(kx + 1, 46, 1, 1, RGB_SPECTRUM[c_mid], f"rgb-c{c_mid}"))
    # Spacebar + modifier keys
    parts.extend(
        [
            p_rect(19, 47, 3, 1, "#8B5CF6", "rgb-c5"),
            p_rect(23, 47, 11, 1, "#00F59B", "rgb-c3"),
            p_rect(35, 47, 4, 1, "#FF2A85", "rgb-c0"),
            # Pixel RGB Mouse (gx=47..51, gy=45..48)
            p_rect(47, 45, 4, 4, "#26334D"),
            p_rect(48, 45, 2, 1, "#00D2FF", "rgb-c4"),
            p_rect(47, 48, 4, 1, "#FF2A85", "rgb-c0"),
        ]
    )

    return "\n    ".join(parts)


def generate_hero_svg(metrics: Dict[str, Any]) -> str:
    """Render `assets/hero-pixel-rgb.svg` (880x270)."""
    width, height = 880, 270
    location = esc(metrics["location"])
    scene_svg = _render_workstation_scene(x0=556, y0=22)

    chips = [
        ("[DUT :: B.ENG IT]", "#00D2FF", 26, 118),
        ("[HYBRID LEGAL RAG]", "#FF2A85", 148, 118),
        ("[MEDICAL VISION AI]", "#00F59B", 276, 118),
        ("[ZERO-SLOP TDD]", "#FFE600", 412, 118),
    ]
    chip_elems: List[str] = []
    for label, color, cx, cy in chips:
        cw = len(label) * 6 + 14
        chip_elems.append(
            f'<rect x="{cx}" y="{cy}" width="{cw}" height="20" fill="#101525" stroke="{color}" stroke-width="1"/>'
            f'<rect x="{cx}" y="{cy}" width="3" height="20" fill="{color}"/>'
            f'<text x="{cx + 8}" y="{cy + 14}" fill="{color}" font-size="9.5" font-weight="700" class="txt">{esc(label)}</text>'
        )

    # RGB segmented underline beneath main title
    rgb_bars = []
    for idx, color in enumerate(RGB_SPECTRUM):
        bx = 26 + idx * 84
        rgb_bars.append(
            f'<rect x="{bx}" y="82" width="78" height="3" fill="{color}" class="rgb-c{idx}"/>'
        )

    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" role="img" aria-label="Nguyen Trung Kien (@codebypython) - Pixel RGB Cyber-Arcade Engineer HUD">
  <title>NGUYEN TRUNG KIEN // @CODEBYPYTHON - AI &amp; Software Systems Engineer</title>
  <style>
    {shared_rgb_css()}
  </style>
  {render_arcade_chassis(width, height, "hero")}

  <!-- Left HUD Telemetry & Identity Column -->
  <g shape-rendering="crispEdges">
    <rect x="20" y="18" width="524" height="234" fill="{OBSIDIAN_CARD}" stroke="{OBSIDIAN_BORDER}" stroke-width="1"/>
    <rect x="20" y="18" width="524" height="24" fill="#0E1322"/>
    <rect x="20" y="42" width="524" height="1" fill="{OBSIDIAN_BORDER}"/>
    <!-- Status Beacon -->
    <rect x="30" y="26" width="8" height="8" fill="#00F59B" class="led-pulse"/>
    <rect x="32" y="28" width="4" height="4" fill="#E2FFF5"/>
    <!-- Right HUD Mode Pills -->
    <rect x="466" y="26" width="12" height="8" fill="#FF2A85" class="rgb-c0"/>
    <rect x="482" y="26" width="12" height="8" fill="#FFE600" class="rgb-c2"/>
    <rect x="498" y="26" width="12" height="8" fill="#00F59B" class="rgb-c3"/>
    <rect x="514" y="26" width="12" height="8" fill="#00D2FF" class="rgb-c4"/>
    {"".join(rgb_bars)}
    {"".join(chip_elems)}
    <!-- Terminal Prompt Box -->
    <rect x="26" y="168" width="512" height="76" fill="#080B12" stroke="#283556" stroke-width="1"/>
    <rect x="26" y="168" width="512" height="18" fill="#111729"/>
    <rect x="34" y="174" width="6" height="6" fill="#FF2A85"/>
    <rect x="44" y="174" width="6" height="6" fill="#FFE600"/>
    <rect x="54" y="174" width="6" height="6" fill="#00F59B"/>
    <rect x="26" y="168" width="3" height="76" fill="#00F59B" class="rgb-c3"/>
    <!-- Blinking Terminal Block Cursor -->
    <rect x="322" y="225" width="8" height="12" fill="#00F59B" class="cursor-blink"/>
  </g>

  <!-- Crisp Typography Layer -->
  <text x="46" y="34" fill="#00F59B" font-size="10.5" font-weight="700" letter-spacing="0.6" class="txt">[ONLINE :: {location}]</text>
  <text x="448" y="34" fill="{TEXT_MUTED}" font-size="9.5" font-weight="700" text-anchor="end" class="txt">SYS.HUD // REV.2026</text>

  <!-- Hero Title with Pixel Shadow -->
  <text x="28" y="73" fill="#05070C" font-size="20.5" font-weight="800" letter-spacing="0.5" class="txt">NGUYEN TRUNG KIEN // @CODEBYPYTHON</text>
  <text x="26" y="71" fill="{TEXT_PRIMARY}" font-size="20.5" font-weight="800" letter-spacing="0.5" class="txt">NGUYEN TRUNG KIEN <tspan fill="#00D2FF">//</tspan> <tspan fill="#00F59B">@CODEBYPYTHON</tspan></text>

  <!-- Role Subtitle -->
  <text x="26" y="105" fill="{TEXT_SECONDARY}" font-size="10.6" font-weight="700" letter-spacing="0.2" class="txt">AI ENGINEERING <tspan fill="#FF2A85">&#8226;</tspan> LEGAL RAG <tspan fill="#FFE600">&#8226;</tspan> MEDICAL VISION <tspan fill="#00F59B">&#8226;</tspan> AGENT INFRASTRUCTURE</text>

  <!-- Architecture Doctrine Readout -->
  <text x="26" y="156" fill="{TEXT_MUTED}" font-size="10" font-weight="600" class="txt">DOCTRINE :: DETERMINISTIC EXECUTION // STATELESS SECURITY // STRICT AST-TDD</text>

  <!-- Terminal Output Text -->
  <text x="68" y="180" fill="{TEXT_MUTED}" font-size="9.5" font-weight="600" class="txt">tty1 // kien@dut-ai-workstation:~/systems</text>
  <text x="36" y="201" fill="#00D2FF" font-size="10.2" font-weight="600" class="txt">$ ./verify_stack --rag=fts5-faiss --cv=dual-branch --api=nestjs</text>
  <text x="36" y="218" fill="#CBD5E1" font-size="10.2" class="txt"><tspan fill="#00F59B" font-weight="700">[OK]</tspan> 6 FLAGSHIP CLUSTERS ACTIVE // ZERO HALLUCINATION GUARD</text>
  <text x="36" y="235" fill="#FFE600" font-size="10.2" font-weight="600" class="txt">$ status --target=@codebypython --mode=rgb-hud</text>

  <!-- Right Pixel-Art Workstation Viewport -->
  <g shape-rendering="crispEdges">
    <rect x="554" y="20" width="308" height="228" fill="#06080F" stroke="{OBSIDIAN_BORDER}" stroke-width="2"/>
    {scene_svg}
    <rect x="556" y="22" width="304" height="224" fill="url(#scan-hero)"/>
  </g>
</svg>
"""


# 8x8 Pixel Icons for Telemetry & Cartridges
TELEMETRY_ICONS: Dict[str, Tuple[str, ...]] = {
    "repos": (
        "..CCCC..",
        ".CCCCCC.",
        "CC..CCCC",
        "CCCCCCCC",
        "CC.VV.CC",
        "CC.VV.CC",
        ".CCCCCC.",
        "..CCCC..",
    ),
    "commits": (
        "...GG...",
        "..GGGG..",
        "..G..G..",
        "GGGGGGGG",
        "..G..G..",
        "..GGGG..",
        "...GG...",
        "...GG...",
    ),
    "streak": (
        ".YYYYYY.",
        "YYYYYYYY",
        ".YYYYYY.",
        "..MMMM..",
        "...MM...",
        "..MMMM..",
        ".MMMMMM.",
        "MMMMMMMM",
    ),
    "langs": (
        "CC.VV.YY",
        "CC.VV.YY",
        "........",
        "GG.MM.CC",
        "GG.MM.CC",
        "........",
        "YYYYYYYY",
        "CCCCCCCC",
    ),
}

ICON_PALETTE: Dict[str, str] = {
    "C": "#00D2FF",
    "V": "#8B5CF6",
    "G": "#00F59B",
    "Y": "#FFE600",
    "M": "#FF2A85",
    "O": "#FF8A00",
    "W": "#F8FAFC",
    "S": "#64748B",
}


def generate_telemetry_svg(metrics: Dict[str, Any]) -> str:
    """Render `assets/telemetry-rgb.svg` (880x210)."""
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

    # Segmented pixel language bars in Panel 4
    lang_rows_svg: List[str] = []
    for idx, item in enumerate(langs[:5]):
        ry = 76 + idx * 23
        lname = esc(item["name"])
        pct = float(item["percent"])
        lcolor = esc(item["color"])
        lit_count = max(1, min(12, round((pct / 100.0) * 12))) if pct > 0 else 0
        leds = []
        for s_i in range(12):
            s_fill = lcolor if s_i < lit_count else "#1E263D"
            leds.append(
                f'<rect x="{732 + s_i * 7}" y="{ry - 7}" width="5" height="8" fill="{s_fill}"/>'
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

    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" role="img" aria-label="System Telemetry - Live GitHub Metrics">
  <title>SYSTEM TELEMETRY // LIVE GITHUB METRICS</title>
  <style>
    {shared_rgb_css()}
  </style>
  {render_arcade_chassis(width, height, "telemetry")}

  <!-- Top Header Strip -->
  <g shape-rendering="crispEdges">
    <rect x="16" y="14" width="848" height="24" fill="#0E1322" stroke="{OBSIDIAN_BORDER}" stroke-width="1"/>
    <rect x="24" y="22" width="8" height="8" fill="#00D2FF" class="rgb-c4"/>
    <rect x="36" y="24" width="4" height="4" fill="#00F59B"/>
  </g>
  <text x="48" y="30" fill="{TEXT_PRIMARY}" font-size="11.5" font-weight="800" letter-spacing="0.6" class="txt">SYSTEM TELEMETRY <tspan fill="#00D2FF">//</tspan> LIVE GITHUB METRICS HUD</text>
  <text x="852" y="30" fill="{TEXT_MUTED}" font-size="10" font-weight="700" text-anchor="end" class="txt">[SYNC :: {updated_at}]</text>

  <!-- Panel 1: Repositories -->
  <g shape-rendering="crispEdges">
    <rect x="16" y="46" width="196" height="148" fill="{OBSIDIAN_CARD}" stroke="#00D2FF" stroke-width="1"/>
    <rect x="16" y="46" width="196" height="3" fill="#00D2FF"/>
    {icon_repos}
    {seg_bar(28, 134, pub_segs, "#00D2FF", "#8B5CF6")}
  </g>
  <text x="50" y="68" fill="#00D2FF" font-size="10.5" font-weight="800" class="txt">REPO MATRIX</text>
  <text x="28" y="108" fill="{TEXT_PRIMARY}" font-size="28" font-weight="800" class="txt">{fmt_int(repos['total'])}</text>
  <text x="28" y="124" fill="{TEXT_MUTED}" font-size="9.5" font-weight="700" class="txt">TOTAL OWNED REPOS</text>
  <text x="28" y="164" fill="#00D2FF" font-size="10" font-weight="700" class="txt">PUBLIC: {fmt_int(pub_r)}</text>
  <text x="28" y="180" fill="#8B5CF6" font-size="10" font-weight="700" class="txt">PRIVATE: {fmt_int(priv_r)}</text>

  <!-- Panel 2: 2025-2026 Commits -->
  <g shape-rendering="crispEdges">
    <rect x="220" y="46" width="196" height="148" fill="{OBSIDIAN_CARD}" stroke="#00F59B" stroke-width="1"/>
    <rect x="220" y="46" width="196" height="3" fill="#00F59B"/>
    {icon_commits}
    {seg_bar(232, 134, y26_segs, "#00F59B", "#FFE600")}
  </g>
  <text x="254" y="68" fill="#00F59B" font-size="10.5" font-weight="800" class="txt">2025-2026 COMMITS</text>
  <text x="232" y="108" fill="{TEXT_PRIMARY}" font-size="28" font-weight="800" class="txt">{fmt_int(commits['total_2025_2026'])}</text>
  <text x="232" y="124" fill="{TEXT_MUTED}" font-size="9.5" font-weight="700" class="txt">VERIFIED CONTRIBUTIONS</text>
  <text x="232" y="164" fill="#00F59B" font-size="10" font-weight="700" class="txt">2026 OPS: {fmt_int(y26)}</text>
  <text x="232" y="180" fill="#FFE600" font-size="10" font-weight="700" class="txt">2025 OPS: {fmt_int(y25)}</text>

  <!-- Panel 3: Active Days & Streak -->
  <g shape-rendering="crispEdges">
    <rect x="424" y="46" width="196" height="148" fill="{OBSIDIAN_CARD}" stroke="#FF2A85" stroke-width="1"/>
    <rect x="424" y="46" width="196" height="3" fill="#FF2A85"/>
    {icon_streak}
    {seg_bar(436, 134, up_segs, "#FF2A85", "#1E263D")}
  </g>
  <text x="458" y="68" fill="#FF2A85" font-size="10.5" font-weight="800" class="txt">ACTIVE &amp; STREAK</text>
  <text x="436" y="108" fill="{TEXT_PRIMARY}" font-size="28" font-weight="800" class="txt">{fmt_int(activity['active_days'])}D</text>
  <text x="436" y="124" fill="{TEXT_MUTED}" font-size="9.5" font-weight="700" class="txt">CONSISTENCY :: {uptime_pct:.1f}%</text>
  <text x="436" y="164" fill="#FFE600" font-size="10" font-weight="700" class="txt">CURRENT STREAK: {activity['current_streak']}D</text>
  <text x="436" y="180" fill="#FF8A00" font-size="10" font-weight="700" class="txt">MAX STREAK: {activity['longest_streak']}D</text>

  <!-- Panel 4: Segmented Pixel Language Bars -->
  <g shape-rendering="crispEdges">
    <rect x="628" y="46" width="236" height="148" fill="{OBSIDIAN_CARD}" stroke="#FFE600" stroke-width="1"/>
    <rect x="628" y="46" width="236" height="3" fill="#FFE600"/>
    {icon_langs}
  </g>
  <text x="666" y="64" fill="#FFE600" font-size="10.5" font-weight="800" class="txt">LANGUAGE SPECTRUM</text>
  {"".join(lang_rows_svg)}
</svg>
"""


QUEST_SPRITES: Dict[str, Tuple[str, ...]] = {
    "scales": (
        "....YY....",
        ".YYYYYYYY.",
        "..Y.YY.Y..",
        ".CCCYYCCC.",
        "C...YY...C",
        "CCC.YY.CCC",
        "....YY....",
        "...YYYY...",
        "..YYYYYY..",
        ".MMMMMMMM.",
    ),
    "xray": (
        "CC......CC",
        "C.GGGGGG.C",
        "..G.GG.G..",
        "..GGGGGG..",
        "..GGYYGG..",
        "..GGGGGG..",
        "...GGGG...",
        "...G..G...",
        "C..G..G..C",
        "CC......CC",
    ),
    "agent": (
        "...VVVV...",
        ".VVMMMMVV.",
        "VV.CCCC.VV",
        "V..CWWC..V",
        "VV.CCCC.VV",
        ".VVMMMMVV.",
        "...VVVV...",
        ".CC.VV.CC.",
        "CC..VV..CC",
        "....YY....",
    ),
    "shield": (
        ".OOOOOOOO.",
        "OYYYYYYYYO",
        "OY.GGGG.YO",
        "OY.GGGG.YO",
        "OY.YYYY.YO",
        ".OY.YY.YO.",
        "..OY..YO..",
        "...OYYO...",
        "....OO....",
        "..........",
    ),
    "jwt": (
        "..GGGGGG..",
        ".GG....GG.",
        ".GG.YY.GG.",
        "..GGGGGG..",
        "....GG....",
        "....GGGG..",
        "....GG....",
        "....GGGGG.",
        "....GG....",
        "...CCCC...",
    ),
    "corpus": (
        ".CCCCCCCC.",
        "CWWWWWWWWC",
        "CWMMMMMMWC",
        "CWWWWWWWWC",
        ".CCCCCCCC.",
        ".VVVVVVVV.",
        "VWWWWWWWWV",
        "VWGGGGGGWV",
        ".VVVVVVVV.",
        "..YYYYYY..",
    ),
}


def generate_featured_quests_svg(metrics: Dict[str, Any]) -> str:
    """Render `assets/featured-quests-rgb.svg` (880x360) with 2x3 Flagship Quest Cards."""
    _ = metrics
    width, height = 880, 360

    quests = [
        {
            "title": "VietLawAssist",
            "rarity": "[LEGENDARY]",
            "accent": "#FF2A85",
            "secondary": "#FFE600",
            "sprite": "scales",
            "line1": "Hybrid BM25 + Dense Vector Legal RAG",
            "line2": "SQLite FTS5, PhoBERT FAISS & Local LLM",
            "tags": ["FASTAPI", "FTS5+FAISS", "QLORA"],
        },
        {
            "title": "pediatric-bone-age-ai",
            "rarity": "[LEGENDARY]",
            "accent": "#00D2FF",
            "secondary": "#00F59B",
            "sprite": "xray",
            "line1": "Dual-Branch ResNet/EfficientNet Vision",
            "line2": "Pediatric X-Ray Bone Age & Grad-CAM XAI",
            "tags": ["PYTORCH", "DUAL-BRANCH", "MEDICAL-CV"],
        },
        {
            "title": "agent-platform",
            "rarity": "[LEGENDARY]",
            "accent": "#8B5CF6",
            "secondary": "#FF2A85",
            "sprite": "agent",
            "line1": "Multi-Flow Project, Learning & SOP",
            "line2": "Autonomous Agent Orchestrator & Gates",
            "tags": ["ORCHESTRATOR", "SOP-ENGINE", "TDD"],
        },
        {
            "title": "vietlaw-edtech-enterprise",
            "rarity": "[EPIC]",
            "accent": "#FF8A00",
            "secondary": "#FFE600",
            "sprite": "shield",
            "line1": "Enterprise NestJS + React Full-Stack",
            "line2": "WCAG 2.1 AA, OWASP Hardened & CI/CD",
            "tags": ["NESTJS", "REACT", "WCAG-AA"],
        },
        {
            "title": "NestJS-tutorial-clone-medium",
            "rarity": "[EPIC]",
            "accent": "#00F59B",
            "secondary": "#00D2FF",
            "sprite": "jwt",
            "line1": "Modular Stateless JWT & TypeORM API",
            "line2": "Clean Subsystem Boundaries & E2E Suite",
            "tags": ["STATELESS-JWT", "TYPEORM", "E2E"],
        },
        {
            "title": "pldc-tool & sungrid",
            "rarity": "[EPIC]",
            "accent": "#00D2FF",
            "secondary": "#8B5CF6",
            "sprite": "corpus",
            "line1": "Symbolic Legal Corpus Engine & FTS5",
            "line2": "Modern TypeScript, Vite & Tailwind Apps",
            "tags": ["AST-SANDBOX", "TYPESCRIPT", "VITE"],
        },
    ]

    cards_svg: List[str] = []
    col_xs = (16, 303, 590)
    row_ys = (48, 202)
    card_w, card_h = 274, 144

    for idx, q in enumerate(quests):
        cx = col_xs[idx % 3]
        cy = row_ys[idx // 3]
        accent = q["accent"]
        sec = q["secondary"]
        sprite_svg = render_pixel_sprite(
            QUEST_SPRITES[q["sprite"]], ICON_PALETTE, cx + 12, cy + 12, 2
        )

        tag_elems: List[str] = []
        tx = cx + 12
        for t_label in q["tags"]:
            tw = len(t_label) * 6 + 12
            tag_elems.append(
                f'<rect x="{tx}" y="{cy + 114}" width="{tw}" height="18" fill="#0D1220" stroke="{OBSIDIAN_BORDER}" stroke-width="1"/>'
                f'<text x="{tx + 6}" y="{cy + 126}" fill="{sec}" font-size="8.8" font-weight="700" class="txt">{esc(t_label)}</text>'
            )
            tx += tw + 6

        r_w = len(q["rarity"]) * 6 + 10
        rx = cx + card_w - r_w - 10
        q_title_size = "11.2" if len(q["title"]) > 22 else "12.2"

        cards_svg.append(
            f"""
  <g>
    <g shape-rendering="crispEdges">
      <rect x="{cx}" y="{cy}" width="{card_w}" height="{card_h}" fill="{OBSIDIAN_CARD}" stroke="{accent}" stroke-width="1"/>
      <rect x="{cx}" y="{cy}" width="{card_w}" height="3" fill="{accent}"/>
      <rect x="{cx}" y="{cy}" width="6" height="6" fill="{sec}"/>
      <rect x="{cx + card_w - 6}" y="{cy}" width="6" height="6" fill="{sec}"/>
      <rect x="{rx}" y="{cy + 10}" width="{r_w}" height="16" fill="#0B0F1C" stroke="{sec}" stroke-width="1"/>
      {sprite_svg}
    </g>
    <text x="{rx + 5}" y="{cy + 21}" fill="{sec}" font-size="8.8" font-weight="800" class="txt">{esc(q['rarity'])}</text>
    <text x="{cx + 38}" y="{cy + 44}" fill="{TEXT_PRIMARY}" font-size="{q_title_size}" font-weight="800" class="txt">{esc(q['title'])}</text>
    <text x="{cx + 12}" y="{cy + 74}" fill="{TEXT_SECONDARY}" font-size="10" font-weight="600" class="txt">{esc(q['line1'])}</text>
    <text x="{cx + 12}" y="{cy + 92}" fill="{TEXT_MUTED}" font-size="9.6" class="txt">{esc(q['line2'])}</text>
    {"".join(tag_elems)}
  </g>"""
        )

    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" role="img" aria-label="Flagship Repositories - Pixel RGB Quest Cards">
  <title>FLAGSHIP QUEST LOG // CORE REPOSITORY DEPLOYMENTS</title>
  <style>
    {shared_rgb_css()}
  </style>
  {render_arcade_chassis(width, height, "quests")}

  <!-- Header Strip -->
  <g shape-rendering="crispEdges">
    <rect x="16" y="14" width="848" height="24" fill="#0E1322" stroke="{OBSIDIAN_BORDER}" stroke-width="1"/>
    <rect x="24" y="22" width="8" height="8" fill="#FFE600" class="rgb-c2"/>
    <rect x="36" y="24" width="4" height="4" fill="#FF2A85"/>
  </g>
  <text x="48" y="30" fill="{TEXT_PRIMARY}" font-size="11.5" font-weight="800" letter-spacing="0.6" class="txt">FLAGSHIP QUEST LOG <tspan fill="#FF2A85">//</tspan> CORE REPOSITORY SHOWCASE</text>
  <text x="852" y="30" fill="#FFE600" font-size="10" font-weight="700" text-anchor="end" class="txt">[3 LEGENDARY &#8226; 3 EPIC]</text>
  {"".join(cards_svg)}
</svg>
"""


CHIP_SPRITES: Dict[str, Tuple[str, ...]] = {
    "pytorch": (
        "...MM...",
        "..MMMM..",
        ".MM..MM.",
        "MM.YY.MM",
        "MM.YY.MM",
        ".MMMMMM.",
        "..MMMM..",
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
        "..OOOO..",
        ".OOOOOO.",
        "OO.MM.OO",
        "OO.MM.OO",
        "OO.YY.OO",
        ".OOOOOO.",
        "..OOOO..",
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
        "C..YY..C",
        "C..YY..C",
        ".C....C.",
        "..CCCC..",
        "........",
        "........",
    ),
    "db": (
        ".YYYYYY.",
        "YYYYYYYY",
        "YY.CC.YY",
        "YYYYYYYY",
        "YY.GG.YY",
        "YYYYYYYY",
        ".YYYYYY.",
        "........",
    ),
    "docker": (
        "..VV.VV.",
        ".VVVVVV.",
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
        "G.YY...G",
        "G..YY..G",
        "G.YY.GGG",
        "G......G",
        "GGGGGGGG",
        "........",
    ),
}


def generate_tech_arsenal_svg(metrics: Dict[str, Any]) -> str:
    """Render `assets/tech-arsenal-rgb.svg` (880x210) Hardware Cartridge Rack."""
    _ = metrics
    width, height = 880, 210

    modules = [
        ("SLOT.01", "PyTorch", "DEEP LEARNING & XAI", "#FF2A85", "pytorch"),
        ("SLOT.02", "FastAPI", "ASYNC PYTHON BACKEND", "#00F59B", "fastapi"),
        ("SLOT.03", "NestJS", "MODULAR ENTERPRISE API", "#FF8A00", "nestjs"),
        ("SLOT.04", "TypeScript", "STRICT STATIC TYPING", "#00D2FF", "ts"),
        ("SLOT.05", "React / Next.js", "WCAG 2.1 WEB INTERFACES", "#00D2FF", "react"),
        ("SLOT.06", "SQLite FTS5 / PostgreSQL", "HYBRID SEARCH & RDBMS", "#FFE600", "db"),
        ("SLOT.07", "Docker / GitHub Actions", "CONTAINERS & CI/CD PIPELINES", "#8B5CF6", "docker"),
        ("SLOT.08", "PowerShell / C#", "WINDOWS & DEVOPS AUTOMATION", "#00F59B", "ps"),
    ]

    xs = (16, 230, 444, 658)
    chip_w, chip_h = 206, 62
    chips_svg: List[str] = []

    for idx, (slot_id, title, subtitle, accent, sp_key) in enumerate(modules):
        cx = xs[idx % 4]
        cy = 44 if idx < 4 else 132
        pin_y = cy + chip_h if idx < 4 else cy - 5

        pins = [
            f'<rect x="{cx + 18 + p * 16}" y="{pin_y}" width="8" height="5" fill="#FFE600"/>'
            for p in range(11)
        ]
        sprite = render_pixel_sprite(CHIP_SPRITES[sp_key], ICON_PALETTE, cx + 10, cy + 20, 2)
        title_size = "11" if len(title) <= 18 else "9.6"

        chips_svg.append(
            f"""
  <g>
    <g shape-rendering="crispEdges">
      {"".join(pins)}
      <rect x="{cx}" y="{cy}" width="{chip_w}" height="{chip_h}" fill="{OBSIDIAN_CARD}" stroke="{accent}" stroke-width="1"/>
      <rect x="{cx}" y="{cy}" width="4" height="{chip_h}" fill="{accent}"/>
      <rect x="{cx + chip_w - 10}" y="{cy + 6}" width="4" height="4" fill="{accent}" class="rgb-c{idx % 6}"/>
      {sprite}
    </g>
    <text x="{cx + 32}" y="{cy + 16}" fill="{accent}" font-size="8.8" font-weight="800" class="txt">{esc(slot_id)}</text>
    <text x="{cx + 32}" y="{cy + 34}" fill="{TEXT_PRIMARY}" font-size="{title_size}" font-weight="800" class="txt">{esc(title)}</text>
    <text x="{cx + 32}" y="{cy + 50}" fill="{TEXT_MUTED}" font-size="8.4" font-weight="700" class="txt">{esc(subtitle)}</text>
  </g>"""
        )

    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" role="img" aria-label="Tech Arsenal - Core Stack Hardware Cartridge Rack">
  <title>TECH ARSENAL // CORE STACK CARTRIDGE RACK</title>
  <style>
    {shared_rgb_css()}
  </style>
  {render_arcade_chassis(width, height, "arsenal")}

  <!-- Header Strip -->
  <g shape-rendering="crispEdges">
    <rect x="16" y="14" width="848" height="22" fill="#0E1322" stroke="{OBSIDIAN_BORDER}" stroke-width="1"/>
    <rect x="24" y="21" width="8" height="8" fill="#8B5CF6" class="rgb-c5"/>
  </g>
  <text x="40" y="29" fill="{TEXT_PRIMARY}" font-size="11.2" font-weight="800" letter-spacing="0.6" class="txt">TECH ARSENAL <tspan fill="#8B5CF6">//</tspan> HARDWARE SILICON &amp; CARTRIDGE RACK</text>
  <text x="852" y="29" fill="#00F59B" font-size="9.8" font-weight="700" text-anchor="end" class="txt">[PCIe RGB BUS :: 8 SLOTS ONLINE]</text>

  <!-- Central Animated RGB Motherboard Bus Trace -->
  <g shape-rendering="crispEdges">
    <rect x="16" y="114" width="848" height="10" fill="#090C15" stroke="#1E2842" stroke-width="1"/>
    <rect x="24" y="118" width="832" height="2" fill="#1E293B"/>
    <rect x="0" y="117" width="44" height="4" fill="#00D2FF">
      <animate attributeName="x" from="-44" to="880" dur="3.6s" repeatCount="indefinite"/>
    </rect>
    <rect x="0" y="117" width="32" height="4" fill="#FF2A85">
      <animate attributeName="x" from="880" to="-32" dur="4.4s" repeatCount="indefinite"/>
    </rect>
    <rect x="0" y="118" width="24" height="2" fill="#FFE600">
      <animate attributeName="x" from="-24" to="880" dur="2.7s" repeatCount="indefinite"/>
    </rect>
  </g>

  {"".join(chips_svg)}
</svg>
"""


MONTH_ABBR = ("", "JAN", "FEB", "MAR", "APR", "MAY", "JUN", "JUL", "AUG", "SEP", "OCT", "NOV", "DEC")


def _level_color(count: int, is_future: bool) -> Tuple[str, str]:
    """Map daily commit count `0..5+` to crisp dark-to-RGB-neon pixel colors."""
    if is_future:
        return ("#0D111C", "#151B2B")
    if count <= 0:
        return ("#131828", "#1D253C")
    if count == 1:
        return ("#134E6F", "#1B6B96")
    if count == 2:
        return ("#00A8E8", "#38BDF8")
    if count == 3:
        return ("#00F59B", "#6EE7B7")
    if count == 4:
        return ("#FFE600", "#FEF08A")
    return ("#FF2A85", "#FF9EC7")


def generate_contrib_arcade_svg(metrics: Dict[str, Any]) -> str:
    """Render `assets/contrib-arcade-rgb.svg` (880x200) 53-Week Heatmap + Pixel Runner."""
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
                f'<rect x="{cx + 4}" y="{cy + 4}" width="3" height="3" fill="#FFF1F7"/>'
            )
        if not is_future and cnt >= 1:
            active_coords.append((cx, cy))

    # Build discrete pixel-runner trajectory across up to 24 active squares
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

    # Legend swatches (0, 1, 2, 3, 4, 5+)
    legend_elems: List[str] = []
    for lvl in range(6):
        lx = 724 + lvl * 15
        l_fill, l_border = _level_color(lvl, False)
        legend_elems.append(
            f'<rect x="{lx}" y="169" width="11" height="11" fill="{l_fill}" stroke="{l_border}" stroke-width="1"/>'
        )

    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" role="img" aria-label="53-Week Pixel RGB Contribution Heatmap">
  <title>CONTRIBUTION ARCADE // 53-WEEK LIVE HEATMAP</title>
  <style>
    {shared_rgb_css()}
  </style>
  {render_arcade_chassis(width, height, "contrib")}

  <!-- Header Strip -->
  <g shape-rendering="crispEdges">
    <rect x="16" y="12" width="848" height="22" fill="#0E1322" stroke="{OBSIDIAN_BORDER}" stroke-width="1"/>
    <rect x="24" y="19" width="8" height="8" fill="#00F59B" class="rgb-c3"/>
  </g>
  <text x="40" y="27" fill="{TEXT_PRIMARY}" font-size="11" font-weight="800" letter-spacing="0.5" class="txt">CONTRIBUTION ARCADE <tspan fill="#00F59B">//</tspan> 53-WEEK TELEMETRY GRID</text>
  <text x="852" y="27" fill="#00D2FF" font-size="9.8" font-weight="700" text-anchor="end" class="txt">{fmt_int(total_53w)} OPS [{r_start} .. {r_end}]</text>

  <!-- Month & Day Axis Labels -->
  {"".join(month_labels)}
  <text x="20" y="79" fill="{TEXT_MUTED}" font-size="8.8" font-weight="700" class="txt">MON</text>
  <text x="20" y="107" fill="{TEXT_MUTED}" font-size="8.8" font-weight="700" class="txt">WED</text>
  <text x="20" y="135" fill="{TEXT_MUTED}" font-size="8.8" font-weight="700" class="txt">FRI</text>

  <!-- 53 x 7 Crisp Pixel Calendar Cells -->
  <g shape-rendering="crispEdges">
    {"".join(cell_rects)}

    <!-- Animated Pixel Runner / Reticle Traversing Active Squares -->
    <g>
      <rect x="-2" y="-2" width="15" height="15" fill="none" stroke="#FFFFFF" stroke-width="2"/>
      <rect x="-3" y="-3" width="4" height="4" fill="#00F59B"/>
      <rect x="10" y="-3" width="4" height="4" fill="#FF2A85"/>
      <rect x="-3" y="10" width="4" height="4" fill="#00D2FF"/>
      <rect x="10" y="10" width="4" height="4" fill="#FFE600"/>
      <rect x="3" y="3" width="5" height="5" fill="#FFFFFF" class="led-pulse"/>
      <animateMotion dur="12s" repeatCount="indefinite" calcMode="discrete" path="{motion_path}"/>
    </g>
  </g>

  <!-- Footer Legend Bar -->
  <g shape-rendering="crispEdges">
    <rect x="16" y="164" width="848" height="22" fill="#0E1322" stroke="{OBSIDIAN_BORDER}" stroke-width="1"/>
    <rect x="26" y="172" width="6" height="6" fill="#FFFFFF" class="led-pulse"/>
    {"".join(legend_elems)}
  </g>
  <text x="38" y="179" fill="{TEXT_SECONDARY}" font-size="9.5" font-weight="700" class="txt">PIXEL RUNNER :: TRAVERSING VERIFIED ACTIVE SQUARES</text>
  <text x="688" y="179" fill="{TEXT_MUTED}" font-size="9.2" font-weight="700" class="txt">LESS</text>
  <text x="818" y="179" fill="{TEXT_MUTED}" font-size="9.2" font-weight="700" class="txt">5+ MAX</text>
</svg>
"""


def generate_rgb_divider_svg() -> str:
    """Render `assets/rgb-divider.svg` (880x16) Animated Crisp Pixel RGB Scanline Divider."""
    width, height = 880, 16
    segments: List[str] = []
    seg_w = 24
    gap = 4
    total_slots = (width - 16) // (seg_w + gap)
    for idx in range(total_slots):
        sx = 8 + idx * (seg_w + gap)
        c_idx = idx % 6
        color = RGB_SPECTRUM[c_idx]
        segments.append(
            f'<rect x="{sx}" y="6" width="{seg_w}" height="4" fill="{color}" fill-opacity="0.72" class="rgb-c{c_idx}"/>'
        )

    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" role="presentation" aria-hidden="true">
  <style>
    {shared_rgb_css()}
  </style>
  <g shape-rendering="crispEdges">
    <rect x="0" y="0" width="{width}" height="{height}" fill="{OBSIDIAN_VOID}"/>
    <rect x="0" y="7" width="{width}" height="2" fill="#182036"/>
    {"".join(segments)}
    <!-- Center Arcade RGB Node (Obsidian + Cyan/Magenta, zero stark white outline) -->
    <rect x="430" y="6" width="4" height="4" fill="#FF2A85" class="rgb-c0"/>
    <rect x="435" y="4" width="10" height="8" fill="#0E1322" stroke="#00D2FF" stroke-width="1"/>
    <rect x="438" y="6" width="4" height="4" fill="#00F59B" class="rgb-c3"/>
    <rect x="446" y="6" width="4" height="4" fill="#8B5CF6" class="rgb-c5"/>
    <!-- Sweeping Scanline Highlight -->
    <rect x="-120" y="6" width="120" height="4" fill="#00D2FF" fill-opacity="0.24">
      <animate attributeName="x" from="-120" to="880" dur="3.2s" repeatCount="indefinite"/>
    </rect>
  </g>
</svg>
"""


def generate_all_assets(metrics_path: pathlib.Path, out_dir: pathlib.Path) -> List[pathlib.Path]:
    """Read `metrics.json` and write all 6 deterministic Pixel RGB SVG files."""
    raw_data = json.loads(metrics_path.read_text(encoding="utf-8"))
    metrics = normalize_metrics(raw_data)
    out_dir.mkdir(parents=True, exist_ok=True)

    outputs: List[Tuple[str, str]] = [
        ("hero-pixel-rgb.svg", generate_hero_svg(metrics)),
        ("telemetry-rgb.svg", generate_telemetry_svg(metrics)),
        ("featured-quests-rgb.svg", generate_featured_quests_svg(metrics)),
        ("tech-arsenal-rgb.svg", generate_tech_arsenal_svg(metrics)),
        ("contrib-arcade-rgb.svg", generate_contrib_arcade_svg(metrics)),
        ("rgb-divider.svg", generate_rgb_divider_svg()),
    ]

    written: List[pathlib.Path] = []
    for filename, svg_text in outputs:
        dest = out_dir / filename
        dest.write_text(svg_text.strip() + "\n", encoding="utf-8")
        written.append(dest)
    return written


def parse_args(argv: Optional[List[str]] = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Generate 6 deterministic Pixel RGB SVG panels from metrics.json."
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
    print(f"[OK] Generated {len(written)} Pixel RGB SVG assets from {metrics_path.name}:")
    for p in written:
        print(f"  - {p.relative_to(REPO_ROOT) if p.is_relative_to(REPO_ROOT) else p} ({p.stat().st_size:,} bytes)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
