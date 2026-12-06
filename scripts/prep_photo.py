"""Prepare a portrait photo for recognizable dark-terminal ASCII art.

Pipeline:
1. Remove background with `rembg` to isolate the subject.
2. Detect face (OpenCV Haar cascade) and crop tightly to head + upper shoulders.
3. Apply CLAHE local contrast enhancement so facial features remain crisp.
4. Composite onto a pure BLACK background (0) with foreground floored >= 18 so
   dark-terminal ASCII rendering maps background to spaces and preserves natural
   highlights/shadows without inverting into a photo negative.
"""

import argparse
from pathlib import Path
from typing import Optional

from PIL import Image, ImageEnhance, ImageFilter, ImageOps

from svg_utils import PROJECT_ROOT


def remove_background(img: Image.Image) -> Image.Image:
    """Remove background with rembg if available."""
    try:
        from rembg import remove  # type: ignore

        return remove(img.convert("RGBA"))
    except ImportError as exc:
        raise RuntimeError(
            "rembg is not installed. Install dependencies from requirements.txt "
            "or pass --no-rembg to skip background removal."
        ) from exc


def crop_head_and_shoulders(rgba: Image.Image) -> Image.Image:
    """Crop tightly around the detected face + upper shoulders, or fallback to subject top."""
    alpha = rgba.split()[-1]
    bbox = alpha.getbbox()
    if not bbox:
        return rgba

    try:
        import cv2  # type: ignore
        import numpy as np  # type: ignore

        cascade_cls = getattr(cv2, "CascadeClassifier", None)
        cascades_dir = getattr(getattr(cv2, "data", None), "haarcascades", None)
        if cascade_cls and cascades_dir:
            rgb = np.array(rgba.convert("RGB"))
            gray = cv2.cvtColor(rgb, cv2.COLOR_RGB2GRAY)
            detector = cascade_cls(str(Path(cascades_dir) / "haarcascade_frontalface_default.xml"))
            faces = detector.detectMultiScale(
                gray, scaleFactor=1.1, minNeighbors=5, minSize=(60, 60)
            )
            if len(faces) > 0:
                fx, fy, fw, fh = max(faces, key=lambda f: f[2] * f[3])
                left = max(0, int(fx - fw * 0.72))
                right = min(rgba.width, int(fx + fw * 1.72))
                top = max(0, int(fy - fh * 0.65))
                bottom = min(rgba.height, int(fy + fh * 1.95))
                return rgba.crop((left, top, right, bottom))
    except ImportError:
        pass

    # Fallback: frame head + upper collar tightly (~46% of standing/seated height).
    left, top, right, bottom = bbox
    subj_h = bottom - top
    b_face = min(rgba.height, top + int(subj_h * 0.46))
    t_face = max(0, top - int(subj_h * 0.02))
    band = rgba.crop((left, t_face, right, b_face))
    band_bbox = band.split()[-1].getbbox()
    if not band_bbox:
        return band
    bl, bt, br, bb = band_bbox
    pad_x = max(8, int((br - bl) * 0.04))
    return band.crop((
        max(0, bl - pad_x),
        max(0, bt),
        min(band.width, br + pad_x),
        bb,
    ))


def enhance_contrast_clahe(gray: Image.Image, clip_limit: float = 2.4) -> Image.Image:
    """Apply gentle CLAHE and bilateral smoothing to emphasize eyes, hair, and facial contours."""
    try:
        import cv2  # type: ignore
        import numpy as np  # type: ignore

        arr = np.array(gray)
        smooth = cv2.bilateralFilter(arr, d=5, sigmaColor=35, sigmaSpace=35)
        clahe = cv2.createCLAHE(clipLimit=clip_limit, tileGridSize=(8, 8))
        enhanced = clahe.apply(smooth)
        return Image.fromarray(enhanced, mode="L")
    except ImportError:
        return ImageOps.autocontrast(gray, cutoff=2)


def composite_on_black(gray: Image.Image, alpha: Optional[Image.Image]) -> Image.Image:
    """Place enhanced subject onto pure black background, keeping dark hair distinguishable from bg."""
    if alpha is None:
        return gray
    try:
        import numpy as np  # type: ignore

        g = np.array(gray, dtype=np.float32)
        a = np.array(alpha, dtype=np.float32) / 255.0
        # Keep subject floor slightly above 0 so dark hair remains textured rather than disappearing.
        g_lifted = 22.0 + (g / 255.0) * 233.0
        out = (g_lifted * a).clip(0, 255).astype(np.uint8)
        return Image.fromarray(out, mode="L")
    except ImportError:
        black = Image.new("L", gray.size, 0)
        return Image.composite(gray, black, alpha)


def prep_photo(
    input_path: Path,
    output_path: Path,
    skip_rembg: bool = False,
    clip_limit: float = 2.4,
) -> Path:
    """Run full portrait preprocessing and save the resulting grayscale PNG."""
    img = Image.open(input_path)
    img = ImageOps.exif_transpose(img)

    if skip_rembg:
        rgba = img.convert("RGBA")
    else:
        rgba = crop_head_and_shoulders(remove_background(img))

    alpha = rgba.split()[-1] if (rgba.mode == "RGBA" and not skip_rembg) else None
    gray = rgba.convert("L")
    enhanced = enhance_contrast_clahe(gray, clip_limit=clip_limit)
    enhanced = enhanced.filter(ImageFilter.UnsharpMask(radius=2.0, percent=150, threshold=3))
    enhanced = ImageEnhance.Contrast(enhanced).enhance(1.45)
    final = composite_on_black(enhanced, alpha)

    output_path.parent.mkdir(parents=True, exist_ok=True)
    final.save(output_path, format="PNG")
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
        help="Skip background removal.",
    )
    parser.add_argument(
        "--clip-limit",
        type=float,
        default=2.4,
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
