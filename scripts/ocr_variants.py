import json
from pathlib import Path

import pytesseract
from datasets import load_dataset
from PIL import Image, ImageOps

from invoice_extractor.baseline import amounts_in
from invoice_extractor.cord import receipt_from_cord


def raw(img):
    return img


def gray2x(img):
    g = ImageOps.grayscale(img)
    return g.resize((g.width * 2, g.height * 2), Image.Resampling.LANCZOS)

def gray(img):
    return ImageOps.grayscale(img)

VARIANTS = {
    "raw": (raw, ""),
    "psm6": (raw, "--psm 6"),
    "gray2x_psm6": (gray2x, "--psm 6"),
    "gray_psm6": (gray, "--psm 6"),   # grayscale only: was the enlargement the problem?
    "psm4": (raw, "--psm 4"),         # "a single column of text in varying sizes", which describes a receipt
}

ds = load_dataset("naver-clova-ix/cord-v2", split="test")
totals = []
for row in ds:
    receipt, _ = receipt_from_cord(json.loads(row["ground_truth"])["gt_parse"])
    totals.append(receipt.total)

for name, (prep, config) in VARIANTS.items():
    out = Path(f"data/ocr_{name}")
    out.mkdir(parents=True, exist_ok=True)
    hits = labelled = 0
    for i, row in enumerate(ds):
        path = out / f"{i:03d}.txt"
        if not path.exists():
            text = pytesseract.image_to_string(prep(row["image"]), config=config)
            path.write_text(text, encoding="utf-8")
        if totals[i] is None:
            continue
        labelled += 1
        if totals[i] in amounts_in(path.read_text(encoding="utf-8")):
            hits += 1
    print(f"{name:14} OCR ceiling for totals: {hits}/{labelled} ({hits / labelled:.0%})")