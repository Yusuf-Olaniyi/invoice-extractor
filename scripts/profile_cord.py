import json
from collections import Counter, defaultdict

from datasets import load_dataset

ds = load_dataset("naver-clova-ix/cord-v2", split="test")

field_counts = Counter()        # how many times each field appears
examples = defaultdict(list)    # up to 5 example values per field
menu_shapes = Counter()         # is "menu" a dict or a list?
n_items = 0


def note(path, value):
    field_counts[path] += 1
    if len(examples[path]) < 5:
        examples[path].append(value)


def as_list(value):
    return value if isinstance(value, list) else [value]


for row in ds:
    gt = json.loads(row["ground_truth"])["gt_parse"]
    for group, value in gt.items():
        if group == "menu":
            menu_shapes[type(value).__name__] += 1
            for item in as_list(value):
                n_items += 1
                for key, v in item.items():
                    note(f"menu.{key}", v)
        else:
            for part in as_list(value):
                if isinstance(part, dict):
                    for key, v in part.items():
                        note(f"{group}.{key}", v)

print(f"receipts: {len(ds)}   menu items: {n_items}")
print(f"menu shape: {dict(menu_shapes)}\n")
for path, count in field_counts.most_common():
    print(f"{path:28} {count:4}   e.g. {examples[path]}")