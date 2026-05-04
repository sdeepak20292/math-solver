import io
import os
import re

from app.services.preprocess.question_normalizer import (
    collect_normalization_warnings,
    normalize_question_text,
)


def _ocr_score(text: str) -> int:
    score = 0
    if "=" in text:
        score += 6
    if re.search(r"[a-zA-Z]\^\d", text):
        score += 5
    if re.search(r"\d+[a-zA-Z]|[a-zA-Z]\d", text):
        score += 2
    if any(op in text for op in ["+", "-", "*", "/", "(", ")"]):
        score += 2
    score -= text.count(" ")
    return score


def _run_tesseract_ocr(image_bytes: bytes) -> str:
    try:
        from PIL import Image, ImageFilter, ImageOps
        import pytesseract
    except Exception as exc:
        raise RuntimeError(
            "OCR dependencies are not installed. Add pillow and pytesseract to the backend environment."
        ) from exc

    tesseract_cmd = os.environ.get("TESSERACT_CMD", "").strip()
    if tesseract_cmd:
        pytesseract.pytesseract.tesseract_cmd = tesseract_cmd

    try:
        base_image = Image.open(io.BytesIO(image_bytes))
    except Exception as exc:
        raise RuntimeError("Uploaded file is not a readable image.") from exc

    image = base_image.convert("L")
    image = ImageOps.autocontrast(image)
    width, height = image.size
    image = image.resize((max(width * 4, 1), max(height * 4, 1)))
    image = image.filter(ImageFilter.SHARPEN)
    image = image.point(lambda pixel: 255 if pixel > 175 else 0)

    configs = [
        "--oem 3 --psm 7 -c preserve_interword_spaces=1 "
        "-c tessedit_char_whitelist=ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+-=*/().,^: ",
        "--oem 3 --psm 6 -c preserve_interword_spaces=1 "
        "-c tessedit_char_whitelist=ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+-=*/().,^: ",
    ]

    outputs: list[str] = []
    try:
        for config in configs:
            candidate = pytesseract.image_to_string(image, config=config).strip()
            if candidate:
                outputs.append(candidate)
    except pytesseract.pytesseract.TesseractNotFoundError as exc:
        raise RuntimeError(
            "Tesseract OCR is not installed or not configured. Install Tesseract and set TESSERACT_CMD in backend/.env if needed."
        ) from exc
    except Exception as exc:
        raise RuntimeError(f"OCR extraction failed: {exc}") from exc

    if not outputs:
        return ""

    return max(outputs, key=_ocr_score)


def extract_question_from_image(image_bytes: bytes, filename: str) -> dict:
    raw_text = _run_tesseract_ocr(image_bytes)
    normalized_question = normalize_question_text(raw_text)
    warnings = collect_normalization_warnings(raw_text, normalized_question)
    if filename:
        warnings.append(f"Extracted from image: {filename}")
    return {
        "raw_text": raw_text,
        "normalized_question": normalized_question,
        "warnings": warnings,
    }
