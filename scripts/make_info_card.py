"""Generate an animated, neofetch-inspired profile dashboard SVG."""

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


def render_info_card(config: dict, output_path: Path, width: int = 880) -> Path:
    """Render a two-panel terminal dashboard with profile, stack, and shipped work."""
    theme = config["theme"]
    card = config["info_card"]
    sections = _normalize_sections(card)
    profile = sections[0] if len(sections) > 0 else {"title": "PROFILE", "items": []}
    stack = sections[1] if len(sections) > 1 else {"title": "STACK", "items": []}
    shipped = sections[2] if len(sections) > 2 else {"title": "BUILDS", "items": []}

    height = 500
    pad = 20
    purple = theme.get("accent_purple", "#bc8cff")
    green = theme["accent"]
    blue = theme["accent_alt"]
    panel_x, panel_y, panel_gap = 20, 156, 14
    left_w = 407
    right_x = panel_x + left_w + panel_gap
    right_w = width - right_x - panel_x
    panel_h = 308

    header = xml_escape(card.get("header", config.get("github_username", "Developer")))
    prompt = xml_escape(card.get("prompt", "user@github:~$ neofetch"))
    badge = xml_escape(card.get("badge", ""))
    subtitle = xml_escape(card.get("subtitle", "APPLIED AI · EDGE VISION · AGENT SYSTEMS"))

    elements: List[str] = []
    elements.append(
        f'<text class="prompt" x="{pad}" y="57"><tspan class="accent">❯</tspan> {prompt}</text>'
    )
    elements.append(f'<text class="name" x="{pad}" y="103">{header}</text>')
    elements.append(f'<text class="subtitle" x="{pad + 2}" y="127">{subtitle}</text>')

    # Small three-node build loop echoes the profile banner and gives the header motion.
    loop_x = right_x + 48
    loop_y = 76
    loop_end = width - 42
    elements.append(
        f'<text class="micro" x="{loop_x}" y="53">THE BUILD LOOP</text>'
    )
    elements.append(
        f'<path d="M{loop_x + 8} {loop_y} H{loop_end - 8}" stroke="url(#signal)" '
        'stroke-width="2" opacity=".8"/>'
    )
    loop_labels = [("SEE", loop_x + 8, green), ("REASON", (loop_x + loop_end) / 2, "#59dce3"), ("SHIP", loop_end - 8, purple)]
    for idx, (label, cx, color) in enumerate(loop_labels):
        elements.append(f'<circle class="node" style="animation-delay:{idx * 140}ms" cx="{cx}" cy="{loop_y}" r="6" fill="{color}"/>')
        elements.append(f'<circle cx="{cx}" cy="{loop_y}" r="12" fill="none" stroke="{color}" stroke-opacity=".32"/>')
        elements.append(f'<text class="loop-label" x="{cx}" y="{loop_y + 25}" text-anchor="middle">{label}</text>')

    if badge:
        pill_w = max(118, len(badge) * 7 + 27)
        pill_x = width - pad - pill_w
        elements.append(f'<rect x="{pill_x}" y="112" width="{pill_w}" height="24" rx="12" fill="{theme["panel_bg"]}" stroke="{theme["border"]}"/>')
        elements.append(f'<circle cx="{pill_x + 13}" cy="124" r="4" fill="{green}"/>')
        elements.append(f'<text class="badge" x="{pill_x + 23}" y="128">{badge}</text>')

    # Two panels retain the familiar terminal feel while making each section easier to scan.
    elements.append(f'<rect class="panel" x="{panel_x}" y="{panel_y}" width="{left_w}" height="{panel_h}" rx="11"/>')
    elements.append(f'<rect class="panel" x="{right_x}" y="{panel_y}" width="{right_w}" height="{panel_h}" rx="11"/>')

    def section_heading(title: str, x: int, y: int, number: str) -> None:
        elements.append(f'<text class="index" x="{x}" y="{y}">{number}</text>')
        elements.append(f'<text class="section-title" x="{x + 27}" y="{y}">{xml_escape(title.upper())}</text>')

    section_heading(str(profile.get("title", "PROFILE")), panel_x + 17, panel_y + 29, "01")
    elements.append(f'<line class="rule" x1="{panel_x + 16}" y1="{panel_y + 41}" x2="{panel_x + left_w - 16}" y2="{panel_y + 41}"/>')
    profile_items = profile.get("items", [])
    for idx, item in enumerate(profile_items[:4]):
        y = panel_y + 68 + idx * 23
        delay = idx * 65
        elements.append(f'<text class="key" style="animation-delay:{delay}ms" x="{panel_x + 18}" y="{y}">{xml_escape(str(item["key"]).upper())}</text>')
        elements.append(f'<text class="value" style="animation-delay:{delay + 35}ms" x="{panel_x + 112}" y="{y}">{xml_escape(str(item["value"]))}</text>')

    stack_y = panel_y + 174
    section_heading(str(stack.get("title", "STACK")), panel_x + 17, stack_y, "02")
    elements.append(f'<line class="rule" x1="{panel_x + 16}" y1="{stack_y + 12}" x2="{panel_x + left_w - 16}" y2="{stack_y + 12}"/>')
    for idx, item in enumerate(stack.get("items", [])[:3]):
        y = stack_y + 39 + idx * 25
        elements.append(f'<text class="key" x="{panel_x + 18}" y="{y}">{xml_escape(str(item["key"]).upper())}</text>')
        elements.append(f'<text class="value" x="{panel_x + 112}" y="{y}">{xml_escape(str(item["value"]))}</text>')

    section_heading(str(shipped.get("title", "BUILDS")), right_x + 17, panel_y + 29, "03")
    elements.append(f'<text class="micro" x="{right_x + right_w - 17}" y="{panel_y + 29}" text-anchor="end">SELECTED SYSTEMS</text>')
    elements.append(f'<line class="rule" x1="{right_x + 16}" y1="{panel_y + 41}" x2="{right_x + right_w - 16}" y2="{panel_y + 41}"/>')
    accents = [green, "#59dce3", purple, "#ffbd2e"]
    for idx, item in enumerate(shipped.get("items", [])[:4]):
        row_y = panel_y + 68 + idx * 54
        name = xml_escape(str(item["key"]).upper())
        desc = xml_escape(str(item["value"]))
        color = accents[idx % len(accents)]
        delay = idx * 80
        elements.append(f'<rect class="build-marker" style="animation-delay:{delay}ms" x="{right_x + 18}" y="{row_y - 12}" width="3" height="28" rx="1.5" fill="{color}"/>')
        elements.append(f'<text class="build-name" style="animation-delay:{delay + 25}ms" x="{right_x + 31}" y="{row_y}">{name}</text>')
        elements.append(f'<text class="build-desc" style="animation-delay:{delay + 50}ms" x="{right_x + 31}" y="{row_y + 18}">{desc}</text>')
        if idx < min(3, len(shipped.get("items", [])) - 1):
            elements.append(f'<line class="dash-rule" x1="{right_x + 31}" y1="{row_y + 32}" x2="{right_x + right_w - 17}" y2="{row_y + 32}"/>')

    # A clean footer works as a final line in the faux terminal session.
    footer_y = panel_y + panel_h + 20
    elements.append(f'<text class="footer-label" x="{pad}" y="{footer_y}">PROFILE BUILD</text>')
    elements.append(f'<text class="footer-value" x="{pad + 105}" y="{footer_y}">LOCAL AI · USEFUL SYSTEMS · HONEST EVALUATION</text>')
    elements.append(f'<circle class="cursor" cx="{width - 26}" cy="{footer_y - 4}" r="4"/>')

    frame = terminal_window_frame(
        width=width,
        height=height,
        bg=theme["bg"],
        border=theme["border"],
        panel_bg=theme["panel_bg"],
        muted=theme["muted"],
    )
    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" role="img" aria-labelledby="title desc">
  <title id="title">Adhyayan Dimri — profile terminal</title>
  <desc id="desc">Neofetch-inspired dashboard showing profile, engineering toolkit, and selected AI systems.</desc>
  <defs>
    <linearGradient id="signal" x1="0" x2="1"><stop stop-color="{green}"/><stop offset=".52" stop-color="#59dce3"/><stop offset="1" stop-color="{purple}"/></linearGradient>
    <radialGradient id="ambient"><stop stop-color="{green}" stop-opacity=".12"/><stop offset="1" stop-color="{green}" stop-opacity="0"/></radialGradient>
  </defs>
  <style>
    text {{ font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, "Liberation Mono", monospace; }}
    .prompt {{ font-size:11px; fill:{theme["muted"]}; }}
    .accent {{ fill:{green}; font-weight:700; }}
    .name {{ font-family:Arial,Helvetica,sans-serif; font-weight:700; font-size:30px; letter-spacing:-.8px; fill:{theme["text"]}; }}
    .subtitle {{ font-size:10px; letter-spacing:1.4px; fill:{theme["muted"]}; }}
    .micro,.footer-label {{ font-size:9px; letter-spacing:1.25px; fill:{theme["muted"]}; }}
    .loop-label {{ font-size:9px; letter-spacing:1px; fill:{theme["text"]}; }}
    .badge {{ font-size:10px; fill:{theme["text"]}; }}
    .panel {{ fill:{theme["panel_bg"]}; stroke:{theme["border"]}; }}
    .index {{ font-size:10px; fill:{green}; font-weight:700; }}
    .section-title {{ font-size:10px; fill:{theme["text"]}; font-weight:700; letter-spacing:1px; }}
    .rule {{ stroke:{theme["border"]}; stroke-width:1; }}
    .dash-rule {{ stroke:{theme["border"]}; stroke-width:1; stroke-dasharray:2 4; opacity:.7; }}
    .key {{ font-size:9px; fill:{blue}; font-weight:700; letter-spacing:.5px; }}
    .value {{ font-size:10px; fill:{theme["text"]}; }}
    .build-name {{ font-size:11px; fill:{theme["text"]}; font-weight:700; letter-spacing:.8px; }}
    .build-desc {{ font-size:10px; fill:{theme["muted"]}; }}
    .footer-value {{ font-size:9px; fill:{theme["text"]}; letter-spacing:.6px; }}
    .node {{ transform-box:fill-box; transform-origin:center; animation:pulse 2.4s ease-in-out infinite; }}
    .build-marker,.build-name,.build-desc,.value {{ opacity:0; animation:appear 280ms ease-out forwards; }}
    .cursor {{ fill:{green}; animation:blink 1s step-end infinite; }}
    @keyframes appear {{ from {{ opacity:0; transform:translateY(3px); }} to {{ opacity:1; transform:translateY(0); }} }}
    @keyframes blink {{ 0%,49% {{ opacity:1; }} 50%,100% {{ opacity:0; }} }}
    @keyframes pulse {{ 0%,100% {{ opacity:1; }} 50% {{ opacity:.55; }} }}
  </style>
{frame}{chr(10).join(elements)}
</svg>
"""
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(svg, encoding="utf-8")
    return output_path


def parse_args(argv: Optional[list] = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Generate animated neofetch profile card.")
    parser.add_argument("--config", type=Path, default=PROJECT_ROOT / "config.json", help="Path to config.json.")
    parser.add_argument("--output", type=Path, default=PROJECT_ROOT / "assets" / "info-card.svg", help="Output SVG path.")
    return parser.parse_args(argv)


def main() -> None:
    args = parse_args()
    cfg = load_config(args.config)
    out = render_info_card(config=cfg, output_path=args.output)
    print(f"Profile dashboard SVG written to {out}")


if __name__ == "__main__":
    main()
