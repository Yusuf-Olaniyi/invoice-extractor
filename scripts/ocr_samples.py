from pathlib import Path

import pytesseract
from PIL import Image

for path in sorted(Path("data/samples").glob("receipt_*.png")):
    text = pytesseract.image_to_string(Image.open(path))
    print(f"===== {path.name} =====")
    print(text)