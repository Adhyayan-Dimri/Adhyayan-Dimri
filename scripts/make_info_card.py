"""Generate a structured, neofetch-style animated SVG info card from config.json."""

import argparse
from pathlib import Path
from typing import Dict, List, Optional

from svg_utils import PROJECT_ROOT, load_config, terminal_window_frame, xml_escape


def _normalize_sections(card: Dict) -> List[Dict]:
    """Support grouped `sections` or legacy flat `fields` from config.json."""
    if "sections" in card and card["sections"]:
        return card["sections"]
    fields = card.get("fields", [])
    return [{"title": "INFO", "items": fields}] if fields else []


def render_info_card(config: dict, output_path: Path, width: int = 480) -> Path:
    """Build a standalone neofetch-style terminal info card SVG with staggered animations."""
    theme = config["theme"]
    card = config["info_card"]
    sections = _normalize_sections(card)
    username = config.get("github_username", "user")
    purple = theme.get("accent_purple", "#bc8cff")

    pad_x = 20
    key_x = pad_x
    sep_x = 96
    val_x = 110
    y = 58
    line_step = 20
    section_gap = 12

    frame_elements: List[str] = []
    delay = 0

    prompt = xml_escape(card.get("prompt", f"{username}@github:~$ neofetch"))
    header = xml_escape(card.get("header", username))
    badge = xml_escape(card.get("badge", ""))

    # Prompt line
    frame_elements.append(
        f'  <text class="line" x="{pad_x}" y="{y}" style="animation-delay:{delay}ms">'
        f'<tspan class="accent">❯</tspan> <tspan class="muted">{prompt}</tspan></text>'
    )
    y += 24
    delay += 90

    # Header + optional right-side status pill
    frame_elements.append(
        f'  <text class="line header" x="{pad_x}" y="{y}" style="animation-delay:{delay}ms">'
        f"{header}</text>"
    )
    if badge:
        pill_w = max(92, len(badge) * 7 + 22)
        pill_x = width - pad_x - pill_w
        frame_elements.append(
            f'  <g class="line" style="animation-delay:{delay}ms">'
            f'<rect x="{pill_x}" y="{y - 13}" width="{pill_w}" height="18" rx="9" '
            f'fill="{theme["panel_bg"]}" stroke="{theme["border"]}"/>'
            f'<circle cx="{pill_x + 11}" cy="{y - 4}" r="3" fill="{theme["accent"]}"/>'
            f'<text class="badge" x="{pill_x + 19}" y="{y}">{badge}</text></g>'
        )
    y += 12
    delay += 70

    # Divider line under header
    frame_elements.append(
        f'  <line class="line" x1="{pad_x}" y1="{y}" x2="{width - pad_x}" y2="{y}" '
        f'stroke="{theme["border"]}" style="animation-delay:{delay}ms"/>'
    )
    y += 20
    delay += 70

    # Grouped sections
    for sec_idx, section in enumerate(sections):
        title = xml_escape(str(section.get("title", "")).upper())
        if title:
            frame_elements.append(
                f'  <text class="line sec-title" x="{pad_x}" y="{y}" '
                f'style="animation-delay:{delay}ms">▸ {title}</text>'
            )
            y += 18
            delay += 65

        for item in section.get("items", []):
            key = xml_escape(str(item["key"]))
            val = xml_escape(str(item["value"]))
            key_cls = "key-purple" if sec_idx == 2 else "key"
            frame_elements.append(
                f'  <text class="line" x="{key_x}" y="{y}" style="animation-delay:{delay}ms">'
                f'<tspan class="{key_cls}">{key}</tspan></text>'
            )
            frame_elements.append(
                f'  <text class="line sep" x="{sep_x}" y="{y}" style="animation-delay:{delay}ms">│</text>'
            )
            frame_elements.append(
                f'  <text class="line val" x="{val_x}" y="{y}" style="animation-delay:{delay}ms">{val}</text>'
            )
            y += line_step
            delay += 65

        if sec_idx < len(sections) - 1:
            y += section_gap - 6
            frame_elements.append(
                f'  <line class="line" x1="{pad_x}" y1="{y}" x2="{width - pad_x}" y2="{y}" '
                f'stroke="{theme["border"]}" stroke-opacity="0.45" stroke-dasharray="3 3" '
                f'style="animation-delay:{delay}ms"/>'
            )
            y += 16

    swatch_y = y + 4
    swatch_delay = delay + 60
    palette = ["#ff5f56", "#ffbd2e", "#27c93f", "#58a6ff", "#bc8cff", "#39d353", "#8b949e"]
    swatches = [
        f'    <rect x="{pad_x + i * 24}" y="{swatch_y}" width="18" height="9" rx="2" fill="{color}"/>'
        for i, color in enumerate(palette)
    ]

    cursor_y = swatch_y + 28
    cursor_delay = swatch_delay + 100
    height = cursor_y + 18

    frame = terminal_window_frame(
        width=width,
        height=height,
        bg=theme["bg"],
        border=theme["border"],
        panel_bg=theme["panel_bg"],
        muted=theme["muted"],
        title=f"{username} — neofetch",
    )

    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" role="img" aria-label="Neofetch profile info card">
  <style>
    .line, .cursor, .badge, .sec-title {{
      font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, "Liberation Mono", monospace;
    }}
    .line {{
      font-size: 11.5px;
      opacity: 0;
      animation: fadeLine 240ms ease-out forwards;
    }}
    .header {{
      font-size: 14.5px;
      font-weight: 700;
      fill: {theme["accent"]};
    }}
    .badge {{
      font-size: 10.5px;
      fill: {theme["text"]};
    }}
    .sec-title {{
      font-size: 10px;
      font-weight: 700;
      letter-spacing: 1px;
      fill: {theme["muted"]};
    }}
    .accent     {{ fill: {theme["accent"]}; font-weight: 700; }}
    .muted      {{ fill: {theme["muted"]}; }}
    .sep        {{ fill: {theme["border"]}; }}
    .key        {{ fill: {theme["accent_alt"]}; font-weight: 600; }}
    .key-purple {{ fill: {purple}; font-weight: 600; }}
    .val        {{ fill: {theme["text"]}; }}
    .swatches {{
      opacity: 0;
      animation: fadeLine 260ms ease-out forwards;
      animation-delay: {swatch_delay}ms;
    }}
    .cursor {{
      font-size: 11.5px;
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
{frame}{chr(10).join(frame_elements)}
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
