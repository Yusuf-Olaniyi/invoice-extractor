from pathlib import Path

import pytesseract
from datasets import load_dataset

OUT = Path("data/ocr")
OUT.mkdir(parents=True, exist_ok=True)

ds = load_dataset("naver-clova-ix/cord-v2", split="test")
for i, row in enumerate(ds):
    path = OUT / f"{i:03d}.txt"
    if path.exists():
        continue  # already done: OCR is the slow step, so never repeat it
    path.write_text(pytesseract.image_to_string(row["image"]), encoding="utf-8")
    print(f"OCR {i + 1}/{len(ds)}")