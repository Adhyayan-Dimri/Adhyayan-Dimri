"""Convert a prepared grayscale portrait into an animated terminal ASCII SVG."""

import argparse
from pathlib import Path
from typing import List, Optional

from PIL import Image, ImageDraw

from svg_utils import PROJECT_ROOT, load_config, terminal_window_frame, xml_escape


def image_to_ascii_lines(
    image: Image.Image,
    columns: int,
    charset: str,
    invert: bool = False,
) -> List[str]:
    """Map luminance to ASCII characters for dark-background rendering.

    Dark pixels (0, e.g. black background) map to sparse characters/spaces;
    bright pixels (255, e.g. skin highlights) map to dense characters.
    """
    gray = image.convert("L")
    src_w, src_h = gray.size
    char_aspect = 0.50
    rows = max(1, int((src_h / src_w) * columns * char_aspect))
    resized = gray.resize((columns, rows), Image.Resampling.LANCZOS)

    ramp = charset if not invert else charset[::-1]
    max_idx = len(ramp) - 1

    lines: List[str] = []
    pixels = resized.load()
    for y in range(rows):
        row_chars = []
        for x in range(columns):
            lum = pixels[x, y]
            # Treat near-black background as blank space so outer silhouette stays crisp.
            if not invert and lum < 14:
                row_chars.append(" ")
                continue
            brightness = (lum / 255.0) ** 0.85
            idx = min(max_idx, max(0, int(round(brightness * max_idx))))
            row_chars.append(ramp[idx])
        lines.append("".join(row_chars).rstrip())
    return lines


def create_sample_portrait(size: int = 240) -> Image.Image:
    """Create a clean silhouette placeholder image on black for offline verification."""
    img = Image.new("L", (size, size), 0)
    draw = ImageDraw.Draw(img)
    draw.ellipse((78, 34, 162, 118), fill=210)
    draw.chord((36, 124, 204, 250), start=180, end=360, fill=170)
    draw.ellipse((94, 54, 146, 102), fill=120)
    return img


def render_ascii_svg(
    lines: List[str],
    output_path: Path,
    config: dict,
    width: int = 560,
) -> Path:
    """Write a self-contained SVG that types/prints ASCII rows top-to-bottom."""
    theme = config["theme"]
    ascii_cfg = config["ascii"]
    font_size = float(ascii_cfg.get("font_size", 6.5))
    row_delay_ms = int(ascii_cfg.get("row_delay_ms", 16))
    line_height = round(font_size * 1.20, 2)
    ascii_fg = theme.get("ascii_fg", theme["accent"])

    pad_x = 40
    top_y = 56
    bottom_pad = 42
    height = int(top_y + len(lines) * line_height + bottom_pad)
    username = config.get("github_username", "user")

    frame = terminal_window_frame(
        width=width,
        height=height,
        bg=theme["bg"],
        border=theme["border"],
        panel_bg=theme["panel_bg"],
        muted=theme["muted"],
    )

    text_rows = []
    for idx, line in enumerate(lines):
        y = round(top_y + 18 + idx * line_height, 2)
        delay = idx * row_delay_ms
        content = xml_escape(line) if line else " "
        text_rows.append(
            f'  <text class="row" x="{pad_x}" y="{y}" xml:space="preserve" '
            f'style="animation-delay:{delay}ms">{content}</text>'
        )

    cursor_y = round(top_y + 18 + len(lines) * line_height + 4, 2)
    cursor_delay = len(lines) * row_delay_ms
    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" role="img" aria-labelledby="title desc">
  <title id="title">Adhyayan Dimri — ASCII portrait</title>
  <desc id="desc">A portrait rendered as animated terminal characters, framed as a custom visual identity panel.</desc>
  <defs>
    <linearGradient id="portraitInk" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0" stop-color="{theme["accent"]}"/>
      <stop offset="1" stop-color="{ascii_fg}"/>
    </linearGradient>
    <radialGradient id="portraitGlow">
      <stop offset="0" stop-color="{theme["accent"]}" stop-opacity=".12"/>
      <stop offset="1" stop-color="{theme["accent"]}" stop-opacity="0"/>
    </radialGradient>
  </defs>
  <style>
    .cmd, .row, .cursor, .caption {{
      font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, "Liberation Mono", monospace;
    }}
    .cmd {{
      font-size: 11px;
      fill: {theme["muted"]};
    }}
    .prompt {{
      fill: {theme["accent"]};
    }}
    .caption {{
      font-size: 9px;
      fill: {theme["muted"]};
      letter-spacing: 1px;
    }}
    .row {{
      font-size: {font_size}px;
      fill: url(#portraitInk);
      opacity: 0;
      animation: typeRow 120ms ease-out forwards;
    }}
    .cursor {{
      font-size: 11px;
      fill: {theme["accent"]};
      opacity: 0;
      animation: blink 1s step-end infinite;
      animation-delay: {cursor_delay}ms;
    }}
    @keyframes typeRow {{
      from {{ opacity: 0; transform: translateX(-4px); }}
      to   {{ opacity: 1; transform: translateX(0); }}
    }}
    @keyframes blink {{
      0%, 49% {{ opacity: 1; }}
      50%, 100% {{ opacity: 0; }}
    }}
  </style>
{frame}  <ellipse cx="{width / 2}" cy="{height / 2}" rx="{width * .42}" ry="{height * .39}" fill="url(#portraitGlow)"/>
  <text class="cmd" x="{pad_x}" y="52"><tspan class="prompt">❯</tspan> portrait.render --mode=ascii --columns={len(lines[0]) if lines else 0}</text>
{chr(10).join(text_rows)}
  <text class="cursor" x="{pad_x}" y="{cursor_y}">█</text>
  <text class="caption" x="{width - pad_x}" y="{height - 12}" text-anchor="end">PIXELS → CHARACTERS / PROFILE ID 01</text>
</svg>
"""
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(svg, encoding="utf-8")
    return output_path


def parse_args(argv: Optional[list] = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Render ASCII art SVG from prepared portrait.")
    parser.add_argument(
        "--input",
        type=Path,
        default=PROJECT_ROOT / "data" / "portrait_prepared.png",
        help="Path to prepared grayscale PNG.",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=PROJECT_ROOT / "assets" / "ascii-portrait.svg",
        help="Output SVG file path.",
    )
    parser.add_argument(
        "--config",
        type=Path,
        default=PROJECT_ROOT / "config.json",
        help="Path to config.json.",
    )
    parser.add_argument(
        "--sample",
        action="store_true",
        help="Generate a placeholder silhouette SVG if no portrait photo is provided yet.",
    )
    return parser.parse_args(argv)


def main() -> None:
    args = parse_args()
    cfg = load_config(args.config)
    ascii_cfg = cfg["ascii"]

    if args.sample or not args.input.exists():
        if not args.sample:
            raise FileNotFoundError(
                f"Prepared portrait not found at {args.input}. "
                "Run prep_photo.py first or pass --sample for a placeholder."
            )
        img = create_sample_portrait()
    else:
        img = Image.open(args.input)

    lines = image_to_ascii_lines(
        image=img,
        columns=int(ascii_cfg.get("columns", 92)),
        charset=ascii_cfg.get(
            "charset",
            " .'`^\",:;Il!i><~+_-?][}{1)(|/tfjrxnuvczXYUJCLQ0OZmwqpdbkhao*#MW&8%B@$",
        ),
        invert=bool(ascii_cfg.get("invert", False)),
    )
    out = render_ascii_svg(lines=lines, output_path=args.output, config=cfg)
    print(f"ASCII portrait SVG written to {out}")


if __name__ == "__main__":
    main()
