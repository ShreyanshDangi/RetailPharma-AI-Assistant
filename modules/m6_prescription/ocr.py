"""
modules/m6_prescription/ocr.py
================================
Extracts raw text from prescription images using Tesseract OCR.

Tesseract handles printed prescriptions well.
Gemini (in extractor.py) then intelligently parses the raw text.

Windows install (your machine):
  1. Download from: https://github.com/UB-Mannheim/tesseract/wiki
  2. Install to: C:/Program Files/Tesseract-OCR/
  3. The code below auto-detects this path on Windows.

Linux install:
  sudo apt-get install tesseract-ocr tesseract-ocr-hin

Called by:
  modules/m6_prescription/checker.py → process_prescription()
"""

import os
import sys
import pytesseract
from PIL import Image, ImageEnhance, ImageFilter
from modules.m6_prescription.models import OCRResult

# ── Windows path auto-detection ───────────────────────────────
if sys.platform == "win32":
    TESSERACT_PATHS = [
        r"C:\Program Files\Tesseract-OCR\tesseract.exe",
        r"C:\Program Files (x86)\Tesseract-OCR\tesseract.exe",
        r"C:\Users\{}\AppData\Local\Tesseract-OCR\tesseract.exe".format(
            os.environ.get("USERNAME", "")
        ),
    ]
    for path in TESSERACT_PATHS:
        if os.path.exists(path):
            pytesseract.pytesseract.tesseract_cmd = path
            break


# ─────────────────────────────────────────────────────────────
# IMAGE PRE-PROCESSING — improves OCR accuracy on phone photos
# ─────────────────────────────────────────────────────────────

def _preprocess_image(image: Image.Image) -> Image.Image:
    """
    Pre-process a prescription image to improve OCR accuracy.

    Steps:
      1. Convert to RGB (handles PNG with alpha channel)
      2. Resize to at least 1200px wide (too small = bad OCR)
      3. Convert to greyscale
      4. Increase contrast
      5. Sharpen
      6. Apply slight noise reduction

    These steps are especially important for phone photos of prescriptions.
    """
    # Convert to RGB
    if image.mode != "RGB":
        image = image.convert("RGB")

    # Resize if too small
    w, h = image.size
    if w < 1200:
        scale = 1200 / w
        image = image.resize((int(w * scale), int(h * scale)), Image.LANCZOS)

    # Greyscale
    image = image.convert("L")

    # Boost contrast
    image = ImageEnhance.Contrast(image).enhance(2.0)

    # Sharpen
    image = image.filter(ImageFilter.SHARPEN)

    return image


# ─────────────────────────────────────────────────────────────
# MAIN OCR FUNCTION
# ─────────────────────────────────────────────────────────────

def extract_text_from_image(image_path: str) -> OCRResult:
    """
    Extract raw text from a prescription image using Tesseract OCR.

    Tries two OCR passes:
      Pass 1: English + Hindi combined (handles mixed prescriptions)
      Pass 2: English only (fallback if Hindi model not installed)

    Args:
        image_path: Path to the saved prescription image

    Returns:
        OCRResult with raw_text and quality indicators

    Called by:
        checker.py → process_prescription()

    Example:
        result = extract_text_from_image("data/prescriptions/rx_001.jpg")
        print(result.raw_text)
        # "Tab. Azithral 500mg 1-0-1 x 5 days
        #  Cap. Omez 20mg 1-0-0 x 7 days"
    """
    if not os.path.exists(image_path):
        return OCRResult(
            raw_text    = "",
            confidence  = 0.0,
            word_count  = 0,
            is_readable = False,
            warning     = f"Image file not found: {image_path}",
        )

    try:
        image = Image.open(image_path)
        image = _preprocess_image(image)

        # ── Pass 1: English + Hindi ───────────────────────────
        # --oem 3 = best OCR engine
        # --psm 6 = assume uniform block of text (good for prescriptions)
        config = "--oem 3 --psm 6"

        try:
            text = pytesseract.image_to_string(image, lang="eng+hin", config=config)
        except pytesseract.TesseractError:
            # Hindi language pack not installed — fall back to English only
            text = pytesseract.image_to_string(image, lang="eng", config=config)

        # ── Get confidence score ──────────────────────────────
        try:
            data       = pytesseract.image_to_data(image, output_type=pytesseract.Output.DICT)
            confs      = [int(c) for c in data["conf"] if str(c).isdigit() and int(c) > 0]
            confidence = sum(confs) / len(confs) if confs else 0.0
        except Exception:
            confidence = 50.0   # assume medium confidence if can't calculate

        # ── Clean up text ─────────────────────────────────────
        text       = text.strip()
        word_count = len(text.split()) if text else 0
        is_readable = word_count >= 3   # at least 3 words for it to be useful

        warning = ""
        if confidence < 40:
            warning = "Low OCR confidence — image may be blurry. Results may be inaccurate."
        elif word_count < 3:
            warning = "Very little text extracted. Please upload a clearer image."

        return OCRResult(
            raw_text    = text,
            confidence  = round(confidence, 1),
            word_count  = word_count,
            is_readable = is_readable,
            warning     = warning,
        )

    except Exception as e:
        return OCRResult(
            raw_text    = "",
            confidence  = 0.0,
            word_count  = 0,
            is_readable = False,
            warning     = f"OCR failed: {str(e)}. Make sure Tesseract is installed.",
        )


# ─────────────────────────────────────────────────────────────
# QUICK MANUAL TEST
# ─────────────────────────────────────────────────────────────

if __name__ == "__main__":
    import sys
    sys.path.insert(0, ".")

    print("── M6 OCR Test ────────────────────────────────────────")

    # Test with a sample image if provided as argument
    if len(sys.argv) > 1:
        path = sys.argv[1]
        print(f"Testing with: {path}")
        result = extract_text_from_image(path)
        print(f"\nOCR Result:")
        print(f"  Confidence : {result.confidence}%")
        print(f"  Word count : {result.word_count}")
        print(f"  Readable   : {result.is_readable}")
        if result.warning:
            print(f"  Warning    : {result.warning}")
        print(f"\nExtracted text:")
        print("-" * 50)
        print(result.raw_text)
    else:
        # Test Tesseract installation
        try:
            version = pytesseract.get_tesseract_version()
            print(f"Tesseract version: {version}")
            print("Tesseract is installed and working.")
        except Exception as e:
            print(f"Tesseract NOT found: {e}")
            print()
            print("Install instructions:")
            print("  Windows: https://github.com/UB-Mannheim/tesseract/wiki")
            print("  Linux  : sudo apt-get install tesseract-ocr tesseract-ocr-hin")
            print()
            print("After installing, re-run: python -m modules.m6_prescription.ocr")
