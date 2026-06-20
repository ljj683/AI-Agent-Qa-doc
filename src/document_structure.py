from __future__ import annotations

import re
from typing import Any, Dict, Iterable, List


HEADING_PATTERNS = [
    r"^#{1,6}\s+.+$",
    r"^第[一二三四五六七八九十百千万0-9]+[章节篇部分].{0,40}$",
    r"^[一二三四五六七八九十]+[、.．]\s*.{1,50}$",
    r"^\d+(\.\d+){0,4}[、.．\s]\s*.{1,60}$",
    r"^(摘要|引言|目录|结论|参考文献|附录|背景|方法|实验|结果|讨论|总结)$",
]


def clean_text(text: str) -> str:
    text = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f]", "", text or "")
    text = re.sub(r"\n{3,}", "\n\n", text)
    text = re.sub(r"[ \t]{2,}", " ", text)
    return text.strip()


def clean_inline(text: str) -> str:
    return re.sub(r"\s+", " ", clean_text(text)).strip()


def is_heading_line(line: str) -> bool:
    line = clean_inline(line)
    if not line or len(line) > 90:
        return False
    if line.endswith(("。", "，", "；", "：")) and not line.startswith("#"):
        return False
    return any(re.match(pattern, line) for pattern in HEADING_PATTERNS)


def normalize_heading(line: str) -> str:
    line = clean_inline(line)
    return re.sub(r"^#{1,6}\s+", "", line).strip() or "正文"


def text_to_structured_blocks(
    text: str,
    source_file: str,
    page: int | None = None,
    default_section: str = "正文",
    chunk_type: str = "paragraph",
) -> List[Dict[str, Any]]:
    """Convert plain text into paragraph blocks while tracking headings."""
    text = clean_text(text)
    if not text:
        return []

    blocks: List[Dict[str, Any]] = []
    section = default_section
    paragraph_lines: List[str] = []

    def flush_paragraph():
        if not paragraph_lines:
            return
        paragraph = clean_inline(" ".join(paragraph_lines))
        paragraph_lines.clear()
        if len(paragraph) < 20:
            return
        blocks.append(
            {
                "source_file": source_file,
                "page": page,
                "section": section,
                "chunk_type": chunk_type,
                "text": paragraph,
                "length": len(paragraph),
            }
        )

    for raw_line in text.splitlines():
        line = clean_inline(raw_line)
        if not line:
            flush_paragraph()
            continue

        if is_heading_line(line):
            flush_paragraph()
            section = normalize_heading(line)
            blocks.append(
                {
                    "source_file": source_file,
                    "page": page,
                    "section": section,
                    "chunk_type": "heading",
                    "text": section,
                    "length": len(section),
                }
            )
            continue

        paragraph_lines.append(line)

    flush_paragraph()
    return blocks


def split_structured_blocks(
    blocks: Iterable[Dict[str, Any]],
    chunk_size: int = 800,
    overlap: int = 120,
    min_length: int = 30,
) -> List[Dict[str, Any]]:
    if chunk_size <= overlap:
        raise ValueError("chunk_size 必须大于 overlap")

    chunks: List[Dict[str, Any]] = []
    for block in blocks:
        text = clean_inline(str(block.get("text", "")))
        if not text:
            continue

        chunk_type = block.get("chunk_type", "paragraph")
        if chunk_type == "heading" and len(text) < min_length:
            continue

        if chunk_type == "table" or len(text) <= chunk_size:
            if len(text) >= min_length or chunk_type == "table":
                item = dict(block)
                item["text"] = text
                item["length"] = len(text)
                chunks.append(item)
            continue

        start = 0
        part_index = 1
        while start < len(text):
            end = start + chunk_size
            piece = text[start:end].strip()
            if len(piece) >= min_length:
                item = dict(block)
                item["text"] = piece
                item["length"] = len(piece)
                item["chunk_part"] = part_index
                chunks.append(item)
                part_index += 1
            start += chunk_size - overlap

    return chunks


def make_source_label(item: Dict[str, Any], default_source: str = "文档") -> str:
    source = item.get("source_file") or default_source
    parts = [str(source)]
    page = item.get("page")
    if page not in (None, "", 0):
        parts.append(f"第{page}页")
    section = item.get("section")
    if section and section != "正文":
        parts.append(f"章节：{section}")
    chunk_type = item.get("chunk_type")
    type_map = {
        "table": "表格",
        "paragraph": "正文",
        "text": "正文",
        "ocr": "OCR",
        "heading": "标题",
    }
    if chunk_type in type_map:
        parts.append(type_map[chunk_type])
    return "｜".join(parts)
