import io
import os

import pytest
from PIL import Image, ImageDraw, ImageFont

from app.services import ocr


def test_tesseract_analyzes_screenshot(client):
    try:
        languages = ocr.pytesseract.get_languages() if ocr.pytesseract else []
    except (ocr.pytesseract.TesseractNotFoundError, ocr.pytesseract.TesseractError):
        languages = []
    if not {"eng", "hin"}.issubset(languages):
        message = "Tesseract with English and Hindi language packs is required"
        if os.environ.get("REQUIRE_TESSERACT") == "1":
            pytest.fail(message)
        pytest.skip(message)

    image = Image.new("RGB", (1100, 130), "white")
    font = ImageFont.load_default(size=44)
    ImageDraw.Draw(image).text(
        (25, 32), "Urgent: send your OTP now.", fill="black", font=font
    )
    buffer = io.BytesIO()
    image.save(buffer, format="PNG")

    response = client.post(
        "/api/analyze/screenshot",
        files={"file": ("ocr-demo.png", buffer.getvalue(), "image/png")},
        data={"language": "hi"},
    )
    assert response.status_code == 200, response.text
    outcome = response.json()
    assert outcome["kind"] == "screenshot"
    assert "send your otp" in outcome["text"].lower()
    assert outcome["language"] == "hi"
    assert outcome["verdict"] in {"Suspicious", "Dangerous"}
