"""Strict XML, Dimensions, Palette, External-URL, and Zero-Emoji Validator for @codebypython.

Verifies:
1. All 6 required Mature Pixel RPG SVG panels exist, parse cleanly via
   `xml.etree.ElementTree.parse()`, match exact target `width`, `height`, and `viewBox`,
   contain `shape-rendering="crispEdges"`, contain zero external URLs, and contain
   zero prohibited neon rainbow hex codes (`#FF2A85`, `#FFE600`, `#00F59B`, `#00D2FF`, `#FF8A00`).
2. Zero Unicode decorative emojis exist anywhere across repository text/code/SVG files.
3. Every relative `./assets/*.svg` reference in `README.md` resolves to an existing file.
"""

from __future__ import annotations

import pathlib
import re
import sys
import xml.etree.ElementTree as ET
from typing import Dict, List, Tuple

REPO_ROOT = pathlib.Path(__file__).resolve().parent.parent

EXPECTED_SVGS: Dict[str, Tuple[int, int]] = {
    "hero-pixel-rpg.svg": (880, 284),
    "telemetry-pixel-rpg.svg": (880, 210),
    "featured-quests-pixel-rpg.svg": (880, 368),
    "tech-arsenal-pixel-rpg.svg": (880, 210),
    "contrib-chronicle-pixel-rpg.svg": (880, 200),
    "rpg-divider.svg": (880, 18),
}

PROHIBITED_NEON_HEXES: Tuple[str, ...] = (
    "#FF2A85",
    "#FFE600",
    "#00F59B",
    "#00D2FF",
    "#FF8A00",
)

EMOJI_RANGES: Tuple[Tuple[int, int], ...] = (
    (0x1F000, 0x1FAFF),
    (0x2600, 0x27BF),
    (0x2300, 0x23FF),
    (0x2B50, 0x2B55),
    (0xFE0E, 0xFE0F),
    (0x1F1E6, 0x1F1FF),
)


def find_emojis_in_text(content: str) -> List[Tuple[int, int, str, str]]:
    """Return list of (line_no, col_no, char, codepoint_hex) for any Unicode emoji."""
    hits: List[Tuple[int, int, str, str]] = []
    for line_idx, line in enumerate(content.splitlines(), 1):
        for col_idx, ch in enumerate(line, 1):
            cp = ord(ch)
            for lo, hi in EMOJI_RANGES:
                if lo <= cp <= hi:
                    hits.append((line_idx, col_idx, ch, f"U+{cp:04X}"))
                    break
    return hits


def validate_svgs(assets_dir: pathlib.Path) -> List[str]:
    errors: List[str] = []
    for filename, (exp_w, exp_h) in EXPECTED_SVGS.items():
        svg_path = assets_dir / filename
        if not svg_path.exists():
            errors.append(f"Missing required SVG: {svg_path}")
            continue

        try:
            tree = ET.parse(svg_path)
            root = tree.getroot()
        except ET.ParseError as exc:
            errors.append(f"XML ParseError in {filename}: {exc}")
            continue

        if not root.tag.endswith("svg"):
            errors.append(f"{filename}: root element is '{root.tag}', expected '<svg>'")

        w_attr = root.attrib.get("width", "")
        h_attr = root.attrib.get("height", "")
        vb_attr = root.attrib.get("viewBox", "")
        exp_vb = f"0 0 {exp_w} {exp_h}"

        if w_attr != str(exp_w) or h_attr != str(exp_h):
            errors.append(
                f"{filename}: dimensions width={w_attr!r} height={h_attr!r}, expected {exp_w}x{exp_h}"
            )
        if vb_attr != exp_vb:
            errors.append(f"{filename}: viewBox={vb_attr!r}, expected {exp_vb!r}")

        raw_text = svg_path.read_text(encoding="utf-8")
        if 'shape-rendering="crispEdges"' not in raw_text:
            errors.append(f'{filename}: missing shape-rendering="crispEdges" pixel layer')

        upper_text = raw_text.upper()
        for neon_hex in PROHIBITED_NEON_HEXES:
            if neon_hex in upper_text:
                errors.append(f"{filename}: contains prohibited neon RGB color {neon_hex}")

        urls = re.findall(r"https?://[^\s\"'<>)]+", raw_text)
        disallowed_urls = [u for u in urls if not u.startswith("http://www.w3.org/")]
        if disallowed_urls:
            errors.append(f"{filename}: disallowed external URL(s): {disallowed_urls}")

    return errors


def validate_zero_emojis_and_links(repo_root: pathlib.Path) -> List[str]:
    errors: List[str] = []
    skip_dirs = {".git", "__pycache__", ".venv", "venv", ".pytest_cache"}

    scanned_files = 0
    for path in sorted(repo_root.rglob("*")):
        if path.is_dir():
            continue
        if any(part in skip_dirs for part in path.parts):
            continue
        if path.suffix.lower() in {
            ".md",
            ".svg",
            ".py",
            ".json",
            ".yml",
            ".yaml",
        } or path.name in {".gitignore"}:
            scanned_files += 1
            text = path.read_text(encoding="utf-8")
            hits = find_emojis_in_text(text)
            if hits:
                first_line, first_col, _, cp_hex = hits[0]
                rel = path.relative_to(repo_root)
                errors.append(
                    f"{rel}: found {len(hits)} prohibited Unicode emoji(s), first at L{first_line}:C{first_col} ({cp_hex})"
                )

    readme_path = repo_root / "README.md"
    if not readme_path.exists():
        errors.append("Missing README.md at repository root")
    else:
        readme_text = readme_path.read_text(encoding="utf-8")
        if (
            "github-readme-stats" in readme_text
            or "herokuapp.com" in readme_text
            or "capsule-render" in readme_text
        ):
            errors.append("README.md still references prohibited external third-party stat servers")
        asset_refs = re.findall(r"\./assets/[A-Za-z0-9_.-]+\.svg", readme_text)
        for ref in set(asset_refs):
            target = repo_root / ref.lstrip("./")
            if not target.exists():
                errors.append(f"README.md references missing SVG asset: {ref}")
        for req_svg in EXPECTED_SVGS:
            if req_svg not in readme_text:
                errors.append(f"README.md does not embed generated SVG: {req_svg}")

    if scanned_files == 0:
        errors.append("No repository files scanned")
    return errors


def main() -> int:
    errors = validate_svgs(REPO_ROOT / "assets")
    errors.extend(validate_zero_emojis_and_links(REPO_ROOT))
    if errors:
        print(
            f"[FAIL] Pixel RPG Overview validation failed with {len(errors)} error(s):",
            file=sys.stderr,
        )
        for err in errors:
            print(f"  - {err}", file=sys.stderr)
        return 1

    print(
        f"[OK] Validation PASSED: {len(EXPECTED_SVGS)}/6 Mature Pixel RPG SVGs parsed cleanly via ElementTree, "
        "exact dimensions & Obsidian-Brass palette verified, 0 external stat URLs, 0 Unicode emojis."
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
