# invoice-extractor

Extracts structured data (line items, subtotal, tax, service, discount, total) from receipt images, and decides for each receipt whether its total can be trusted automatically or needs human review.

**Live demo:** https://invoice-extractor-8h8k.onrender.com: drop in receipt photos or a scanned multi-page PDF, see each page auto-accepted or flagged for review, and download the results as CSV. The API docs are at [`/docs`](https://invoice-extractor-8h8k.onrender.com/docs). It runs on Render's free tier, so the first request after 15 minutes idle takes up to about a minute while the service wakes up.

## Results (CORD test split, 95 receipts with a labelled total)

| Method | Returned a total | Correct | Precision when answering |
|---|---|---|---|
| Regex baseline | 27 | 17 (18%) | 63% |
| LLM (`qwen/qwen3.8-27b`) on OCR text | 43 | **34 (36%)** | **79%** |
| OCR ceiling: correct total present in the text | | 42 (44%) | |

The LLM doubled correct totals over the baseline and reached 34 of the 42 totals that were readable in the OCR text. 33 of its 34 correct answers were copied exactly from the OCR text; it mostly returned `null` instead of guessing when no total was readable.

**The main bottleneck is OCR, not extraction:** for 53 of 95 receipts the correct total never appears in the OCR text, so no extraction method working on that text can recover it.

## Routing: auto-accept or human review

A total is auto-accepted only if it is copied verbatim from the OCR text (grounding) and matches the receipt's own arithmetic within 1 rupiah: item sum, subtotal, or subtotal + tax + service − discount. Everything else goes to human review, with the reasons listed.

| | Receipts |
|---|---|
| Auto-accepted | 12 of 95, all correct |
| Correct LLM answers sent to review | 22 |
| Sent to review | 83 |

The arithmetic check passes 90 of 95 receipts when run on the gold labels. The 5 failures are shops rounding totals to the nearest 500 or 1,000, a tax missing from the labels, and receipts with too little information to check. A looser rule would rescue some of these but risks accepting wrong totals; it was left strict because a false alarm costs a few seconds of review, while a wrong accepted total costs money.

With 12 auto-accepted receipts and no errors, the true error rate is not yet well measured (by the rule of three, it could plausibly be up to about 25%).

The evaluation script and the API call the same `route()` function, so the measured routing is the deployed routing.

## How it works

1. **OCR:** Tesseract with `--psm 6` turns the receipt image into text.
2. **Extraction:** the LLM returns fields through a strict JSON schema, copying amounts as raw text.
3. **Conversion:** a tested parser turns each amount string into `Decimal`. The LLM decides *which* number is the total; deterministic code decides *what number* the text means.
4. **Grounding check:** every amount the LLM returns must appear verbatim in the OCR text.
5. **Arithmetic check and routing:** the total must agree with the receipt's other numbers; otherwise the receipt goes to review with the reasons.

## Web app

The page at `/` accepts several images and PDFs at once. Each PDF page is treated as one receipt. Results appear in a table with the decision and reasons for every page, and export to two CSV files: `receipts.csv` (one row per page: decision, totals, reasons) and `line_items.csv` (one row per item). A file or page that fails appears as its own row instead of stopping the batch.

Text cells that a spreadsheet would read as a formula (starting with `=`, `+`, `-` or `@`) are prefixed with an apostrophe in the CSV, so OCR text can never run as a formula in Excel or Google Sheets.

## API

`POST /extract` takes a receipt image (multipart upload, up to 5 MB) and returns the decision, the reasons, the extracted receipt and any issues found:

```json
{
  "decision": "review",
  "reasons": ["total does not match the receipt's own arithmetic"],
  "receipt": {
    "items": [
      {"name": "NETS", "quantity": 1, "price": "24000", "is_addon": false},
      {"name": "CNUT SELEY Ly", "quantity": 1, "price": "4000", "is_addon": false}
    ],
    "subtotal": "28000",
    "tax": null,
    "service": null,
    "discount": null,
    "total": "26000"
  },
  "issues": []
}
```

Here OCR misread the total as 26,000; the items and subtotal add up to 28,000, so the receipt is sent to review instead of being trusted. Amounts are returned as strings so that no precision is lost when the JSON is read.

| Status | Meaning |
|---|---|
| 200 | Extracted; see `decision` |
| 413 | Image larger than 5 MB |
| 422 | The upload is not a readable image |
| 502 | The LLM returned unusable output or rejected the request |
| 503 | The LLM provider is rate-limiting; try again later |

`POST /extract/file` accepts an image or a PDF of up to 20 pages (15 MB) and returns one result per page. Failed pages are reported with an `error` field and sent to review; the rest of the file is still processed. The file type is detected from the file's contents, not its name.

LLM calls from all requests share one throttle (one call every 6.5 seconds, the free-tier limit) and retry rate-limit errors with backoff, so a large PDF is slow but does not fail.

`GET /health` returns `{"status": "ok"}`.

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

## Running it

Requires Python 3.15, [uv](https://docs.astral.sh/uv/), Tesseract on your PATH, and a Groq API key in `.env` (see `.env.example`).

```bash
uv sync
uv run pytest                              # 69 tests; no Tesseract or API calls needed
uv run python scripts/ocr_variants.py      # OCR all receipts (cached in data/)
uv run python scripts/eval_baseline.py     # regex baseline
uv run python scripts/eval_llm.py          # LLM extractor and routing (cached; about 10 minutes on the free tier)
uv run uvicorn invoice_extractor.api:app --reload   # web app on http://127.0.0.1:8000
```

With Docker (Tesseract is installed inside the image):

```bash
docker build -t invoice-extractor .
docker run --rm -p 8000:8000 --env-file .env invoice-extractor
```

In `.env`, write `GROQ_API_KEY=...` with no quotes and no spaces: Docker's `--env-file` keeps them as part of the value.

## Engineering notes

- The LLM and the OCR engine are injected into the API, so tests replace both and CI runs without Tesseract or a Groq key.
- Retries happen in one place only (the Groq client's own retries are disabled), with exponential backoff for rate limits.
- LLM responses are cached by a hash of the model name and the full prompt, so changing the prompt never reuses stale answers.
- The evaluation scripts and their dataset library are dev-only dependencies and are left out of the production image.

## Limitations

- Evaluated on the 100-receipt test split only; there is no separate development set, so further prompt tuning on these receipts would risk overfitting.
- Only the total is scored; line items, subtotal and tax are extracted but not yet evaluated. Item names are often garbled by OCR.
- Evaluation numbers were measured with Tesseract on Windows; the Docker image uses the Debian Tesseract package, which produced different OCR text on at least one receipt (receipt 2: total read correctly in Docker, misread on Windows). Results should be re-measured inside the container.
- The public demo has no authentication or rate limit: anyone with the link can use it, and heavy use would exhaust the shared Groq free-tier quota (10 requests per minute) and make the demo unavailable for others.
- Free-tier rate limits make a full evaluation take about 10 minutes, and a 20-page PDF about 2 to 3 minutes in the web app.
- PDF pages are rendered at 216 dpi. This setting has not been measured against the OCR ceiling, unlike the Tesseract settings for photos.
- A large PDF is processed inside a single web request. A production version would process pages in a background queue and report progress.

## Next steps

- Re-run the evaluation inside the Docker image, so the reported numbers describe the deployed system.
- A global rate limit on the public demo, returning HTTP 429 above the Groq quota.
- A stronger OCR engine, the largest remaining lever.
- Score line items, subtotal and tax, not just the total.