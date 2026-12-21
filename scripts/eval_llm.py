import hashlib
import json
import time
from pathlib import Path

from datasets import load_dataset
from dotenv import load_dotenv

from ai_sprint_core.errors import PermanentLLMError, TransientLLMError
from ai_sprint_core.providers import GroqChat
from invoice_extractor.cord import receipt_from_cord
from invoice_extractor.llm_extract import ExtractionError, extract_receipt, response_format
from invoice_extractor.pipeline import route

load_dotenv()
MODEL = "qwen/qwen3.8-27b"
CACHE = Path("data/llm_cache")
CACHE.mkdir(parents=True, exist_ok=True)
chat = GroqChat(model=MODEL, response_format=response_format())
MIN_INTERVAL = 6.5  # seconds: 10 requests/minute free-tier limit, plus a safety margin
_last_call = 0.0

def cached_chat(prompt: str) -> str:
    global _last_call
    # The cache key includes the model AND the full prompt:
    # change either, and the old answer is (correctly) not reused.
    key = hashlib.sha256(f"{MODEL}\n{prompt}".encode()).hexdigest()[:16]
    path = CACHE / f"{key}.json"
    if path.exists():
        return path.read_text(encoding="utf-8")  # cached: no API call, so no throttle

    # Throttle only real API calls, to stay under the free-tier rate limit
    wait = MIN_INTERVAL - (time.monotonic() - _last_call)
    if wait > 0:
        time.sleep(wait)
    _last_call = time.monotonic()

    for attempt in range(4):
        try:
            out = chat(prompt)
            path.write_text(out, encoding="utf-8")
            return out
        except TransientLLMError as e:
            wait = 5 * 2 ** attempt
            print(f"    transient error ({e}); waiting {wait}s")
            time.sleep(wait)
    raise TransientLLMError("gave up after 4 attempts")


ds = load_dataset("naver-clova-ix/cord-v2", split="test")
labelled = returned = correct = grounded_correct = failed = 0
auto = auto_correct = 0

for i, row in enumerate(ds):
    gold, _ = receipt_from_cord(json.loads(row["ground_truth"])["gt_parse"])
    if gold.total is None:
        continue
    labelled += 1
    text = Path(f"data/ocr_psm6/{i:03d}.txt").read_text(encoding="utf-8")
    try:
        receipt, issues = extract_receipt(text, cached_chat)
    except (ExtractionError, PermanentLLMError, TransientLLMError) as e:
        failed += 1
        print(f"  receipt {i}: FAILED ({type(e).__name__})")
        continue

        # Same routing rule the API uses: what we evaluate is what we deploy
    decision, _ = route(receipt, issues)
    if decision == "auto_accept":
        auto += 1
        if receipt.total == gold.total:
            auto_correct += 1

    grounded = not any(issue.startswith("total:") for issue in issues)

    if receipt.total is None:
        continue
    returned += 1
    if receipt.total == gold.total:
        correct += 1
        if grounded:
            grounded_correct += 1
    print(f"  receipt {i}: predicted {receipt.total}, gold {gold.total}")

print(f"\nreceipts with a labelled total: {labelled}")
print(f"calls failed:                   {failed}")
print(f"LLM returned a total:           {returned} ({returned / labelled:.0%})")
print(f"LLM total correct:              {correct} ({correct / labelled:.0%})")
print(f"  of which grounded in OCR:     {grounded_correct}")
print(f"precision (correct / returned): {correct / returned:.0%}" if returned else "precision: n/a")
print(f"\nauto-accepted:                  {auto} ({auto / labelled:.0%} of receipts)")
print(f"  of which correct:             {auto_correct}")
print(f"precision of auto-accepted:     {auto_correct / auto:.0%}" if auto else "precision of auto-accepted: n/a")
print(f"correct answers sent to review: {correct - auto_correct}")
print(f"sent to review:                 {labelled - auto}")