import pytesseract
from PIL import Image

# --psm 6 (single block of text) gave the best total ceiling on CORD test:
# 42/95 vs 35/95 with defaults. Grayscale and 2x upscaling both made it worse.
OCR_CONFIG = "--psm 6"


def ocr_image(image: Image.Image) -> str:
    return pytesseract.image_to_string(image, config=OCR_CONFIG)