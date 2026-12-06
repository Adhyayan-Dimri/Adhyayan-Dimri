"""Prepare a portrait photo for clean ASCII art conversion.

Pipeline (from Avi Vashishta's animated GitHub profile guide):
1. Remove background with `rembg` to isolate the subject.
2. Apply OpenCV CLAHE contrast enhancement for crisp highlights and shadows.
3. Composite onto a pure white background so negative space maps to blanks.
"""

import argparse
from pathlib import Path
from typing import Optional

from PIL import Image, ImageOps

from svg_utils import PROJECT_ROOT


def remove_background(img: Image.Image) -> Image.Image:
    """Remove background with rembg if available, otherwise return RGBA image."""
    try:
        from rembg import remove  # type: ignore

        return remove(img.convert("RGBA"))
    except ImportError as exc:
        raise RuntimeError(
            "rembg is not installed. Install dependencies from requirements.txt "
            "or pass --no-rembg to skip background removal."
        ) from exc


def composite_on_white(rgba: Image.Image) -> Image.Image:
    """Composite an RGBA image onto a solid pure-white canvas."""
    rgba = rgba.convert("RGBA")
    canvas = Image.new("RGBA", rgba.size, (255, 255, 255, 255))
    canvas.paste(rgba, (0, 0), rgba)
    return canvas.convert("L")


def enhance_contrast_clahe(gray: Image.Image, clip_limit: float = 3.0) -> Image.Image:
    """Apply CLAHE via OpenCV when available, falling back to Pillow autocontrast."""
    try:
        import cv2  # type: ignore
        import numpy as np  # type: ignore

        arr = np.array(gray)
        clahe = cv2.createCLAHE(clipLimit=clip_limit, tileGridSize=(8, 8))
        enhanced = clahe.apply(arr)
        return Image.fromarray(enhanced, mode="L")
    except ImportError:
        return ImageOps.autocontrast(gray, cutoff=2)


def crop_to_subject(rgba: Image.Image, pad_ratio: float = 0.06) -> Image.Image:
    """Trim empty transparent margins around the subject with balanced padding."""
    alpha = rgba.split()[-1]
    bbox = alpha.getbbox()
    if not bbox:
        return rgba
    left, top, right, bottom = bbox
    subj_w = right - left
    subj_h = bottom - top
    pad_x = int(subj_w * pad_ratio)
    pad_top = int(subj_h * pad_ratio)
    crop_box = (
        max(0, left - pad_x),
        max(0, top - pad_top),
        min(rgba.width, right + pad_x),
        min(rgba.height, bottom),
    )
    return rgba.crop(crop_box)


def prep_photo(
    input_path: Path,
    output_path: Path,
    skip_rembg: bool = False,
    clip_limit: float = 3.0,
) -> Path:
    """Run full portrait preprocessing and save the resulting grayscale PNG."""
    img = Image.open(input_path)
    img = ImageOps.exif_transpose(img)

    if skip_rembg:
        rgba = img.convert("RGBA")
    else:
        rgba = crop_to_subject(remove_background(img))

    alpha = rgba.split()[-1] if rgba.mode == "RGBA" else None
    gray = composite_on_white(rgba)
    enhanced = enhance_contrast_clahe(gray, clip_limit=clip_limit)

    # Restore pure white outside the subject mask so background stays blank.
    if alpha is not None and not skip_rembg:
        white = Image.new("L", enhanced.size, 255)
        enhanced = Image.composite(enhanced, white, alpha)

    output_path.parent.mkdir(parents=True, exist_ok=True)
    enhanced.save(output_path, format="PNG")
    return output_path


def parse_args(argv: Optional[list] = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Preprocess portrait for ASCII art.")
    parser.add_argument("--input", required=True, type=Path, help="Path to source photo.")
    parser.add_argument(
        "--output",
        type=Path,
        default=PROJECT_ROOT / "data" / "portrait_prepared.png",
        help="Path for prepared grayscale PNG.",
    )
    parser.add_argument(
        "--no-rembg",
        action="store_true",
        help="Skip background removal (use if photo already has a clean white background).",
    )
    parser.add_argument(
        "--clip-limit",
        type=float,
        default=3.0,
        help="CLAHE clip limit for local contrast enhancement.",
    )
    return parser.parse_args(argv)


def main() -> None:
    args = parse_args()
    out = prep_photo(
        input_path=args.input,
        output_path=args.output,
        skip_rembg=args.no_rembg,
        clip_limit=args.clip_limit,
    )
    print(f"Prepared portrait written to {out}")


if __name__ == "__main__":
    main()
