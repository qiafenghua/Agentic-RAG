import tempfile
from pathlib import Path

import fitz
from pypdf import PdfReader

try:
    from paddleocr import PaddleOCR
except Exception:  # pragma: no cover
    PaddleOCR = None


class DocumentParserService:
    def __init__(self) -> None:
        self._ocr = None

    def _get_ocr(self):
        if PaddleOCR is None:
            return None
        if self._ocr is None:
            self._ocr = PaddleOCR(use_angle_cls=True, lang="ch")
        return self._ocr

    def extract_pdf_pages(self, pdf_path: str) -> list[dict]:
        reader = PdfReader(pdf_path)
        pages: list[dict] = []
        for index, page in enumerate(reader.pages, start=1):
            text = (page.extract_text() or "").strip()
            if len(text) < 50:
                text = self._ocr_extract_page(pdf_path, index - 1) or text
            pages.append({"page": index, "text": text})
        return pages

    def _ocr_extract_page(self, pdf_path: str, page_index: int) -> str:
        ocr = self._get_ocr()
        if ocr is None:
            return ""

        with fitz.open(pdf_path) as doc:
            page = doc.load_page(page_index)
            pix = page.get_pixmap(dpi=180)

        with tempfile.TemporaryDirectory() as tmp_dir:
            image_path = str(Path(tmp_dir) / f"page-{page_index + 1}.png")
            pix.save(image_path)
            result = ocr.ocr(image_path, cls=True)

        lines: list[str] = []
        for block in result or []:
            for line in block:
                lines.append(line[1][0])
        return "\n".join(lines)


document_parser_service = DocumentParserService()
