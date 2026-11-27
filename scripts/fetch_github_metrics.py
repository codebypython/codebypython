"""Deterministic GitHub telemetry fetcher for the @codebypython Pixel RGB HUD.

Queries GitHub GraphQL (preferred when a token is available) or public REST
endpoints using only the Python standard library, then writes a normalized
`metrics.json` consumed by `scripts/generate_pixel_rgb.py`.

Security invariants:
- Never prints, logs, or persists tokens or authorization headers.
- Supports `GH_METRICS_TOKEN`, `GITHUB_TOKEN`, or opt-in `--use-git-credential`.
"""

from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import os
import pathlib
import subprocess
import sys
import urllib.error
import urllib.request
from typing import Any, Dict, List, Optional, Tuple

REPO_ROOT = pathlib.Path(__file__).resolve().parent.parent
DEFAULT_METRICS_PATH = REPO_ROOT / "metrics.json"
GITHUB_GRAPHQL_URL = "https://api.github.com/graphql"
GITHUB_API_BASE = "https://api.github.com"

HUD_LANGUAGE_SPECS: List[Tuple[str, str, Tuple[str, ...]]] = [
    ("Python", "#4FA3D1", ("Python",)),
    ("TypeScript", "#D4A853", ("TypeScript",)),
    ("JavaScript", "#3E9B74", ("JavaScript", "HTML", "CSS")),
    ("C# / PowerShell", "#94A3B8", ("C#", "PowerShell", "Batchfile", "Shell")),
    ("MATLAB", "#B87D56", ("MATLAB", "M", "Octave")),
]

VIEWER_LOGIN_QUERY = "query { viewer { login } }"

USER_METRICS_QUERY_TEMPLATE = """
query(__VAR_DECLS__) {
  target: __ROOT_FIELD__ {
    login
    name
    publicRepos: repositories(ownerAffiliations: OWNER, privacy: PUBLIC) {
      totalCount
    }
    privateRepos: repositories(ownerAffiliations: OWNER, privacy: PRIVATE) {
      totalCount
    }
    repos: repositories(ownerAffiliations: OWNER, isFork: false, first: 100, orderBy: {field: UPDATED_AT, direction: DESC}) {
      nodes {
        name
        isPrivate
        primaryLanguage {
          name
        }
        languages(first: 10, orderBy: {field: SIZE, direction: DESC}) {
          edges {
            size
            node {
              name
            }
          }
        }
      }
    }
    y2025: contributionsCollection(from: $from2025, to: $to2025) {
      totalCommitContributions
      restrictedContributionsCount
      contributionCalendar {
        totalContributions
        weeks {
          contributionDays {
            date
            contributionCount
          }
        }
      }
    }
    y2026: contributionsCollection(from: $from2026, to: $to2026) {
      totalCommitContributions
      restrictedContributionsCount
      contributionCalendar {
        totalContributions
        weeks {
          contributionDays {
            date
            contributionCount
          }
        }
      }
    }
  }
}
"""


def resolve_token(use_git_credential: bool) -> Optional[str]:
    """Resolve GitHub token from environment or optional Git Credential Manager."""
    for env_key in ("GH_METRICS_TOKEN", "GITHUB_TOKEN"):
        val = os.environ.get(env_key, "").strip()
        if val:
            return val

    if not use_git_credential:
        return None

    env = os.environ.copy()
    env["GIT_TERMINAL_PROMPT"] = "0"
    try:
        proc = subprocess.run(
            ["git", "credential", "fill"],
            input="protocol=https\nhost=github.com\n\n",
            capture_output=True,
            text=True,
            timeout=10,
            env=env,
            check=False,
        )
    except Exception:
        return None

    if proc.returncode != 0:
        return None

    for line in proc.stdout.splitlines():
        if line.startswith("password="):
            secret = line.partition("=")[2].strip()
            if secret:
                return secret
    return None


def _http_json(
    url: str,
    method: str = "GET",
    token: Optional[str] = None,
    payload: Optional[Dict[str, Any]] = None,
) -> Any:
    headers = {
        "Accept": "application/vnd.github+json",
        "User-Agent": "codebypython-pixel-rgb-hud/1.0",
    }
    if token:
        headers["Authorization"] = f"Bearer {token}"
    body = None
    if payload is not None:
        body = json.dumps(payload).encode("utf-8")
        headers["Content-Type"] = "application/json"

    req = urllib.request.Request(url=url, data=body, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=25) as resp:
            raw = resp.read().decode("utf-8")
            return json.loads(raw)
    except urllib.error.HTTPError as exc:
        raise RuntimeError(f"GitHub HTTP {exc.code} on {url}") from None
    except urllib.error.URLError as exc:
        raise RuntimeError(f"Network error contacting GitHub API: {exc.reason}") from None


def compute_streaks_and_activity(
    daily_map: Dict[str, int],
    window_start: dt.date,
    as_of: dt.date,
) -> Dict[str, Any]:
    """Compute active days, longest streak, and current streak inside window."""
    if as_of < window_start:
        window_start = as_of

    total_days = (as_of - window_start).days + 1
    active_days = 0
    longest_streak = 0
    running_streak = 0

    cursor = window_start
    while cursor <= as_of:
        count = int(daily_map.get(cursor.isoformat(), 0))
        if count > 0:
            active_days += 1
            running_streak += 1
            if running_streak > longest_streak:
                longest_streak = running_streak
        else:
            running_streak = 0
        cursor += dt.timedelta(days=1)

    # Current streak allows today=0 if yesterday>0, matching GitHub streak semantics
    current_streak = 0
    probe = as_of
    if int(daily_map.get(probe.isoformat(), 0)) == 0:
        probe -= dt.timedelta(days=1)
    while probe >= window_start and int(daily_map.get(probe.isoformat(), 0)) > 0:
        current_streak += 1
        probe -= dt.timedelta(days=1)

    consistency = round((active_days / max(total_days, 1)) * 100.0, 1)
    return {
        "active_days": active_days,
        "current_streak": current_streak,
        "longest_streak": longest_streak,
        "window_days": total_days,
        "consistency_pct": consistency,
    }


def build_53_week_calendar(
    daily_map: Dict[str, int],
    as_of: dt.date,
) -> Dict[str, Any]:
    """Build Sunday-aligned 53-week daily calendar ending on `as_of`'s week."""
    # Python weekday(): Monday=0..Sunday=6 -> Sunday offset=(weekday + 1) % 7
    days_since_sunday = (as_of.weekday() + 1) % 7
    current_week_sunday = as_of - dt.timedelta(days=days_since_sunday)
    start_sunday = current_week_sunday - dt.timedelta(weeks=52)

    calendar: List[Dict[str, Any]] = []
    total_53w = 0
    day_cursor = start_sunday
    end_saturday = current_week_sunday + dt.timedelta(days=6)

    while day_cursor <= end_saturday:
        iso = day_cursor.isoformat()
        if day_cursor <= as_of:
            cnt = max(0, int(daily_map.get(iso, 0)))
            total_53w += cnt
            calendar.append({"date": iso, "count": cnt, "future": False})
        else:
            calendar.append({"date": iso, "count": 0, "future": True})
        day_cursor += dt.timedelta(days=1)

    return {
        "range_start": start_sunday.isoformat(),
        "range_end": as_of.isoformat(),
        "total_last_53_weeks": total_53w,
        "calendar": calendar,
    }


def normalize_language_bars(lang_bytes: Dict[str, int]) -> List[Dict[str, Any]]:
    """Map raw GitHub language byte totals onto the 5 HUD language channels."""
    bucket_totals: Dict[str, int] = {label: 0 for label, _, _ in HUD_LANGUAGE_SPECS}
    for raw_name, size in lang_bytes.items():
        if size <= 0:
            continue
        for label, _, aliases in HUD_LANGUAGE_SPECS:
            if raw_name in aliases:
                bucket_totals[label] += int(size)
                break

    grand_total = sum(bucket_totals.values())
    if grand_total <= 0:
        defaults = [44.5, 27.0, 14.5, 9.0, 5.0]
        return [
            {"name": spec[0], "percent": defaults[idx], "color": spec[1]}
            for idx, spec in enumerate(HUD_LANGUAGE_SPECS)
        ]

    raw_pcts = [
        (spec[0], spec[1], (bucket_totals[spec[0]] / grand_total) * 100.0)
        for spec in HUD_LANGUAGE_SPECS
    ]
    rounded = [round(item[2], 1) for item in raw_pcts]
    diff = round(100.0 - sum(rounded), 1)
    if rounded:
        max_idx = max(range(len(rounded)), key=lambda idx: rounded[idx])
        rounded[max_idx] = round(max(0.0, rounded[max_idx] + diff), 1)

    return [
        {"name": raw_pcts[idx][0], "percent": rounded[idx], "color": raw_pcts[idx][1]}
        for idx in range(len(raw_pcts))
    ]


def fetch_live_graphql(
    username: str,
    token: str,
    as_of: dt.date,
) -> Dict[str, Any]:
    """Fetch complete public + private metrics via GitHub GraphQL API."""
    viewer_resp = _http_json(
        GITHUB_GRAPHQL_URL,
        method="POST",
        token=token,
        payload={"query": VIEWER_LOGIN_QUERY},
    )
    viewer_login = (
        viewer_resp.get("data", {}).get("viewer", {}).get("login", "") or ""
    )
    use_viewer = viewer_login.lower() == username.lower()
    root_field = "viewer" if use_viewer else "user(login: $login)"
    var_decls = (
        "$from2025: DateTime!, $to2025: DateTime!, $from2026: DateTime!, $to2026: DateTime!"
        if use_viewer
        else "$login: String!, $from2025: DateTime!, $to2025: DateTime!, $from2026: DateTime!, $to2026: DateTime!"
    )

    query = (
        USER_METRICS_QUERY_TEMPLATE
        .replace("__VAR_DECLS__", var_decls)
        .replace("__ROOT_FIELD__", root_field)
    )
    variables: Dict[str, Any] = {
        "from2025": "2025-01-01T00:00:00Z",
        "to2025": "2025-12-31T23:59:59Z",
        "from2026": "2026-01-01T00:00:00Z",
        "to2026": f"{as_of.year}-12-31T23:59:59Z",
    }
    if not use_viewer:
        variables["login"] = username
    resp = _http_json(
        GITHUB_GRAPHQL_URL,
        method="POST",
        token=token,
        payload={"query": query, "variables": variables},
    )
    if resp.get("errors"):
        first_msg = resp["errors"][0].get("message", "Unknown GraphQL error")
        raise RuntimeError(f"GraphQL query failed: {first_msg}")

    target = resp.get("data", {}).get("target")
    if not target:
        raise RuntimeError(f"GitHub user '{username}' not found in GraphQL response")

    pub_repos = int(target.get("publicRepos", {}).get("totalCount", 0))
    priv_repos = int(target.get("privateRepos", {}).get("totalCount", 0))

    lang_bytes: Dict[str, int] = {}
    for repo in target.get("repos", {}).get("nodes", []) or []:
        if not repo:
            continue
        edges = (repo.get("languages") or {}).get("edges") or []
        if edges:
            for edge in edges:
                if edge and edge.get("node") and edge["node"].get("name"):
                    lname = edge["node"]["name"]
                    capped_bytes = min(int(edge.get("size", 0)), 400_000)
                    lang_bytes[lname] = lang_bytes.get(lname, 0) + capped_bytes
        elif repo.get("primaryLanguage") and repo["primaryLanguage"].get("name"):
            lname = repo["primaryLanguage"]["name"]
            lang_bytes[lname] = lang_bytes.get(lname, 0) + 10_000

    daily_map: Dict[str, int] = {}
    for year_key in ("y2025", "y2026"):
        cal = (target.get(year_key) or {}).get("contributionCalendar") or {}
        for week in cal.get("weeks", []) or []:
            for day in week.get("contributionDays", []) or []:
                d_str = day.get("date")
                if d_str:
                    daily_map[d_str] = int(day.get("contributionCount", 0))

    y2025_block = target.get("y2025") or {}
    y2026_block = target.get("y2026") or {}
    c_2025 = int(
        (y2025_block.get("contributionCalendar") or {}).get("totalContributions", 0)
    )
    c_2026 = int(
        (y2026_block.get("contributionCalendar") or {}).get("totalContributions", 0)
    )

    window_start = dt.date(2025, 10, 1)
    activity = compute_streaks_and_activity(daily_map, window_start, as_of)
    contributions = build_53_week_calendar(daily_map, as_of)

    return {
        "username": username,
        "display_name": "NGUYEN TRUNG KIEN",
        "location": "DA NANG, VN // DUT",
        "updated_at": as_of.isoformat(),
        "source": f"github_graphql_{root_field.split('(')[0]}",
        "repositories": {
            "public": pub_repos,
            "private": priv_repos,
            "total": pub_repos + priv_repos,
        },
        "commits": {
            "year_2025": c_2025,
            "year_2026": c_2026,
            "total_2025_2026": c_2025 + c_2026,
        },
        "activity": activity,
        "languages": normalize_language_bars(lang_bytes),
        "contributions": contributions,
    }


def fetch_public_rest_fallback(username: str, as_of: dt.date) -> Dict[str, Any]:
    """Unauthenticated public REST fallback if no token is supplied."""
    user_data = _http_json(f"{GITHUB_API_BASE}/users/{username}")
    repos_data = _http_json(
        f"{GITHUB_API_BASE}/users/{username}/repos?per_page=100&type=owner&sort=updated"
    )
    pub_repos = int(user_data.get("public_repos", len(repos_data)))
    lang_bytes: Dict[str, int] = {}
    for repo in repos_data:
        if repo.get("fork"):
            continue
        lang = repo.get("language")
        size_kb = max(1, int(repo.get("size", 1)))
        if lang:
            lang_bytes[lang] = lang_bytes.get(lang, 0) + size_kb * 1024

    daily_map: Dict[str, int] = {}
    window_start = dt.date(2025, 10, 1)
    return {
        "username": username,
        "display_name": "NGUYEN TRUNG KIEN",
        "location": "DA NANG, VN // DUT",
        "updated_at": as_of.isoformat(),
        "source": "github_rest_public",
        "repositories": {
            "public": pub_repos,
            "private": 0,
            "total": pub_repos,
        },
        "commits": {
            "year_2025": 0,
            "year_2026": 0,
            "total_2025_2026": 0,
        },
        "activity": compute_streaks_and_activity(daily_map, window_start, as_of),
        "languages": normalize_language_bars(lang_bytes),
        "contributions": build_53_week_calendar(daily_map, as_of),
    }


def build_demo_preview_metrics(username: str, as_of: dt.date) -> Dict[str, Any]:
    """Generate a deterministic preview `metrics.json` for offline validation."""
    window_start = dt.date(2025, 10, 1)
    daily_map: Dict[str, int] = {}
    zero_run = 0
    c_2025 = 0
    c_2026 = 0

    cursor = window_start
    while cursor <= as_of:
        iso = cursor.isoformat()
        digest = hashlib.sha256(f"codebypython-preview:{iso}".encode("utf-8")).digest()
        b0, b1 = digest[0], digest[1]

        if zero_run >= 2:
            count = 1 + (b1 % 5)
            zero_run = 0
        elif b0 < 40:
            count = 0
            zero_run += 1
        else:
            # Weighted realistic distribution across 1..5 commits/day
            bucket = b1 % 20
            if bucket < 5:
                count = 1
            elif bucket < 11:
                count = 2
            elif bucket < 16:
                count = 3
            elif bucket < 19:
                count = 4
            else:
                count = 5
            zero_run = 0

        daily_map[iso] = count
        if cursor.year == 2025:
            c_2025 += count
        elif cursor.year == 2026:
            c_2026 += count
        cursor += dt.timedelta(days=1)

    activity = compute_streaks_and_activity(daily_map, window_start, as_of)
    contributions = build_53_week_calendar(daily_map, as_of)

    return {
        "username": username,
        "display_name": "NGUYEN TRUNG KIEN",
        "location": "DA NANG, VN // DUT",
        "updated_at": as_of.isoformat(),
        "source": "deterministic_preview",
        "repositories": {
            "public": 46,
            "private": 16,
            "total": 62,
        },
        "commits": {
            "year_2025": c_2025,
            "year_2026": c_2026,
            "total_2025_2026": c_2025 + c_2026,
        },
        "activity": activity,
        "languages": [
            {"name": "Python", "percent": 44.5, "color": "#4FA3D1"},
            {"name": "TypeScript", "percent": 27.0, "color": "#D4A853"},
            {"name": "JavaScript", "percent": 14.5, "color": "#3E9B74"},
            {"name": "C# / PowerShell", "percent": 9.0, "color": "#94A3B8"},
            {"name": "MATLAB", "percent": 5.0, "color": "#B87D56"},
        ],
        "contributions": contributions,
    }


def parse_args(argv: Optional[List[str]] = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Fetch or synthesize metrics.json for @codebypython Pixel RGB HUD."
    )
    parser.add_argument(
        "--username",
        default=os.environ.get("GITHUB_REPOSITORY_OWNER", "codebypython"),
        help="GitHub username to query (default: codebypython).",
    )
    parser.add_argument(
        "-o",
        "--output",
        type=pathlib.Path,
        default=DEFAULT_METRICS_PATH,
        help="Output JSON path (default: <repo>/metrics.json).",
    )
    parser.add_argument(
        "--as-of",
        default=None,
        help="ISO date YYYY-MM-DD override (defaults to current date in UTC+7).",
    )
    parser.add_argument(
        "--use-git-credential",
        action="store_true",
        help="Resolve HTTPS GitHub token via `git credential fill` when env vars are unset.",
    )
    parser.add_argument(
        "--demo-preview",
        action="store_true",
        help="Write deterministic preview metrics without network calls.",
    )
    return parser.parse_args(argv)


def main(argv: Optional[List[str]] = None) -> int:
    args = parse_args(argv)
    tz_vn = dt.timezone(dt.timedelta(hours=7))
    as_of = (
        dt.date.fromisoformat(args.as_of)
        if args.as_of
        else dt.datetime.now(tz_vn).date()
    )

    if args.demo_preview:
        metrics = build_demo_preview_metrics(args.username, as_of)
    else:
        token = resolve_token(use_git_credential=args.use_git_credential)
        if token:
            metrics = fetch_live_graphql(args.username, token, as_of)
        else:
            metrics = fetch_public_rest_fallback(args.username, as_of)

    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(
        json.dumps(metrics, indent=2, ensure_ascii=True) + "\n",
        encoding="utf-8",
    )
    print(
        f"[OK] Wrote metrics.json ({metrics['source']}) -> {args.output} "
        f"[repos={metrics['repositories']['total']}, "
        f"commits_25_26={metrics['commits']['total_2025_2026']}, "
        f"53w={metrics['contributions']['total_last_53_weeks']}]"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
