import json
from pathlib import Path
from src.config import PARSED_DIR, STORAGE_DIR
from src.document_structure import clean_inline, split_structured_blocks, text_to_structured_blocks


def build_chunks(input_dir: Path = PARSED_DIR, output_path: Path = STORAGE_DIR / "chunks.jsonl"):
    STORAGE_DIR.mkdir(parents=True, exist_ok=True)
    chunk_records = []

    for file_path in input_dir.glob("*.txt"):
        raw_text = file_path.read_text(encoding="utf-8", errors="ignore")
        if not raw_text or len(raw_text.strip()) == 0:
            continue
        cleaned = clean_inline(raw_text)
        if len(cleaned) < 100:
            continue
        blocks = text_to_structured_blocks(raw_text, source_file=file_path.name)
        chunks = split_structured_blocks(blocks, chunk_size=500, overlap=100, min_length=50)
        for i, chunk in enumerate(chunks):
            item = dict(chunk)
            item.update({
                "chunk_id": f"{file_path.stem}_{i}",
                "source_file": file_path.name,
                "length": len(chunk["text"]),
            })
            chunk_records.append(item)

    # 去重
    unique = {}
    for item in chunk_records:
        unique[item["text"]] = item
    final_records = list(unique.values())

    with output_path.open("w", encoding="utf-8") as f:
        for item in final_records:
            f.write(json.dumps(item, ensure_ascii=False) + "\n")

    print(f"共生成 {len(final_records)} 个有效文本块：{output_path}")
    return final_records


if __name__ == "__main__":
    build_chunks()
