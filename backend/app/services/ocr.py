import io
from pathlib import Path
from threading import BoundedSemaphore

from fastapi import HTTPException
from PIL import Image, ImageOps, UnidentifiedImageError
import pytesseract

from ..config import settings

OCR_SLOTS = BoundedSemaphore(2)


def extract(data):
    if not OCR_SLOTS.acquire(blocking=False):
        raise HTTPException(429, "Screenshot analysis is busy. Try again shortly.")
    try:
        return recognize(data)
    finally:
        OCR_SLOTS.release()


def recognize(data):
    try:
        with Image.open(io.BytesIO(data)) as image:
            if image.format not in {"PNG", "JPEG", "WEBP"}:
                raise HTTPException(415, "Use a PNG, JPEG or WebP screenshot")
            if (
                image.width * image.height > 18_000_000
                or getattr(image, "n_frames", 1) != 1
            ):
                raise HTTPException(413, "Use one image with at most 18 megapixels")
            pixels = ImageOps.exif_transpose(image).convert("L")
            pixels.thumbnail((2400, 3200))
            pixels = ImageOps.autocontrast(pixels)
    except (UnidentifiedImageError, OSError, Image.DecompressionBombError) as exc:
        raise HTTPException(415, "The file could not be read as an image") from exc
    try:
        if settings().tesseract_cmd:
            pytesseract.pytesseract.tesseract_cmd = str(Path(settings().tesseract_cmd))
        text = pytesseract.image_to_string(
            pixels, lang=settings().ocr_languages, config="--psm 11", timeout=15
        )
    except pytesseract.TesseractNotFoundError as exc:
        raise HTTPException(
            503,
            "OCR is unavailable. Install Tesseract and its English and Hindi packs.",
        ) from exc
    except pytesseract.TesseractError as exc:
        raise HTTPException(
            503, "OCR could not run. Check the configured language packs."
        ) from exc
    except RuntimeError as exc:
        raise HTTPException(
            422, "OCR timed out. Try a smaller or clearer image."
        ) from exc
    text = text.strip()
    if not text:
        raise HTTPException(422, "No text was detected. Try a clearer image.")
    return text[:10000].strip()
