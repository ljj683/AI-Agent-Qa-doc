from __future__ import annotations

import os
import time
from typing import Sequence

import numpy as np


TONGYI_BACKENDS = {"tongyi", "tongyi_embedding", "dashscope", "qwen_embedding", "aliyun_embedding"}
DEFAULT_TONGYI_BASE_URL = "https://dashscope.aliyuncs.com/compatible-mode/v1"
DEFAULT_TONGYI_EMBEDDING_MODEL = "text-embedding-v4"


def is_tongyi_backend(backend: str | None) -> bool:
    return (backend or "").strip().lower() in TONGYI_BACKENDS


def normalize_embeddings(embeddings: np.ndarray) -> np.ndarray:
    norms = np.linalg.norm(embeddings, axis=1, keepdims=True)
    return embeddings / np.maximum(norms, 1e-12)


def get_tongyi_api_key() -> str:
    return (
        os.getenv("DASHSCOPE_API_KEY")
        or os.getenv("TONGYI_API_KEY")
        or os.getenv("ALIYUN_DASHSCOPE_API_KEY")
        or ""
    )


class TongyiEmbeddingClient:
    """DashScope OpenAI-compatible embedding client."""

    def __init__(
        self,
        api_key: str | None = None,
        base_url: str | None = None,
        model: str | None = None,
        dimensions: str | int | None = None,
        batch_size: int | None = None,
        max_retries: int = 2,
    ):
        self.api_key = api_key or get_tongyi_api_key()
        self.base_url = base_url or os.getenv("TONGYI_BASE_URL", DEFAULT_TONGYI_BASE_URL)
        self.model = model or os.getenv("TONGYI_EMBEDDING_MODEL", DEFAULT_TONGYI_EMBEDDING_MODEL)
        self.batch_size = batch_size or int(os.getenv("TONGYI_EMBEDDING_BATCH_SIZE", "10"))
        self.max_retries = max_retries
        self.dimensions = dimensions if dimensions is not None else os.getenv("TONGYI_EMBEDDING_DIMENSIONS", "")

        if not self.api_key:
            raise RuntimeError(
                "未配置通义 DashScope API Key。请在 .env 中设置 DASHSCOPE_API_KEY，"
                "或设置 TONGYI_API_KEY。"
            )

        try:
            from openai import OpenAI
        except Exception as exc:
            raise RuntimeError("缺少 openai 依赖，请先运行 pip install -r requirements.txt。") from exc

        self.client = OpenAI(api_key=self.api_key, base_url=self.base_url)

    def embed_texts(self, texts: Sequence[str]) -> np.ndarray:
        cleaned_texts = [(text or " ").strip() or " " for text in texts]
        if not cleaned_texts:
            return np.empty((0, 0), dtype=np.float32)

        vectors: list[list[float]] = []
        for start in range(0, len(cleaned_texts), self.batch_size):
            batch = cleaned_texts[start : start + self.batch_size]
            vectors.extend(self._embed_batch(batch))

        return normalize_embeddings(np.asarray(vectors, dtype=np.float32))

    def embed_query(self, text: str) -> np.ndarray:
        return self.embed_texts([text])[0]

    def _embed_batch(self, batch: Sequence[str]) -> list[list[float]]:
        request_args = {
            "model": self.model,
            "input": list(batch),
        }
        if self.dimensions:
            request_args["dimensions"] = int(self.dimensions)

        last_error: Exception | None = None
        for attempt in range(self.max_retries + 1):
            try:
                response = self.client.embeddings.create(**request_args)
                return [item.embedding for item in response.data]
            except Exception as exc:
                last_error = exc
                if attempt >= self.max_retries:
                    break
                time.sleep(1.5 * (attempt + 1))

        raise RuntimeError(f"通义 Embedding 调用失败：{last_error}") from last_error
