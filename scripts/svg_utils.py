"""Shared SVG helpers for terminal-styled animated GitHub profile assets."""

from html import escape
import json
from pathlib import Path
from typing import Any, Dict

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_CONFIG_PATH = PROJECT_ROOT / "config.json"


def load_config(config_path: Path = DEFAULT_CONFIG_PATH) -> Dict[str, Any]:
    """Load profile configuration from JSON."""
    with config_path.open("r", encoding="utf-8") as fh:
        return json.load(fh)


def xml_escape(text: str) -> str:
    """Escape text for safe inclusion inside SVG elements."""
    return escape(text, quote=True)


def terminal_window_frame(
    width: int,
    height: int,
    bg: str,
    border: str,
    panel_bg: str,
    muted: str,
    title: str = "",
) -> str:
    """Return SVG markup for a macOS/Linux-style terminal window frame."""
    title_el = ""
    if title:
        safe_title = xml_escape(title)
        cx = width // 2
        title_el = (
            f'  <text x="{cx}" y="21" text-anchor="middle" fill="{muted}" '
            f'font-family="ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace" '
            f'font-size="11">{safe_title}</text>\n'
        )
    return (
        f'  <rect x="0.5" y="0.5" width="{width - 1}" height="{height - 1}" '
        f'rx="12" fill="{bg}" stroke="{border}"/>\n'
        f'  <path d="M1 12 A11 11 0 0 1 12 1 H{width - 12} A11 11 0 0 1 {width - 1} 12 '
        f'V34 H1 Z" fill="{panel_bg}"/>\n'
        f'  <line x1="1" y1="34" x2="{width - 1}" y2="34" stroke="{border}"/>\n'
        f'  <circle cx="20" cy="17.5" r="5" fill="#ff5f56"/>\n'
        f'  <circle cx="36" cy="17.5" r="5" fill="#ffbd2e"/>\n'
        f'  <circle cx="52" cy="17.5" r="5" fill="#27c93f"/>\n'
        f"{title_el}"
    )
