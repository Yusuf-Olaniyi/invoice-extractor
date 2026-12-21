import os
from functools import lru_cache
from pathlib import Path
from typing import Callable

from dotenv import load_dotenv
from fastapi import Depends, FastAPI, File, HTTPException, UploadFile
from fastapi.responses import HTMLResponse
from PIL import Image
from pydantic import BaseModel

from ai_sprint_core.errors import PermanentLLMError, TransientLLMError
from ai_sprint_core.providers import GroqChat
from invoice_extractor.llm_extract import ExtractionError, extract_receipt, response_format
from invoice_extractor.ocr import ocr_image
from invoice_extractor.pages import UnsupportedFileError, load_pages
from invoice_extractor.pipeline import Decision, route
from invoice_extractor.schema import Receipt
from invoice_extractor.throttle import ThrottledLLM

load_dotenv()
app = FastAPI(title="Receipt extractor")

MAX_UPLOAD_BYTES = 15 * 1024 * 1024  # 15 MB: room for a multi-page scanned PDF
UI_PAGE = Path(__file__).parent / "static" / "index.html"

LLMFn = Callable[[str], str]
OCRFn = Callable[[Image.Image], str]


class ExtractResponse(BaseModel):
    decision: Decision
    reasons: list[str]
    receipt: Receipt
    issues: list[str]


class PageResult(BaseModel):
    page: int
    decision: Decision
    reasons: list[str]
    receipt: Receipt | None
    issues: list[str]
    error: str | None = None


class ExtractFileResponse(BaseModel):
    filename: str
    pages: list[PageResult]


@lru_cache
def get_llm() -> LLMFn:
    model = os.environ.get("LLM_MODEL", "qwen/qwen3.8-27b")
    # One shared, throttled client: every request queues behind the same rate limit
    return ThrottledLLM(GroqChat(model=model, response_format=response_format()))


def get_ocr() -> OCRFn:
    return ocr_image


def read_upload(file: UploadFile) -> list[Image.Image]:
    data = file.file.read(MAX_UPLOAD_BYTES + 1)
    if len(data) > MAX_UPLOAD_BYTES:
        raise HTTPException(status_code=413, detail="File larger than 15 MB")
    try:
        return load_pages(data)
    except UnsupportedFileError as e:
        raise HTTPException(status_code=422, detail=str(e)) from e


def process_page(image: Image.Image, ocr: OCRFn, llm: LLMFn) -> ExtractResponse:
    receipt, issues = extract_receipt(ocr(image), llm)
    decision, reasons = route(receipt, issues)
    return ExtractResponse(decision=decision, reasons=reasons, receipt=receipt, issues=issues)


@app.get("/", include_in_schema=False, response_class=HTMLResponse)
def ui() -> str:
    return UI_PAGE.read_text(encoding="utf-8")


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/extract", response_model=ExtractResponse)
def extract(
    file: UploadFile = File(...),
    llm: LLMFn = Depends(get_llm),
    ocr: OCRFn = Depends(get_ocr),
) -> ExtractResponse:
    """One receipt image in, one result out. Errors are returned as HTTP status codes."""
    pages = read_upload(file)
    if len(pages) != 1:
        raise HTTPException(status_code=422, detail="Upload a single image; use /extract/file for PDFs")
    try:
        return process_page(pages[0], ocr, llm)
    except TransientLLMError as e:
        raise HTTPException(status_code=503, detail="Extraction service busy; try again") from e
    except (PermanentLLMError, ExtractionError) as e:
        raise HTTPException(status_code=502, detail=str(e)) from e


@app.post("/extract/file", response_model=ExtractFileResponse)
def extract_file(
    file: UploadFile = File(...),
    llm: LLMFn = Depends(get_llm),
    ocr: OCRFn = Depends(get_ocr),
) -> ExtractFileResponse:
    """An image or a multi-page PDF in, one result per page out.

    A page that fails is reported in its own row and sent to review,
    so one bad page never loses the results for the rest of the file.
    """
    results: list[PageResult] = []
    for number, image in enumerate(read_upload(file), start=1):
        try:
            r = process_page(image, ocr, llm)
            results.append(PageResult(page=number, **r.model_dump()))
        except TransientLLMError:
            results.append(_failed_page(number, "rate limited by the LLM provider; try this page again later"))
        except (PermanentLLMError, ExtractionError) as e:
            results.append(_failed_page(number, f"extraction failed: {e}"))
    return ExtractFileResponse(filename=file.filename or "upload", pages=results)


def _failed_page(number: int, error: str) -> PageResult:
    return PageResult(page=number, decision="review", reasons=[error], receipt=None, issues=[], error=error)
