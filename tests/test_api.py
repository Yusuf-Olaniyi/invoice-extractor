import io
import json
from unittest.mock import Mock

import pytest
from fastapi.testclient import TestClient
from PIL import Image

from ai_sprint_core.errors import PermanentLLMError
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


def pdf_bytes(pages: int) -> bytes:
    images = [Image.new("RGB", (60, 80), "white") for _ in range(pages)]
    buf = io.BytesIO()
    images[0].save(buf, format="PDF", save_all=True, append_images=images[1:])
    return buf.getvalue()


def upload_file(c, content, name="receipts.pdf", mime="application/pdf"):
    return c.post("/extract/file", files={"file": (name, content, mime)})


def test_root_serves_the_upload_page(client):
    resp = client(Mock()).get("/")
    assert resp.status_code == 200
    assert "Download receipts CSV" in resp.text


def test_pdf_gives_one_result_per_page(client):
    llm = Mock(return_value=LLM_JSON)
    resp = upload_file(client(llm), pdf_bytes(3))
    assert resp.status_code == 200
    body = resp.json()
    assert body["filename"] == "receipts.pdf"
    assert [p["page"] for p in body["pages"]] == [1, 2, 3]
    assert all(p["decision"] == "auto_accept" for p in body["pages"])
    assert llm.call_count == 3


def test_image_through_file_endpoint_is_one_page(client):
    resp = upload_file(client(Mock(return_value=LLM_JSON)), png_bytes(), name="r.png", mime="image/png")
    assert len(resp.json()["pages"]) == 1


def test_failed_page_is_reported_without_losing_the_others(client):
    llm = Mock(side_effect=[LLM_JSON, PermanentLLMError("HTTP 400"), LLM_JSON])
    pages = upload_file(client(llm), pdf_bytes(3)).json()["pages"]
    assert [p["error"] is None for p in pages] == [True, False, True]
    assert pages[1]["decision"] == "review"
    assert pages[1]["receipt"] is None


def test_file_type_comes_from_content_not_name(client):
    # A text file renamed to .pdf must be rejected, whatever the client claims
    llm = Mock()
    resp = upload_file(client(llm), b"just text", name="fake.pdf")
    assert resp.status_code == 422
    assert llm.call_count == 0
