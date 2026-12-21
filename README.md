# invoice-extractor

Extracts structured data (line items, subtotal, tax, service, discount, total) from receipt images, with validation and human review for anything doubtful.

## Results (CORD test split, 95 receipts with a labelled total)

| Method | Returned a total | Correct | Precision when answering |
|---|---|---|---|
| Regex baseline | 27 | 17 (18%) | 63% |
| LLM (`qwen/qwen3.8-27b`) on OCR text | 43 | **34 (36%)** | **79%** |
| OCR ceiling: correct total present in the text | | 42 (44%) | |

The LLM doubled correct totals over the baseline and reached 34 of the 42 totals that were readable in the OCR text. 33 of its 34 correct answers were copied exactly from the OCR text; it mostly returned `null` instead of guessing when no total was readable.

**The main bottleneck is OCR, not extraction:** for 53 of 95 receipts the correct total never appears in the OCR text, so no extraction method working on that text can recover it.

## How it works

1. **OCR:** Tesseract with `--psm 6` turns the receipt image into text.
2. **Extraction:** the LLM returns fields through a strict JSON schema, copying amounts as raw text.
3. **Conversion:** a tested parser turns each amount string into `Decimal`. The LLM decides *which* number is the total; deterministic code decides *what number* the text means.
4. **Grounding check:** every amount the LLM returns must appear verbatim in the OCR text; if not, the receipt is flagged for review.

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

## OCR

Tesseract settings compared on the ceiling metric (receipts where the labelled total appears in the OCR text, out of 95):

| Setting | Ceiling |
|---|---|
| **`--psm 6` (single block of text)** | **42 (44%)** |
| Grayscale + `--psm 6` | 38 (40%) |
| `--psm 4` (single column) | 36 (38%) |
| Default | 35 (37%) |
| Grayscale + 2x upscale + `--psm 6` | 33 (35%) |

Grayscale and upscaling both reduced the ceiling. Differences of a few receipts are small at this sample size.

## Routing: auto-accept or human review

A total is auto-accepted only if it is copied verbatim from the OCR text (grounding) and matches the receipt's own arithmetic within 1 rupiah: item sum, subtotal, or subtotal + tax + service − discount. Everything else goes to human review.

| | Receipts |
|---|---|
| Auto-accepted | 12 of 95, all correct |
| Correct LLM answers sent to review | 22 |
| Sent to review | 83 |

The arithmetic check passes 90 of 95 receipts when run on the gold labels. The 5 failures are shops rounding totals to the nearest 500 or 1,000, a tax missing from the labels, and receipts with too little information to check. A looser rule would rescue some of these but risks accepting wrong totals; it was left strict because a false alarm costs a few seconds of review, while a wrong accepted total costs money.

With 12 auto-accepted receipts and no errors, the true error rate is not yet well measured (by the rule of three, it could plausibly be up to about 25%).

## Running it

Requires Python 3.15, [uv](https://docs.astral.sh/uv/), Tesseract on your PATH, and a Groq API key in `.env` (see `.env.example`).

```bash
uv sync
uv run pytest                              # 39 tests, no API calls
uv run python scripts/ocr_variants.py      # OCR all receipts (cached in data/)
uv run python scripts/eval_baseline.py     # regex baseline
uv run python scripts/eval_llm.py          # LLM extractor (cached; about 10 minutes on the free tier)
```

## Limitations

- Evaluated on the 100-receipt test split only; there is no separate development set, so further prompt tuning on these receipts would risk overfitting.
- Only the total is scored so far; line items, subtotal and tax are extracted but not yet evaluated.
- Free-tier rate limits (10 requests per minute) make a full evaluation take about 10 minutes.
- Evaluation numbers were measured with Tesseract on Windows; the Docker image uses the Debian Tesseract package, which produced different OCR text on at least one receipt (receipt 2: total read correctly in Docker, misread on Windows). Results should be re-measured inside the container.

## Next steps

- Arithmetic reconciliation (do the items add up to the total?) to route doubtful receipts to human review.
- A stronger OCR engine, the largest remaining lever.