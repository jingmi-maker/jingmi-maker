#!/usr/bin/env python3
"""Sync latest blog posts from the website RSS feed into README.md."""

from __future__ import annotations

import argparse
from email.utils import parsedate_to_datetime
from pathlib import Path
import re
import urllib.request
import xml.etree.ElementTree as ET

START_MARKER = "<!-- BLOG-POST-LIST:START -->"
END_MARKER = "<!-- BLOG-POST-LIST:END -->"
DEFAULT_FEED_URL = "https://jingmi-maker.github.io/rss.xml"


def fetch_feed(source: str) -> bytes:
    if source.startswith(("http://", "https://")):
        req = urllib.request.Request(
            source,
            headers={"User-Agent": "jingmi-profile-rss-sync/1.0"},
        )
        with urllib.request.urlopen(req, timeout=20) as resp:
            return resp.read()
    return Path(source).read_bytes()


def format_date(raw: str | None) -> str:
    if not raw:
        return ""
    try:
        return parsedate_to_datetime(raw).strftime("%Y-%m-%d")
    except (TypeError, ValueError):
        return raw.strip()[:10]


def parse_rss_items(xml_bytes: bytes, max_items: int) -> list[str]:
    root = ET.fromstring(xml_bytes)
    items = root.findall("./channel/item")
    lines: list[str] = []

    for item in items[:max_items]:
        title = (item.findtext("title") or "").strip()
        link = (item.findtext("link") or "").strip()
        pub_date = format_date(item.findtext("pubDate"))
        if not title or not link:
            continue
        safe_title = title.replace("[", r"\[").replace("]", r"\]")
        prefix = f"`{pub_date}` · " if pub_date else ""
        lines.append(f"- {prefix}[{safe_title}]({link})")

    return lines


def update_readme(readme_path: Path, lines: list[str]) -> bool:
    original = readme_path.read_text(encoding="utf-8")
    pattern = re.compile(
        rf"({re.escape(START_MARKER)})\n.*?\n({re.escape(END_MARKER)})",
        re.DOTALL,
    )
    if not pattern.search(original):
        raise ValueError(
            f"Could not find {START_MARKER} ... {END_MARKER} markers in {readme_path}"
        )

    body = "\n".join(lines) if lines else "- ⏳ *No posts yet — coming soon.*"
    updated = pattern.sub(rf"\1\n{body}\n\2", original, count=1)

    if updated == original:
        return False

    readme_path.write_text(updated, encoding="utf-8")
    return True


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--feed", default=DEFAULT_FEED_URL, help="RSS URL or local XML path")
    parser.add_argument("--readme", default="README.md", help="Path to README.md")
    parser.add_argument("--max", type=int, default=5, help="Maximum number of posts")
    args = parser.parse_args()

    xml_bytes = fetch_feed(args.feed)
    lines = parse_rss_items(xml_bytes, args.max)
    changed = update_readme(Path(args.readme), lines)
    print(f"Synced {len(lines)} post(s). README updated: {changed}")


if __name__ == "__main__":
    main()
