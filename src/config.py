import os
from pathlib import Path
from dotenv import load_dotenv

ROOT_DIR = Path(__file__).resolve().parents[1]
load_dotenv(ROOT_DIR / ".env")

DEEPSEEK_API_KEY = os.getenv("DEEPSEEK_API_KEY", "")
DEEPSEEK_BASE_URL = os.getenv("DEEPSEEK_BASE_URL", "https://api.deepseek.com")
DEEPSEEK_MODEL = os.getenv("DEEPSEEK_MODEL", "deepseek-v4-flash")

EMBEDDING_MODEL = os.getenv("EMBEDDING_MODEL", "paraphrase-multilingual-MiniLM-L12-v2")
TOP_K = int(os.getenv("TOP_K", "5"))
VECTOR_BACKEND = os.getenv("VECTOR_BACKEND", "tfidf")  # 可选：tongyi_embedding / tfidf

# 通义 DashScope Embedding 配置。兼容 OpenAI SDK 调用方式。
DASHSCOPE_API_KEY = os.getenv("DASHSCOPE_API_KEY", os.getenv("TONGYI_API_KEY", ""))
TONGYI_BASE_URL = os.getenv("TONGYI_BASE_URL", "https://dashscope.aliyuncs.com/compatible-mode/v1")
TONGYI_EMBEDDING_MODEL = os.getenv("TONGYI_EMBEDDING_MODEL", "text-embedding-v4")
TONGYI_EMBEDDING_DIMENSIONS = os.getenv("TONGYI_EMBEDDING_DIMENSIONS", "")
TONGYI_EMBEDDING_BATCH_SIZE = int(os.getenv("TONGYI_EMBEDDING_BATCH_SIZE", "10"))

# OCR 配置。默认关闭，文本型 PDF 不受影响；扫描版 PDF 可在本地安装 Tesseract 后开启。
OCR_ENABLE = os.getenv("OCR_ENABLE", "false").strip().lower() in {"1", "true", "yes", "on"}
OCR_BACKEND = os.getenv("OCR_BACKEND", "tesseract")
OCR_LANGUAGE = os.getenv("OCR_LANGUAGE", "chi_sim+eng")
OCR_DPI = int(os.getenv("OCR_DPI", "220"))
OCR_TEXT_MIN_CHARS_PER_PAGE = int(os.getenv("OCR_TEXT_MIN_CHARS_PER_PAGE", "40"))
TESSERACT_CMD = os.getenv("TESSERACT_CMD", "")

DATA_DIR = ROOT_DIR / "data"
RAW_DOCS_DIR = DATA_DIR / "raw_docs"
PARSED_DIR = DATA_DIR / "parsed"
LABELS_DIR = DATA_DIR / "labels"
STORAGE_DIR = ROOT_DIR / "storage"
REPORTS_DIR = ROOT_DIR / "reports"
