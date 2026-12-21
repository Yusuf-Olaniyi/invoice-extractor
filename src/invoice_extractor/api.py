import io
import os
from functools import lru_cache
from typing import Callable

from dotenv import load_dotenv
from fastapi import Depends, FastAPI, File, HTTPException, UploadFile
from PIL import Image, UnidentifiedImageError
from pydantic import BaseModel
from fastapi.responses import RedirectResponse

from ai_sprint_core.errors import PermanentLLMError, TransientLLMError
from ai_sprint_core.providers import GroqChat
from invoice_extractor.llm_extract import ExtractionError, extract_receipt, response_format
from invoice_extractor.ocr import ocr_image
from invoice_extractor.pipeline import Decision, route
from invoice_extractor.schema import Receipt

load_dotenv()
app = FastAPI(title="Receipt extractor")

MAX_UPLOAD_BYTES = 5 * 1024 * 1024  # 5 MB


class ExtractResponse(BaseModel):
    decision: Decision
    reasons: list[str]
    receipt: Receipt
    issues: list[str]


@lru_cache
def get_llm() -> Callable[[str], str]:
    model = os.environ.get("LLM_MODEL", "qwen/qwen3.8-27b")
    return GroqChat(model=model, response_format=response_format())


def get_ocr() -> Callable[[Image.Image], str]:
    return ocr_image


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}

@app.get("/", include_in_schema=False)
def root() -> RedirectResponse:
    return RedirectResponse(url="/docs")


@app.post("/extract", response_model=ExtractResponse)
def extract(
    file: UploadFile = File(...),
    llm: Callable[[str], str] = Depends(get_llm),
    ocr: Callable[[Image.Image], str] = Depends(get_ocr),
) -> ExtractResponse:
    data = file.file.read(MAX_UPLOAD_BYTES + 1)
    if len(data) > MAX_UPLOAD_BYTES:
        raise HTTPException(status_code=413, detail="Image larger than 5 MB")
    try:
        image = Image.open(io.BytesIO(data))
        image.load()
    except (UnidentifiedImageError, OSError) as e:
        raise HTTPException(status_code=422, detail="File is not a readable image") from e

    text = ocr(image)
    try:
        receipt, issues = extract_receipt(text, llm)
    except TransientLLMError as e:
        raise HTTPException(status_code=503, detail="Extraction service busy; try again") from e
    except (PermanentLLMError, ExtractionError) as e:
        raise HTTPException(status_code=502, detail=str(e)) from e

    decision, reasons = route(receipt, issues)
    return ExtractResponse(decision=decision, reasons=reasons, receipt=receipt, issues=issues)