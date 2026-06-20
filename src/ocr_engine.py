from __future__ import annotations

import io
from dataclasses import dataclass

from src.config import OCR_BACKEND, OCR_DPI, OCR_ENABLE, OCR_LANGUAGE, TESSERACT_CMD
from src.document_structure import clean_text


@dataclass
class OcrPageResult:
    text: str
    backend: str
    dpi: int
    language: str


def is_ocr_enabled() -> bool:
    return OCR_ENABLE and OCR_BACKEND.strip().lower() == "tesseract"


def ocr_pdf_page_with_tesseract(page) -> OcrPageResult:
    """Render a PyMuPDF page and OCR it with local Tesseract."""
    if not is_ocr_enabled():
        raise RuntimeError("OCR 未启用。请在 .env 中设置 OCR_ENABLE=true。")

    try:
        from PIL import Image
        import pytesseract
    except Exception as exc:
        raise RuntimeError(
            "缺少 OCR Python 依赖。请先运行 pip install pillow pytesseract，"
            "并确认本机已安装 Tesseract OCR。"
        ) from exc

    if TESSERACT_CMD:
        pytesseract.pytesseract.tesseract_cmd = TESSERACT_CMD

    try:
        import fitz

        render_matrix = fitz.Matrix(OCR_DPI / 72, OCR_DPI / 72)
        pix = page.get_pixmap(matrix=render_matrix, alpha=False)
        image = Image.open(io.BytesIO(pix.tobytes("png")))
        text = pytesseract.image_to_string(image, lang=OCR_LANGUAGE)
    except Exception as exc:
        raise RuntimeError(
            "Tesseract OCR 调用失败。请检查 Tesseract 是否已安装、TESSERACT_CMD 路径是否正确、"
            f"OCR_LANGUAGE={OCR_LANGUAGE} 对应语言包是否存在。原始错误：{exc}"
        ) from exc

    return OcrPageResult(
        text=clean_text(text),
        backend="tesseract",
        dpi=OCR_DPI,
        language=OCR_LANGUAGE,
    )
