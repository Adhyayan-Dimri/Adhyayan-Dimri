"""One-shot builder to regenerate profile SVGs locally."""

import argparse
from pathlib import Path
from typing import Optional

from fetch_contributions import (
    fetch_contributions_html,
    generate_sample_days,
    parse_contributions_html,
    save_contributions,
)
from make_info_card import render_info_card
from prep_photo import prep_photo
from render_ascii_svg import create_sample_portrait, image_to_ascii_lines, render_ascii_svg
from render_heatmap_svg import render_heatmap_svg
from svg_utils import PROJECT_ROOT, load_config

import json
from PIL import Image


def parse_args(argv: Optional[list] = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Build all profile README SVGs.")
    parser.add_argument("--photo", type=Path, help="Path to your raw portrait photo.")
    parser.add_argument("--no-rembg", action="store_true", help="Skip rembg background removal.")
    parser.add_argument("--sample", action="store_true", help="Use sample data if photo/username missing.")
    parser.add_argument("--config", type=Path, default=PROJECT_ROOT / "config.json")
    return parser.parse_args(argv)


def main() -> None:
    args = parse_args()
    cfg = load_config(args.config)

    # 1. Info card
    info_out = render_info_card(cfg, PROJECT_ROOT / "assets" / "info-card.svg")
    print(f"[1/3] {info_out}")

    # 2. ASCII portrait
    prepared_path = PROJECT_ROOT / "data" / "portrait_prepared.png"
    if args.photo:
        prep_photo(args.photo, prepared_path, skip_rembg=args.no_rembg)
        portrait_img = Image.open(prepared_path)
    elif prepared_path.exists():
        portrait_img = Image.open(prepared_path)
    elif args.sample:
        portrait_img = create_sample_portrait()
    else:
        raise FileNotFoundError("Provide --photo <path> or pass --sample.")

    ascii_cfg = cfg["ascii"]
    lines = image_to_ascii_lines(
        portrait_img,
        columns=int(ascii_cfg.get("columns", 64)),
        charset=ascii_cfg.get("charset", " .:-=+*#%@"),
        invert=bool(ascii_cfg.get("invert", False)),
    )
    ascii_out = render_ascii_svg(lines, PROJECT_ROOT / "assets" / "ascii-portrait.svg", cfg)
    print(f"[2/3] {ascii_out}")

    # 3. Contributions heatmap
    contrib_json = PROJECT_ROOT / "data" / "contributions.json"
    username = cfg.get("github_username", "")
    if args.sample or not username or username == "YOUR_GITHUB_USERNAME":
        days = generate_sample_days()
        save_contributions(username if username != "YOUR_GITHUB_USERNAME" else "sample-user", days, contrib_json)
    else:
        html = fetch_contributions_html(username)
        days = parse_contributions_html(html)
        save_contributions(username, days, contrib_json)

    data = json.loads(contrib_json.read_text(encoding="utf-8"))
    heatmap_out = render_heatmap_svg(data, cfg, PROJECT_ROOT / "assets" / "contrib-heatmap.svg")
    print(f"[3/3] {heatmap_out}")


if __name__ == "__main__":
    main()
