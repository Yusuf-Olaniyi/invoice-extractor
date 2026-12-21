import json

from datasets import load_dataset

from invoice_extractor.cord import receipt_from_cord
from invoice_extractor.reconcile import expected_totals, total_is_consistent

ds = load_dataset("naver-clova-ix/cord-v2", split="test")
checked = passed = 0
for i, row in enumerate(ds):
    gold, _ = receipt_from_cord(json.loads(row["ground_truth"])["gt_parse"])
    if gold.total is None:
        continue
    checked += 1
    if total_is_consistent(gold):
        passed += 1
    else:
        print(f"  receipt {i}: total {gold.total}, candidates {expected_totals(gold)}")

print(f"\ngold receipts checked: {checked}")
print(f"pass the arithmetic check: {passed} ({passed / checked:.0%})")