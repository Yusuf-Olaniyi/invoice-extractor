import io
import json
from unittest.mock import Mock

import pytest
from fastapi.testclient import TestClient
from PIL import Image

from invoice_extractor.api import app, get_llm, get_ocr

OCR_TEXT = "JASMINE MT 24,000\nCOCONUT JELLY 4,000\nTOTAL 28,000"
LLM_JSON = json.dumps({
    "items": [
        {"name": "JASMINE MT", "quantity": None, "price": "24,000"},
        {"name": "COCONUT JELLY", "quantity": None, "price": "4,000"},
    ],
    "subtotal": None, "tax": None, "service": None, "discount": None, "total": "28,000",
})


def png_bytes() -> bytes:
    buf = io.BytesIO()
    Image.new("RGB", (10, 10), "white").save(buf, format="PNG")
    return buf.getvalue()


@pytest.fixture
def client():
    def _make(llm, ocr_text=OCR_TEXT):
        app.dependency_overrides[get_llm] = lambda: llm
        app.dependency_overrides[get_ocr] = lambda: (lambda image: ocr_text)
        return TestClient(app)

    yield _make
    app.dependency_overrides.clear()


def upload(c, content=None):
    return c.post("/extract", files={"file": ("r.png", content or png_bytes(), "image/png")})


def test_consistent_receipt_is_auto_accepted(client):
    resp = upload(client(Mock(return_value=LLM_JSON)))
    assert resp.status_code == 200
    body = resp.json()
    assert body["decision"] == "auto_accept"
    assert body["receipt"]["total"] == "28000"


def test_misread_total_goes_to_review(client):
    resp = upload(client(Mock(return_value=LLM_JSON.replace('"total": "28,000"', '"total": "26,000"')),
                         ocr_text=OCR_TEXT.replace("28,000", "26,000")))
    assert resp.json()["decision"] == "review"
    assert resp.json()["reasons"] == ["total does not match the receipt's own arithmetic"]

def test_non_image_upload_is_422(client):
    llm = Mock()
    resp = upload(client(llm), content=b"not an image")
    assert resp.status_code == 422
    assert llm.call_count == 0

def test_root_redirects_to_docs(client):
    resp = client(Mock()).get("/", follow_redirects=False)
    assert resp.status_code == 307
    assert resp.headers["location"] == "/docs"