"""Render an animated 53-week GitHub contribution heatmap SVG."""

import argparse
from datetime import date
import json
from pathlib import Path
from typing import Dict, List, Optional

from svg_utils import PROJECT_ROOT, load_config, terminal_window_frame, xml_escape

MONTH_NAMES = [
    "Jan", "Feb", "Mar", "Apr", "May", "Jun",
    "Jul", "Aug", "Sep", "Oct", "Nov", "Dec",
]


def build_weeks(days: List[Dict]) -> List[List[Optional[Dict]]]:
    """Group sorted daily entries into Sunday-to-Saturday week columns (up to 53)."""
    if not days:
        return []

    weeks: List[List[Optional[Dict]]] = []
    first_dt = date.fromisoformat(days[0]["date"])
    first_dow = (first_dt.weekday() + 1) % 7  # Sunday = 0 .. Saturday = 6

    current_week: List[Optional[Dict]] = [None] * first_dow
    for entry in days:
        current_week.append(entry)
        if len(current_week) == 7:
            weeks.append(current_week)
            current_week = []
    if current_week:
        while len(current_week) < 7:
            current_week.append(None)
        weeks.append(current_week)

    return weeks[-53:]


def render_heatmap_svg(data: Dict, config: dict, output_path: Path) -> Path:
    """Write a self-contained animated SVG of the 53-week contribution calendar."""
    theme = config["theme"]
    levels = theme["heatmap_levels"]
    weeks = build_weeks(data.get("days", []))

    cell = 13
    gap = 4
    step = cell + gap
    grid_x = 52
    grid_y = 74
    right_pad = 22
    width = max(896, grid_x + len(weeks) * step - gap + right_pad)
    footer_y = grid_y + 7 * step + 28
    height = footer_y + 22

    username = data.get("username") or config.get("github_username", "user")
    frame = terminal_window_frame(
        width=width,
        height=height,
        bg=theme["bg"],
        border=theme["border"],
        panel_bg=theme["panel_bg"],
        muted=theme["muted"],
        title=f"{username} — github-contributions",
    )

    month_labels: List[str] = []
    last_month = None
    last_label_x = -100
    for col, week in enumerate(weeks):
        first_valid = next((d for d in week if d is not None), None)
        if not first_valid:
            continue
        dt = date.fromisoformat(first_valid["date"])
        if dt.month != last_month:
            x = grid_x + col * step
            if x - last_label_x >= 32:
                month_labels.append(
                    f'  <text class="label" x="{x}" y="{grid_y - 12}">'
                    f'{MONTH_NAMES[dt.month - 1]}</text>'
                )
                last_label_x = x
            last_month = dt.month

    day_labels = []
    for row_idx, name in ((1, "Mon"), (3, "Wed"), (5, "Fri")):
        y = grid_y + row_idx * step + 10
        day_labels.append(f'  <text class="label" x="20" y="{y}">{name}</text>')

    rects: List[str] = []
    for col, week in enumerate(weeks):
        for row, entry in enumerate(week):
            if entry is None:
                continue
            level = min(len(levels) - 1, max(0, int(entry.get("level", 0))))
            fill = levels[level]
            x = grid_x + col * step
            y = grid_y + row * step
            delay = int((col * 14) + (row * 24))
            tip = xml_escape(f"{entry['date']}: {entry['count']} contributions")
            rects.append(
                f'  <rect class="cell" x="{x}" y="{y}" width="{cell}" height="{cell}" '
                f'rx="3" fill="{fill}" style="animation-delay:{delay}ms">'
                f"<title>{tip}</title></rect>"
            )

    total = data.get("total_contributions", 0)
    cur_streak = data.get("current_streak", 0)
    best_streak = data.get("longest_streak", 0)

    legend_x = width - right_pad - (len(levels) * (cell + 3) + 68)
    legend_items = [
        f'  <text class="label" x="{legend_x}" y="{footer_y}">Less</text>'
    ]
    for idx, color in enumerate(levels):
        lx = legend_x + 32 + idx * (cell + 3)
        legend_items.append(
            f'  <rect x="{lx}" y="{footer_y - 10}" width="{cell}" height="{cell}" '
            f'rx="3" fill="{color}"/>'
        )
    more_x = legend_x + 32 + len(levels) * (cell + 3) + 4
    legend_items.append(
        f'  <text class="label" x="{more_x}" y="{footer_y}">More</text>'
    )

    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" role="img" aria-label="Animated GitHub contribution heatmap">
  <style>
    .label, .stat {{
      font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, "Liberation Mono", monospace;
    }}
    .label {{
      font-size: 10.5px;
      fill: {theme["muted"]};
    }}
    .stat {{
      font-size: 11.5px;
      fill: {theme["text"]};
    }}
    .accent {{
      fill: {theme["accent"]};
      font-weight: 700;
    }}
    .cell {{
      opacity: 0;
      animation: dropIn 320ms cubic-bezier(0.22, 1, 0.36, 1) forwards;
    }}
    @keyframes dropIn {{
      from {{ opacity: 0; transform: translateY(-6px); }}
      to   {{ opacity: 1; transform: translateY(0); }}
    }}
  </style>
{frame}  <text class="stat" x="{grid_x}" y="50"><tspan class="accent">{total:,}</tspan> contributions in the last year</text>
{chr(10).join(month_labels)}
{chr(10).join(day_labels)}
{chr(10).join(rects)}
  <text class="stat" x="{grid_x}" y="{footer_y}">Streak: <tspan class="accent">{cur_streak}d</tspan> current · <tspan class="accent">{best_streak}d</tspan> longest</text>
{chr(10).join(legend_items)}
</svg>
"""
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(svg, encoding="utf-8")
    return output_path


def parse_args(argv: Optional[list] = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Render animated contribution heatmap SVG.")
    parser.add_argument(
        "--input",
        type=Path,
        default=PROJECT_ROOT / "data" / "contributions.json",
        help="Input contributions JSON path.",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=PROJECT_ROOT / "assets" / "contrib-heatmap.svg",
        help="Output SVG path.",
    )
    parser.add_argument(
        "--config",
        type=Path,
        default=PROJECT_ROOT / "config.json",
        help="Path to config.json.",
    )
    return parser.parse_args(argv)


def main() -> None:
    args = parse_args()
    cfg = load_config(args.config)
    with args.input.open("r", encoding="utf-8") as fh:
        data = json.load(fh)
    out = render_heatmap_svg(data=data, config=cfg, output_path=args.output)
    print(f"Heatmap SVG written to {out}")


if __name__ == "__main__":
    main()
