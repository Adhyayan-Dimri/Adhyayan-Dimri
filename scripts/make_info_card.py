"""Generate a neofetch-style animated SVG info card from config.json."""

import argparse
from pathlib import Path
from typing import Optional

from svg_utils import PROJECT_ROOT, load_config, terminal_window_frame, xml_escape


def render_info_card(config: dict, output_path: Path, width: int = 460) -> Path:
    """Build a standalone neofetch-style terminal info card SVG with line-by-line fade-in."""
    theme = config["theme"]
    card = config["info_card"]
    fields = card.get("fields", [])
    username = config.get("github_username", "user")

    pad_x = 20
    start_y = 60
    line_step = 24
    # Reserve space for prompt, header, separator, fields, palette swatches, and bottom padding.
    total_lines = 3 + len(fields) + 2
    height = max(280, start_y + total_lines * line_step + 16)

    frame = terminal_window_frame(
        width=width,
        height=height,
        bg=theme["bg"],
        border=theme["border"],
        panel_bg=theme["panel_bg"],
        muted=theme["muted"],
        title=f"{username} — neofetch",
    )

    prompt = xml_escape(card.get("prompt", f"{username}@github:~$ neofetch"))
    header = xml_escape(card.get("header", username))
    divider = "─" * max(12, min(36, len(card.get("header", username)) + 6))

    rows_svg = [
        f'  <text class="line" x="{pad_x}" y="{start_y}" style="animation-delay:0ms">'
        f'<tspan class="accent">❯</tspan> <tspan class="muted">{prompt}</tspan></text>',
        f'  <text class="line header" x="{pad_x}" y="{start_y + line_step}" '
        f'style="animation-delay:110ms">{header}</text>',
        f'  <text class="line muted" x="{pad_x}" y="{start_y + line_step * 2}" '
        f'style="animation-delay:200ms">{divider}</text>',
    ]

    for idx, item in enumerate(fields):
        y = start_y + line_step * (3 + idx)
        delay = 280 + idx * 95
        key = xml_escape(str(item["key"]))
        val = xml_escape(str(item["value"]))
        rows_svg.append(
            f'  <text class="line" x="{pad_x}" y="{y}" style="animation-delay:{delay}ms">'
            f'<tspan class="key">{key}:</tspan> <tspan class="val">{val}</tspan></text>'
        )

    swatch_y = start_y + line_step * (3 + len(fields)) + 8
    swatch_delay = 280 + len(fields) * 95 + 80
    palette = ["#ff5f56", "#ffbd2e", "#27c93f", "#58a6ff", "#bc8cff", "#39d353", "#8b949e"]
    swatches = []
    for i, color in enumerate(palette):
        sx = pad_x + i * 24
        swatches.append(
            f'    <rect x="{sx}" y="{swatch_y}" width="18" height="10" rx="2" fill="{color}"/>'
        )

    cursor_y = swatch_y + 34
    cursor_delay = swatch_delay + 120

    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" role="img" aria-label="Neofetch profile info card">
  <style>
    .line, .cursor {{
      font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, "Liberation Mono", monospace;
      font-size: 12px;
    }}
    .line {{
      opacity: 0;
      animation: fadeLine 260ms ease-out forwards;
    }}
    .header {{
      font-size: 14px;
      font-weight: 700;
      fill: {theme["accent"]};
    }}
    .accent {{ fill: {theme["accent"]}; font-weight: 700; }}
    .muted  {{ fill: {theme["muted"]}; }}
    .key    {{ fill: {theme["accent_alt"]}; font-weight: 600; }}
    .val    {{ fill: {theme["text"]}; }}
    .swatches {{
      opacity: 0;
      animation: fadeLine 300ms ease-out forwards;
      animation-delay: {swatch_delay}ms;
    }}
    .cursor {{
      fill: {theme["accent"]};
      opacity: 0;
      animation: blink 1s step-end infinite;
      animation-delay: {cursor_delay}ms;
    }}
    @keyframes fadeLine {{
      from {{ opacity: 0; transform: translateY(4px); }}
      to   {{ opacity: 1; transform: translateY(0); }}
    }}
    @keyframes blink {{
      0%, 49% {{ opacity: 1; }}
      50%, 100% {{ opacity: 0; }}
    }}
  </style>
{frame}{chr(10).join(rows_svg)}
  <g class="swatches">
{chr(10).join(swatches)}
  </g>
  <text class="cursor" x="{pad_x}" y="{cursor_y}">❯ █</text>
</svg>
"""
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(svg, encoding="utf-8")
    return output_path


def parse_args(argv: Optional[list] = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Generate neofetch SVG info card.")
    parser.add_argument(
        "--config",
        type=Path,
        default=PROJECT_ROOT / "config.json",
        help="Path to config.json.",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=PROJECT_ROOT / "assets" / "info-card.svg",
        help="Output SVG path.",
    )
    return parser.parse_args(argv)


def main() -> None:
    args = parse_args()
    cfg = load_config(args.config)
    out = render_info_card(config=cfg, output_path=args.output)
    print(f"Info card SVG written to {out}")


if __name__ == "__main__":
    main()
