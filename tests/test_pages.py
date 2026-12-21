import io

import pytest
from PIL import Image

from invoice_extractor.pages import MAX_PAGES, UnsupportedFileError, load_pages


def image_bytes(fmt="PNG") -> bytes:
    buf = io.BytesIO()
    Image.new("RGB", (40, 40), "white").save(buf, format=fmt)
    return buf.getvalue()


def pdf_bytes(pages: int) -> bytes:
    images = [Image.new("RGB", (40, 60), "white") for _ in range(pages)]
    buf = io.BytesIO()
    images[0].save(buf, format="PDF", save_all=True, append_images=images[1:])
    return buf.getvalue()


@pytest.mark.parametrize("fmt", ["PNG", "JPEG"])
def test_image_is_one_page(fmt):
    assert len(load_pages(image_bytes(fmt))) == 1


def test_pdf_gives_one_image_per_page():
    pages = load_pages(pdf_bytes(3))
    assert len(pages) == 3
    assert all(isinstance(p, Image.Image) for p in pages)


def test_too_many_pages_rejected():
    with pytest.raises(UnsupportedFileError, match="limit"):
        load_pages(pdf_bytes(MAX_PAGES + 1))


@pytest.mark.parametrize("data", [b"", b"hello", b"%PDF-1.7 broken"])
def test_unreadable_files_rejected(data):
    with pytest.raises(UnsupportedFileError):
        load_pages(data)
