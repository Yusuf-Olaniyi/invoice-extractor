import json
from pathlib import Path

from datasets import load_dataset

from invoice_extractor.baseline import amounts_in, extract_total
from invoice_extractor.cord import receipt_from_cord

ds = load_dataset("naver-clova-ix/cord-v2", split="test")

labelled = in_ocr = returned = correct = 0
for i, row in enumerate(ds):
    receipt, _ = receipt_from_cord(json.loads(row["ground_truth"])["gt_parse"])
    if receipt.total is None:
        continue  # no label, so nothing to score against
    labelled += 1
    text = Path(f"data/ocr/{i:03d}.txt").read_text(encoding="utf-8")

    if receipt.total in amounts_in(text):
        in_ocr += 1
    guess = extract_total(text)
    if guess is not None:
        returned += 1
        if guess == receipt.total:
            correct += 1

print(f"receipts with a labelled total:  {labelled}")
print(f"OCR ceiling (total is somewhere in the text): {in_ocr} ({in_ocr / labelled:.0%})")
print(f"baseline returned a total:       {returned} ({returned / labelled:.0%})")
print(f"baseline total correct:          {correct} ({correct / labelled:.0%})")
print(f"precision (correct / returned):  {correct / returned:.0%}" if returned else "precision: n/a")