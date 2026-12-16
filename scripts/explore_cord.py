import json
from pathlib import Path

from datasets import load_dataset

OUT = Path("data/samples")
OUT.mkdir(parents=True, exist_ok=True)

ds = load_dataset("naver-clova-ix/cord-v2", split="test")
print(ds)  # column names and number of rows

for i in range(3):
    row = ds[i]
    gt = json.loads(row["ground_truth"])
    print(f"\n--- receipt {i} ---")
    print(json.dumps(gt["gt_parse"], indent=2, ensure_ascii=False))
    row["image"].save(OUT / f"receipt_{i}.png")