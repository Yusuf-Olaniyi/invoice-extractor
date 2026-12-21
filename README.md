# invoice-extractor

Extracts structured data (line items, subtotal, tax, service, discount, total) from receipt images, with validation and human review for anything doubtful.

## Data

Uses the test split (100 receipts) of [CORD v2](https://huggingface.co/datasets/naver-clova-ix/cord-v2), licensed CC BY 4.0.

Profiling the labels changed the design:
- CORD has no vendor or date labels, so the schema covers items and totals only.
- `menu` is a single object on 39 receipts and a list on 61, so it is always normalised to a list.
- Prices appear in many formats: `60.000`, `24,000`, `9.500,00`, `Rp.56.000`, `*46000`, `(1,500)`. All money uses `Decimal`, never `float`.

## Label quality

After parsing all 100 receipts' labels:
- 2 labels could not be parsed (fields containing two values); they are reported, not guessed.
- 5 receipts have no total label, so their arithmetic cannot be checked.