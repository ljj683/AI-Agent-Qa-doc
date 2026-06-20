from __future__ import annotations

from pathlib import Path

from docx import Document
from docx.oxml import OxmlElement
from docx.shared import Pt
from docx.text.paragraph import Paragraph


DESKTOP_ROOT = Path(r"D:\Users\ljj\Desktop")
OUTPUT_DIR = Path(r"D:\AI-Agent-Qa\output\documents")
OUTPUT_DOCX = OUTPUT_DIR / "AI-Agent-Qa-updated.docx"


PARAGRAPH_UPDATES = {
    3: "开发方式：PyCharm + Streamlit + Dify + DeepSeek + 通义 Embedding + Tesseract OCR",
    5: (
        "AI-Agent-Qa 是一个面向多格式文档问答场景设计的 AI 智能体系统。系统支持用户上传 PDF、Word、TXT、Markdown "
        "等文档，自动完成文本型 PDF 解析、扫描版 PDF OCR、Word 表格结构化、标题感知分块、通义 Embedding + TF-IDF "
        "混合检索和大模型回答生成，并在页面中展示回答依据、页码来源、章节信息、片段类型和相似度分数。"
    ),
    7: (
        "项目采用 Streamlit 作为自研 Web 应用展示入口，Dify 作为智能体工作流平台展示入口。Streamlit 侧重点在于代码实现和核心算法流程，"
        "已经支持通义 Embedding + TF-IDF 混合检索、扫描 PDF OCR、来源引用增强和更专业的交互界面；Dify 侧重点在于智能体编排、"
        "文档提取、语义检索和平台化发布能力。"
    ),
    12: (
        "系统需要能够解析 PDF、Word、TXT 和 Markdown 文档，并将文档内容整理为带页码、章节、表格类型和 OCR 标记的可检索文本片段；"
        "需要完成标题感知分块、通义 Embedding 语义向量化、TF-IDF 关键词索引和混合检索；最终需要搭建智能体界面，"
        "使用户能够上传文档并进行自然语言问答。"
    ),
    14: (
        "在基础功能之上，系统进一步接入 DeepSeek 大模型提升 Streamlit 端回答质量，支持多文档同时上传、跨文档问答、扫描版 PDF OCR "
        "和来源引用增强，并通过 GitHub 与 Streamlit Cloud 完成公网部署。同时，项目在 Dify 中搭建 DocMind 多文档问答智能体，"
        "展示知识库检索、文件上传和平台化智能体发布能力。"
    ),
    16: "支持 PDF、Word、TXT、Markdown 等多格式文档上传、解析、OCR 识别与结构化处理。",
    18: "通过通义 Embedding + TF-IDF 混合检索实现语义召回与关键词精确匹配。",
    21: (
        "通过 Streamlit 和 Dify 展示自研系统与智能体平台两类实现方式，其中 Streamlit 侧使用通义 Embedding + TF-IDF 混合检索，"
        "Dify 侧展示平台化知识库语义检索能力。"
    ),
    23: (
        "系统整体采用“文档解析与 OCR-结构化预处理-混合检索-大模型生成-来源展示”的流程。用户上传文档后，系统首先提取文本内容；"
        "对于疑似扫描页，可调用本地 Tesseract OCR 识别页面文字；随后系统保留页码、章节、表格和片段类型等元数据，"
        "构建通义 Embedding 语义向量索引和 TF-IDF 关键词索引。用户提问时，系统融合语义分与关键词分，选取最相关的 Top-K "
        "片段交给 DeepSeek 生成回答。"
    ),
    25: (
        "系统中的 Streamlit 应用是主要的自研实现部分，覆盖从文档解析、OCR、标题感知分块、混合检索到问答展示的完整流程；"
        "Dify 应用用于补充展示智能体工作流编排、知识库语义检索和平台化发布能力，形成“代码实现 + 平台搭建”的组合方案。"
    ),
    32: "用户临时上传的 PDF、Word、TXT、Markdown 文档，用于实现即时文档问答，并支持扫描版 PDF OCR 识别。",
    34: (
        "PDF 文档优先通过 PyMuPDF 进行文本提取；当页面直接提取字符数过少时，系统会将其识别为疑似扫描页，并在本地 OCR "
        "开启时调用 Tesseract OCR 识别页面文字。Word 文档通过 python-docx 解析，其中表格会被结构化为“列名 + 行字段”的文本；"
        "TXT 和 Markdown 文档直接读取文本内容，并根据标题进行结构化分块。"
    ),
    36: (
        "系统会对解析后的文本进行基础清洗，包括去除多余空行、异常空格、无效字符和过短片段，统一编码和换行格式。清洗后的长文档会采用"
        "标题感知分块策略，每个文本块保留 source_file、chunk_id、page、section、chunk_type 等元数据，方便展示页码来源、章节信息和表格/OCR 类型。"
    ),
    38: (
        "文档分块后，系统使用通义 Embedding 将文本片段转换为语义向量，同时使用 TF-IDF 构建关键词检索索引，并保存文本片段、"
        "片段元数据、Embedding 向量和 TF-IDF 矩阵。用户提问时，系统分别计算语义相似度和关键词相似度，再融合为综合相似度进行 Top-K 召回。"
    ),
    44: (
        "上传文档问答是系统的核心功能。用户在 Streamlit 页面上传文档后，系统自动识别文件类型并提取文本内容；文本型 PDF 直接解析，"
        "扫描版 PDF 可通过 Tesseract OCR 识别，Word 表格会被结构化处理。随后系统进行文本清洗、标题感知分块，并构建临时混合检索索引。"
        "用户提出问题后，系统检索相关片段，并将片段作为上下文传入 DeepSeek 生成回答。"
    ),
    45: (
        "页面中会展示生成回答、来源文件、页码、章节、片段类型、综合相似度、语义分和关键词分，使用户能够判断回答依据来自哪一份文档、"
        "哪一页和哪一个章节。该设计减少了大模型直接凭空生成内容的风险。"
    ),
    52: (
        "RAG 检索增强部分采用通义 Embedding + TF-IDF 混合检索。Embedding 负责语义召回，TF-IDF 负责关键词精确匹配，系统对两类分数"
        "进行归一化融合后选取 Top-K 片段作为回答依据。相似度分数主要用于比较同一次检索中不同片段的相对相关性，不同向量后端的分数分布"
        "可能不同，因此页面对综合分、语义分和关键词分进行了分开展示。"
    ),
    63: (
        "新版 Dify 部分主要体现智能体平台搭建、文件上传、文档提取器、知识库检索、条件分支、提示词工程和 Embedding 语义向量检索能力。"
        "Streamlit 自研系统则进一步实现了通义 Embedding + TF-IDF 混合检索、来源引用增强和扫描版 PDF OCR，二者分别体现代码实现能力与"
        "平台化智能体搭建能力。"
    ),
    66: (
        "项目代码通过 GitHub 进行托管，并使用 Streamlit Cloud 完成公网部署。部署时主入口文件为 src/streamlit_app.py，环境变量通过 "
        "Streamlit Secrets 配置，包括 DeepSeek API Key、通义 DashScope Key、模型名称和检索参数。OCR 属于本地增强能力，部署环境未安装 "
        "Tesseract 时可关闭 OCR 或先将扫描件转换为 Markdown/TXT。"
    ),
    67: (
        "部署后的 Web 应用包括上传文档问答、内置知识库问答、模型评估结果和项目说明四个主要页面。页面经过重新设计，包含专业化首页、"
        "能力卡片、运行状态、OCR 状态、来源引用和更清晰的检索片段展示。"
    ),
    68: "上传文档问答：支持多格式、多文档上传、扫描版 PDF OCR、表格结构化，并展示回答依据。",
    69: "内置知识库问答：基于整理后的课程资料和 AI 资料进行通义 Embedding + TF-IDF 混合检索问答。",
    73: (
        "系统测试主要围绕上传文档问答、扫描版 PDF OCR、跨文档问答、内置知识库问答、模型评估展示和部署访问六个方面进行。"
        "测试结果表明，系统能够完成文档解析、OCR 识别、混合检索匹配、来源引用展示和回答生成。"
    ),
    78: (
        "本项目完成了多格式文档问答智能体的主要功能，实现了文档解析、扫描 PDF OCR、Word 表格结构化、标题感知分块、"
        "通义 Embedding + TF-IDF 混合检索、DeepSeek 回答生成、多文档上传与跨文档问答、来源引用增强、文本分类模型评估、"
        "Dify 语义检索和公网部署。"
    ),
    79: (
        "项目仍有一些可以继续优化的方向。当前 Streamlit 自研检索模块已经升级为通义 Embedding + TF-IDF 混合检索，并加入 OCR、"
        "页码来源和表格结构化处理。后续可以进一步增加 Rerank 重排序、持久化知识库管理、文档增量索引、OCR 质量评估和更细粒度的引用标注，"
        "以提升系统的工程完整度和产品化程度。"
    ),
}


TABLE_UPDATES = {
    (0, 1, 1): "实现文档上传、OCR 解析、标题感知分块、混合检索、回答生成、来源引用与模型评估等页面交互。",
    (0, 2, 1): "基于课程资料、AIGC 白皮书、AI Index Report 和核心知识点补充文件构建本地多文档知识库，支持通义 Embedding + TF-IDF 混合检索。",
    (1, 2, 1): "解析、OCR、清洗、去重、标题感知分块、页码/章节/表格类型元数据记录",
    (1, 3, 1): "通义 Embedding、TF-IDF、混合相似度、Top-K 检索",
    (1, 3, 2): "融合语义召回和关键词匹配，从文档片段中选出与用户问题最相关的内容。",
    (1, 5, 1): "Streamlit、Dify（语义检索）、OCR 状态与来源引用展示",
    (1, 5, 2): "提供上传问答、知识库问答、模型评估、扫描 PDF OCR、来源片段追溯和智能体发布能力。",
    (2, 1, 1): "解析、OCR、清洗、标题感知分块、记录页码/章节/表格类型、通义 Embedding + TF-IDF 混合索引",
    (2, 1, 2): "用于 RAG 混合检索增强问答。",
    (2, 2, 1): "即时解析、扫描页 OCR、结构化分块、构建临时混合检索索引",
}


def find_source_docx() -> Path:
    matches = sorted(DESKTOP_ROOT.rglob("AI-Agent-Qa.docx"))
    if not matches:
        raise FileNotFoundError("未在桌面目录下找到 AI-Agent-Qa.docx")
    return matches[0]


def set_paragraph_text(paragraph: Paragraph, text: str) -> None:
    if paragraph.runs:
        paragraph.runs[0].text = text
        for run in paragraph.runs[1:]:
            run.text = ""
    else:
        paragraph.add_run(text)


def insert_paragraph_after(paragraph: Paragraph, text: str = "", style=None) -> Paragraph:
    new_p = OxmlElement("w:p")
    paragraph._p.addnext(new_p)
    new_para = Paragraph(new_p, paragraph._parent)
    if text:
        new_para.add_run(text)
    if style is not None:
        new_para.style = style
    return new_para


def set_cell_text(cell, text: str) -> None:
    cell.text = text
    for paragraph in cell.paragraphs:
        for run in paragraph.runs:
            run.font.name = "Microsoft YaHei"
            run.font.size = Pt(10)


def update_paragraphs(doc: Document) -> int:
    changed = 0
    for index, text in PARAGRAPH_UPDATES.items():
        if index >= len(doc.paragraphs):
            raise IndexError(f"文档段落数量不足，无法更新第 {index} 段")
        set_paragraph_text(doc.paragraphs[index], text)
        changed += 1
    return changed


def update_tables(doc: Document) -> int:
    changed = 0
    for table_index, row_index, cell_index in TABLE_UPDATES:
        text = TABLE_UPDATES[(table_index, row_index, cell_index)]
        set_cell_text(doc.tables[table_index].cell(row_index, cell_index), text)
        changed += 1

    test_table = doc.tables[5]
    append_test_row(
        test_table,
        "扫描版 PDF OCR",
        "请总结这份扫描版 PDF 的主要内容。",
        "系统识别扫描页文字，并展示 OCR 页数、页码来源和相关片段。",
    )
    append_test_row(
        test_table,
        "来源引用增强",
        "回答依据来自哪一页或哪一章节？",
        "系统展示文件名、页码、章节、片段类型、综合分、语义分和关键词分。",
    )
    changed += 2
    return changed


def append_test_row(table, col1: str, col2: str, col3: str) -> None:
    row = table.add_row()
    values = (col1, col2, col3)
    for idx, value in enumerate(values):
        set_cell_text(row.cells[idx], value)


def add_update_note(doc: Document) -> bool:
    for paragraph in doc.paragraphs:
        if paragraph.text.strip() == "10. 总结与不足":
            try:
                heading_style = doc.styles["Heading 2"]
            except Exception:
                heading_style = paragraph.style
            heading = insert_paragraph_after(paragraph, "10.1 本次版本更新说明", heading_style)
            insert_paragraph_after(
                heading,
                (
                    "本次更新将原 Streamlit 侧的轻量检索流程升级为更接近真实知识库产品的实现：一是接入通义 Embedding 与 TF-IDF "
                    "混合检索，兼顾语义召回和关键词精确匹配；二是增加页码来源、章节标题、表格类型和 OCR 标记等元数据，提升回答可追溯性；"
                    "三是支持本地 Tesseract OCR 识别扫描版 PDF，并在页面展示扫描页数、OCR 页数和解析方式；四是优化 UI，使检索片段可以显示"
                    "综合分、语义分和关键词分。"
                ),
            )
            return True
    return False


def main() -> None:
    source_docx = find_source_docx()
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    doc = Document(source_docx)

    paragraph_changes = update_paragraphs(doc)
    table_changes = update_tables(doc)
    note_added = add_update_note(doc)

    doc.save(OUTPUT_DOCX)
    print(f"source={source_docx}")
    print(f"saved={OUTPUT_DOCX}")
    print(f"paragraph_changes={paragraph_changes}")
    print(f"table_changes={table_changes}")
    print(f"note_added={note_added}")


if __name__ == "__main__":
    main()
