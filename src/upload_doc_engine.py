"""上传文档问答引擎

用于 Streamlit 上传任意 PDF / DOCX / TXT / MD 后即时问答。
实现流程：文档解析 -> 文本清洗 -> 分块 -> 向量化 -> 余弦相似度检索 -> DeepSeek 回答生成。
"""
from __future__ import annotations

import io
import os
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable, List, Dict, Any

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from src.config import OCR_TEXT_MIN_CHARS_PER_PAGE
from src.document_structure import (
    clean_inline,
    clean_text as structure_clean_text,
    is_heading_line,
    make_source_label,
    normalize_heading,
    split_structured_blocks,
    text_to_structured_blocks,
)
from src.ocr_engine import is_ocr_enabled, ocr_pdf_page_with_tesseract
from src.retrieval_utils import hybrid_scores
from src.tongyi_embedding import TongyiEmbeddingClient, is_tongyi_backend


SUPPORTED_EXTENSIONS = {".pdf", ".docx", ".txt", ".md"}


@dataclass
class FileSummary:
    file_name: str
    file_type: str
    file_size_mb: float
    text_length: int
    chunk_count: int
    page_count: int = 0
    table_count: int = 0
    scanned_page_count: int = 0
    ocr_page_count: int = 0
    ocr_error_count: int = 0
    parser_mode: str = "文本解析"


def clean_text(text: str) -> str:
    """基础文本清洗：去控制字符、合并多余空白，保留可读内容。"""
    return structure_clean_text(text)


def split_text(text: str, chunk_size: int = 800, overlap: int = 120) -> List[str]:
    """滑动窗口分块，适合中文和英文混合文档。"""
    text = clean_text(text)
    if not text:
        return []
    if chunk_size <= overlap:
        raise ValueError("chunk_size 必须大于 overlap")

    chunks = []
    start = 0
    while start < len(text):
        end = start + chunk_size
        chunk = text[start:end].strip()
        if len(chunk) >= 30:
            chunks.append(chunk)
        start += chunk_size - overlap
    return chunks


def _decode_text(data: bytes) -> str:
    for enc in ["utf-8", "utf-8-sig", "gb18030", "gbk", "latin1"]:
        try:
            return data.decode(enc)
        except UnicodeDecodeError:
            continue
    return data.decode("utf-8", errors="ignore")


def _format_docx_table(table: Any, table_index: int) -> str:
    rows: List[List[str]] = []
    for row in table.rows:
        values = [clean_inline(cell.text) for cell in row.cells]
        if any(values):
            rows.append(values)

    if not rows:
        return ""

    headers = rows[0]
    has_header = any(headers)
    data_rows = rows[1:] if has_header and len(rows) > 1 else rows
    lines = [f"表格{table_index}："]

    if has_header:
        lines.append("列名：" + "、".join(value or f"列{i + 1}" for i, value in enumerate(headers)))

    for row_index, row in enumerate(data_rows, start=1):
        pairs = []
        for col_index, value in enumerate(row):
            if not value:
                continue
            if has_header and col_index < len(headers) and headers[col_index]:
                col_name = headers[col_index]
            else:
                col_name = f"列{col_index + 1}"
            pairs.append(f"{col_name}={value}")
        if pairs:
            lines.append(f"第{row_index}行：" + "；".join(pairs))

    return "\n".join(lines)


def extract_blocks_from_bytes(file_name: str, data: bytes) -> tuple[List[Dict[str, Any]], Dict[str, int]]:
    """根据后缀解析上传文件，返回带页码、章节和类型的结构化文本块。"""
    suffix = Path(file_name).suffix.lower()
    if suffix not in SUPPORTED_EXTENSIONS:
        raise ValueError("暂不支持该文件类型，请上传 PDF、DOCX、TXT 或 MD 文件。")

    stats = {
        "page_count": 0,
        "table_count": 0,
        "text_length": 0,
        "scanned_page_count": 0,
        "ocr_page_count": 0,
        "ocr_error_count": 0,
        "ocr_error": "",
        "parser_mode": "文本解析",
    }
    blocks: List[Dict[str, Any]] = []

    if suffix == ".pdf":
        try:
            import fitz  # PyMuPDF

            doc = fitz.open(stream=data, filetype="pdf")
            stats["page_count"] = len(doc)
            for page_index, page in enumerate(doc, start=1):
                page_text = clean_text(page.get_text("text"))
                chunk_type = "paragraph"
                if len(page_text) < OCR_TEXT_MIN_CHARS_PER_PAGE:
                    stats["scanned_page_count"] += 1
                    if is_ocr_enabled():
                        try:
                            ocr_result = ocr_pdf_page_with_tesseract(page)
                            if len(ocr_result.text) >= 10:
                                page_text = ocr_result.text
                                chunk_type = "ocr"
                                stats["ocr_page_count"] += 1
                                stats["parser_mode"] = "文本解析 + OCR"
                            else:
                                stats["ocr_error_count"] += 1
                        except Exception as exc:
                            stats["ocr_error_count"] += 1
                            stats["ocr_error"] = str(exc)
                    elif not page_text:
                        stats["parser_mode"] = "扫描页未 OCR"

                if not page_text:
                    continue

                stats["text_length"] += len(page_text)
                blocks.extend(
                    text_to_structured_blocks(
                        page_text,
                        source_file=file_name,
                        page=page_index,
                        default_section=f"第{page_index}页",
                        chunk_type=chunk_type,
                    )
                )
        except Exception as exc:
            raise RuntimeError(f"PDF 解析失败：{exc}") from exc

    elif suffix == ".docx":
        try:
            from docx import Document

            document = Document(io.BytesIO(data))
            section = "正文"
            for paragraph in document.paragraphs:
                text = clean_inline(paragraph.text)
                if not text:
                    continue
                style_name = getattr(paragraph.style, "name", "") or ""
                if style_name.lower().startswith("heading") or is_heading_line(text):
                    section = normalize_heading(text)
                    blocks.append({
                        "source_file": file_name,
                        "page": None,
                        "section": section,
                        "chunk_type": "heading",
                        "text": section,
                        "length": len(section),
                    })
                else:
                    blocks.append({
                        "source_file": file_name,
                        "page": None,
                        "section": section,
                        "chunk_type": "paragraph",
                        "text": text,
                        "length": len(text),
                    })
                stats["text_length"] += len(text)

            for table_index, table in enumerate(document.tables, start=1):
                table_text = _format_docx_table(table, table_index)
                if not table_text:
                    continue
                stats["table_count"] += 1
                stats["text_length"] += len(table_text)
                blocks.append({
                    "source_file": file_name,
                    "page": None,
                    "section": section,
                    "chunk_type": "table",
                    "text": table_text,
                    "length": len(table_text),
                })
        except Exception as exc:
            raise RuntimeError(f"Word 解析失败：{exc}") from exc

    else:  # .txt / .md
        text = _decode_text(data)
        stats["text_length"] = len(clean_text(text))
        blocks.extend(text_to_structured_blocks(text, source_file=file_name))

    readable_length = sum(len(block.get("text", "")) for block in blocks)
    if readable_length < 30:
        if suffix == ".pdf" and stats["scanned_page_count"] > 0 and not is_ocr_enabled():
            raise RuntimeError(
                "检测到扫描版 PDF，但 OCR 未启用。请安装 Tesseract OCR，并在 .env 中设置 "
                "OCR_ENABLE=true、OCR_BACKEND=tesseract、OCR_LANGUAGE=chi_sim+eng。"
            )
        if stats.get("ocr_error"):
            raise RuntimeError(f"扫描版 PDF OCR 失败：{stats['ocr_error']}")
        raise RuntimeError(
            "文档解析出的文本过少。可能是扫描版 PDF、图片型 Word，或文件内容为空。"
            "扫描版 PDF 可启用本地 Tesseract OCR，或先用 MinerU/OCR 转成 Markdown 或 TXT 后再上传。"
        )

    stats["text_length"] = max(stats["text_length"], readable_length)
    if suffix == ".pdf" and stats["scanned_page_count"] > 0 and stats["ocr_page_count"] == 0:
        stats["parser_mode"] = "文本解析，扫描页未 OCR"
    return blocks, stats


def extract_text_from_bytes(file_name: str, data: bytes) -> str:
    """根据后缀解析上传文件。"""
    blocks, _ = extract_blocks_from_bytes(file_name, data)
    return clean_text("\n\n".join(block["text"] for block in blocks))


def _score_text(value: Any) -> str:
    if value is None:
        return "N/A"
    try:
        return f"{float(value):.4f}"
    except (TypeError, ValueError):
        return "N/A"


class UploadedDocumentIndex:
    """临时上传文档检索索引。支持单文档或多文档同时上传。"""

    def __init__(self, chunks: List[Dict[str, Any]], summaries: List[FileSummary]):
        if not chunks:
            raise ValueError("没有可检索的文本块。")
        self.chunks = chunks
        self.summaries = summaries
        self.backend = os.getenv("VECTOR_BACKEND", "tfidf").strip().lower()
        texts = [c["text"] for c in chunks]
        self.vectorizer = TfidfVectorizer(analyzer="char", ngram_range=(2, 4), min_df=1, max_df=0.95)
        self.matrix = self.vectorizer.fit_transform(texts)

        if is_tongyi_backend(self.backend):
            self.embedding_client = TongyiEmbeddingClient()
            self.embeddings = self.embedding_client.embed_texts(texts)
        else:
            self.backend = "tfidf"
            self.embedding_client = None
            self.embeddings = None

    @classmethod
    def from_uploaded_files(cls, uploaded_files: Iterable[Any], chunk_size: int = 800, overlap: int = 120):
        all_chunks: List[Dict[str, Any]] = []
        summaries: List[FileSummary] = []

        for uploaded_file in uploaded_files:
            file_name = uploaded_file.name
            file_data = uploaded_file.getvalue()
            suffix = Path(file_name).suffix.lower()
            blocks, stats = extract_blocks_from_bytes(file_name, file_data)
            chunks = split_structured_blocks(blocks, chunk_size=chunk_size, overlap=overlap)

            summaries.append(
                FileSummary(
                    file_name=file_name,
                    file_type=suffix.replace(".", "").upper(),
                    file_size_mb=round(len(file_data) / 1024 / 1024, 2),
                    text_length=stats["text_length"],
                    chunk_count=len(chunks),
                    page_count=stats["page_count"],
                    table_count=stats["table_count"],
                    scanned_page_count=stats["scanned_page_count"],
                    ocr_page_count=stats["ocr_page_count"],
                    ocr_error_count=stats["ocr_error_count"],
                    parser_mode=stats["parser_mode"],
                )
            )

            for i, chunk in enumerate(chunks):
                item = dict(chunk)
                item.update({
                    "chunk_id": f"{Path(file_name).stem}_{i}",
                    "source_file": file_name,
                    "length": len(chunk["text"]),
                })
                all_chunks.append(item)

        return cls(all_chunks, summaries)

    def retrieve(self, question: str, top_k: int = 5) -> List[Dict[str, Any]]:
        keyword_vec = self.vectorizer.transform([question])
        keyword_scores = cosine_similarity(keyword_vec, self.matrix).ravel()

        if is_tongyi_backend(self.backend):
            query_vec = self.embedding_client.embed_query(question)
            embedding_scores = np.dot(self.embeddings, query_vec)
            scores = hybrid_scores(embedding_scores, keyword_scores)
        else:
            embedding_scores = None
            scores = keyword_scores

        top_indices = scores.argsort()[::-1][:top_k]
        results = []
        for idx in top_indices:
            idx = int(idx)
            item = dict(self.chunks[idx])
            item["score"] = float(scores[idx])
            item["keyword_score"] = float(keyword_scores[idx])
            item["embedding_score"] = float(embedding_scores[idx]) if embedding_scores is not None else None
            item["source_label"] = make_source_label(item, default_source="上传文档")
            results.append(item)
        return results


def generate_answer_with_deepseek(question: str, contexts: List[Dict[str, Any]], history: list | None = None) -> str:
    """根据上传文档检索片段调用 DeepSeek 生成回答。无 Key 时返回本地降级答案。"""
    api_key = os.getenv("DEEPSEEK_API_KEY", "")
    base_url = os.getenv("DEEPSEEK_BASE_URL", "https://api.deepseek.com")
    model = os.getenv("DEEPSEEK_MODEL", "deepseek-v4-flash")

    context_text = "\n\n".join(
        f"片段{i + 1}｜{ctx.get('source_label') or make_source_label(ctx, '上传文档')}｜综合相似度：{ctx.get('score', 0):.4f}"
        f"｜语义分：{_score_text(ctx.get('embedding_score'))}"
        f"｜关键词分：{ctx.get('keyword_score', 0):.4f}\n{ctx.get('text', '')}"
        for i, ctx in enumerate(contexts)
    )

    history_text = ""
    if history:
        for item in history[-3:]:
            history_text += f"用户：{item.get('question', '')}\n助手：{item.get('answer', '')}\n"

    if not contexts or max([c.get("score", 0) for c in contexts]) <= 0:
        return "上传文档中没有找到明确依据。请换一个更贴近文档内容的问题，或检查文档是否解析成功。"

    if not api_key:
        return (
            "当前未配置 DeepSeek API Key，以下为基于上传文档检索片段的本地降级回答：\n\n"
            + "\n\n".join(
                f"【{i + 1}】{ctx.get('source_label') or make_source_label(ctx, '上传文档')}｜综合相似度：{ctx.get('score', 0):.4f}\n{ctx.get('text', '')[:600]}"
                for i, ctx in enumerate(contexts)
            )
        )

    prompt = f"""
你是一个专业、严谨的上传文档问答 AI 智能体。请严格根据“上传文档检索片段”回答用户问题。

回答要求：
1. 先给出简洁结论，再分点解释；
2. 必须优先依据上传文档内容回答；
3. 如果上传文档中没有明确依据，请说明“上传文档中没有找到明确依据”，不要编造；
4. 回答要适合学生理解，结构清晰；
5. 回答中涉及具体信息时，尽量标注来源片段编号，例如“依据片段1/片段3”；
6. 回答结尾写“参考依据：上传文档检索片段”。

历史对话：
{history_text}

用户问题：
{question}

上传文档检索片段：
{context_text}
"""

    try:
        from openai import OpenAI
        client = OpenAI(api_key=api_key, base_url=base_url)
        response = client.chat.completions.create(
            model=model,
            messages=[
                {"role": "system", "content": "你是基于 RAG 的文档问答助手，回答必须基于检索内容。"},
                {"role": "user", "content": prompt},
            ],
            temperature=0.2,
        )
        return response.choices[0].message.content
    except Exception as exc:
        return (
            f"DeepSeek 调用失败，系统已切换为本地检索降级回答。\n\n错误原因：{exc}\n\n"
            + "\n\n".join(
                f"【{i + 1}】{ctx.get('source_label') or make_source_label(ctx, '上传文档')}｜综合相似度：{ctx.get('score', 0):.4f}\n{ctx.get('text', '')[:600]}"
                for i, ctx in enumerate(contexts)
            )
        )
