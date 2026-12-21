import io

import pypdfium2 as pdfium
from PIL import Image, UnidentifiedImageError

MAX_PAGES = 20
PDF_RENDER_SCALE = 3  # 72 dpi x 3 = 216 dpi; not yet tuned against the OCR ceiling


class UnsupportedFileError(ValueError):
    """The upload is neither a readable image nor a usable PDF."""


def load_pages(data: bytes) -> list[Image.Image]:
    """Turn an uploaded file into one image per receipt page.

    The file type is decided from the file's own first bytes, not from the
    name or content type the client sent, which can be wrong or faked.
    """
    if data.startswith(b"%PDF-"):
        try:
            pdf = pdfium.PdfDocument(data)
        except pdfium.PdfiumError as e:
            raise UnsupportedFileError("PDF could not be opened") from e
        if len(pdf) > MAX_PAGES:
            raise UnsupportedFileError(f"PDF has {len(pdf)} pages; the limit is {MAX_PAGES}")
        return [pdf[i].render(scale=PDF_RENDER_SCALE).to_pil() for i in range(len(pdf))]

    try:
        image = Image.open(io.BytesIO(data))
        image.load()
    except (UnidentifiedImageError, OSError) as e:
        raise UnsupportedFileError("File is not a readable image or PDF") from e
    return [image]
