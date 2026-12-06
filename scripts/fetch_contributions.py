"""Fetch public GitHub contribution calendar data without API tokens."""

import argparse
from datetime import date, timedelta
import json
from pathlib import Path
import random
import re
from typing import Dict, List, Optional, Tuple
from urllib.request import Request, urlopen

from svg_utils import PROJECT_ROOT, load_config


def fetch_contributions_html(username: str) -> str:
    """Fetch GitHub's public contributions calendar fragment for a user."""
    url = f"https://github.com/users/{username}/contributions"
    try:
        import requests  # type: ignore

        resp = requests.get(
            url,
            headers={"User-Agent": "github-profile-readme-svg-generator"},
            timeout=20,
        )
        resp.raise_for_status()
        return resp.text
    except ImportError:
        req = Request(url, headers={"User-Agent": "github-profile-readme-svg-generator"})
        with urlopen(req, timeout=20) as resp:  # noqa: S310
            return resp.read().decode("utf-8")


def _extract_count(text: str) -> int:
    if not text or "No contributions" in text:
        return 0
    match = re.search(r"(\d[\d,]*)\s+contribution", text)
    if match:
        return int(match.group(1).replace(",", ""))
    return 0


def parse_contributions_html(html: str) -> List[Dict]:
    """Parse contribution calendar cells (date, level, count) from GitHub HTML."""
    days: Dict[str, Dict] = {}

    try:
        from bs4 import BeautifulSoup  # type: ignore

        soup = BeautifulSoup(html, "html.parser")
        tooltips = {
            tip.get("for"): tip.get_text(" ", strip=True)
            for tip in soup.find_all("tool-tip")
            if tip.get("for")
        }
        for cell in soup.select("td.ContributionCalendar-day[data-date]"):
            day_str = cell.get("data-date")
            level = int(cell.get("data-level", "0"))
            cell_id = cell.get("id", "")
            tip_text = tooltips.get(cell_id, "") or cell.get_text(" ", strip=True)
            count = _extract_count(tip_text)
            if count == 0 and level > 0:
                count = level
            days[day_str] = {"date": day_str, "level": level, "count": count}
    except ImportError:
        # Regex fallback when BeautifulSoup is not installed locally.
        tip_map = {
            m.group(1): re.sub(r"<[^>]+>", " ", m.group(2)).strip()
            for m in re.finditer(
                r'<tool-tip[^>]*\bfor="([^"]+)"[^>]*>(.*?)</tool-tip>',
                html,
                re.DOTALL,
            )
        }
        for m in re.finditer(r"<td\b([^>]*ContributionCalendar-day[^>]*)>", html):
            attrs = m.group(1)
            d_match = re.search(r'data-date="(\d{4}-\d{2}-\d{2})"', attrs)
            if not d_match:
                continue
            l_match = re.search(r'data-level="(\d)"', attrs)
            id_match = re.search(r'\bid="([^"]+)"', attrs)
            day_str = d_match.group(1)
            level = int(l_match.group(1)) if l_match else 0
            tip_text = tip_map.get(id_match.group(1), "") if id_match else ""
            count = _extract_count(tip_text)
            if count == 0 and level > 0:
                count = level
            days[day_str] = {"date": day_str, "level": level, "count": count}

    return [days[k] for k in sorted(days.keys())]


def compute_stats(days: List[Dict]) -> Tuple[int, int, int]:
    """Return (total_contributions, current_streak, longest_streak)."""
    total = sum(d["count"] for d in days)
    longest = 0
    running = 0
    for d in days:
        if d["count"] > 0 or d["level"] > 0:
            running += 1
            longest = max(longest, running)
        else:
            running = 0

    current = 0
    # Allow today to have 0 commits so far without breaking yesterday's streak.
    idx = len(days) - 1
    if idx >= 0 and days[idx]["count"] == 0 and days[idx]["level"] == 0:
        idx -= 1
    while idx >= 0 and (days[idx]["count"] > 0 or days[idx]["level"] > 0):
        current += 1
        idx -= 1

    return total, current, longest


def generate_sample_days(end_date: Optional[date] = None) -> List[Dict]:
    """Generate a deterministic 53-week sample dataset for offline previews."""
    rng = random.Random(42)
    end = end_date or date.today()
    # Align start to Sunday 52 weeks prior (365-371 days total, matching GitHub's grid).
    days_since_sunday = (end.weekday() + 1) % 7
    start = end - timedelta(weeks=52, days=days_since_sunday)
    total_days = (end - start).days + 1

    days: List[Dict] = []
    for offset in range(total_days):
        cur = start + timedelta(days=offset)
        roll = rng.random()
        if roll < 0.30:
            level, count = 0, 0
        elif roll < 0.58:
            level, count = 1, rng.randint(1, 2)
        elif roll < 0.80:
            level, count = 2, rng.randint(3, 5)
        elif roll < 0.93:
            level, count = 3, rng.randint(6, 9)
        else:
            level, count = 4, rng.randint(10, 16)
        days.append({"date": cur.isoformat(), "level": level, "count": count})
    return days


def save_contributions(username: str, days: List[Dict], output_path: Path) -> Path:
    """Persist structured contribution data and summary stats to JSON."""
    total, current_streak, longest_streak = compute_stats(days)
    payload = {
        "username": username,
        "total_contributions": total,
        "current_streak": current_streak,
        "longest_streak": longest_streak,
        "days": days,
    }
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    return output_path


def parse_args(argv: Optional[list] = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Fetch public GitHub contributions.")
    parser.add_argument("--username", help="GitHub username (overrides config.json).")
    parser.add_argument(
        "--config",
        type=Path,
        default=PROJECT_ROOT / "config.json",
        help="Path to config.json.",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=PROJECT_ROOT / "data" / "contributions.json",
        help="Output JSON path.",
    )
    parser.add_argument(
        "--sample",
        action="store_true",
        help="Generate deterministic sample contribution data for offline testing.",
    )
    return parser.parse_args(argv)


def main() -> None:
    args = parse_args()
    cfg = load_config(args.config)
    username = args.username or cfg.get("github_username", "")

    if args.sample:
        days = generate_sample_days()
        out = save_contributions(username or "sample-user", days, args.output)
        print(f"Sample contributions written to {out}")
        return

    if not username or username == "YOUR_GITHUB_USERNAME":
        raise ValueError(
            "Set your actual GitHub username in config.json or pass --username <user>."
        )

    html = fetch_contributions_html(username)
    days = parse_contributions_html(html)
    if not days:
        raise RuntimeError(
            f"No contribution cells found for GitHub user '{username}'. "
            "Verify the username exists and has a public profile."
        )
    out = save_contributions(username, days, args.output)
    print(f"Fetched {len(days)} days for {username} -> {out}")


if __name__ == "__main__":
    main()
