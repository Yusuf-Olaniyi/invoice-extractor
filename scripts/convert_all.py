import json
from collections import Counter

from datasets import load_dataset

from invoice_extractor.cord import receipt_from_cord

ds = load_dataset("naver-clova-ix/cord-v2", split="test")

issue_counts = Counter()
receipts_with_issues = 0
missing_total = 0

for row in ds:
    gt = json.loads(row["ground_truth"])["gt_parse"]
    receipt, issues = receipt_from_cord(gt)
    if issues:
        receipts_with_issues += 1
        for issue in issues:
            issue_counts[issue.split(":")[0]] += 1   # count by field name
            print("  ", issue)
    if receipt.total is None:
        missing_total += 1

print(f"\nreceipts: {len(ds)}")
print(f"receipts with at least one unparseable label: {receipts_with_issues}")
print(f"receipts with no usable total: {missing_total}")
print("issues by field:", dict(issue_counts))