"""本地离线 OpenAI 兼容文本嵌入服务（基于 fastembed ONNX Runtime）。

为 LightRAG 提供无需外网 GPU 依赖的 /v1/embeddings 接口，默认加载中文优化模型 BAAI/bge-small-zh-v1.5（512 维）。
"""

from __future__ import annotations

import base64
import os
from contextlib import asynccontextmanager
from typing import Any, Literal

import numpy as np
import uvicorn
from fastapi import FastAPI, HTTPException
from fastembed import TextEmbedding
from pydantic import BaseModel, ConfigDict, Field

DEFAULT_MODEL = "BAAI/bge-small-zh-v1.5"
_MODEL: TextEmbedding | None = None
_MODEL_NAME: str = DEFAULT_MODEL
_EMBEDDING_DIM: int = 512


class EmbeddingRequest(BaseModel):
    model_config = ConfigDict(extra="ignore")

    input: str | list[str]
    model: str | None = None
    encoding_format: Literal["float", "base64"] = "float"
    dimensions: int | None = Field(default=None, ge=1)


def _load_model() -> tuple[TextEmbedding, str, int]:
    model_name = os.getenv("EMBEDDING_MODEL", DEFAULT_MODEL)
    cache_dir = os.getenv("EMBEDDING_CACHE_DIR", "/app/cache")
    os.makedirs(cache_dir, exist_ok=True)
    embedder = TextEmbedding(model_name=model_name, cache_dir=cache_dir)
    probe = next(embedder.embed(["warmup"]))
    return embedder, model_name, int(len(probe))


@asynccontextmanager
async def lifespan(_app: FastAPI):
    global _MODEL, _MODEL_NAME, _EMBEDDING_DIM
    _MODEL, _MODEL_NAME, _EMBEDDING_DIM = _load_model()
    yield


api = FastAPI(title="Vision KB Local Embedding Service", lifespan=lifespan)


@api.get("/health")
def health() -> dict[str, Any]:
    return {
        "status": "ok" if _MODEL is not None else "loading",
        "model": _MODEL_NAME,
        "dim": _EMBEDDING_DIM,
    }


@api.get("/v1/models")
def list_models() -> dict[str, Any]:
    return {
        "object": "list",
        "data": [{"id": _MODEL_NAME, "object": "model", "owned_by": "local-fastembed"}],
    }


def _encode_vector(vec: np.ndarray, encoding_format: Literal["float", "base64"]) -> list[float] | str:
    arr = np.asarray(vec, dtype=np.float32)
    if encoding_format == "base64":
        return base64.b64encode(arr.tobytes()).decode("ascii")
    return arr.tolist()


@api.post("/v1/embeddings")
def create_embeddings(req: EmbeddingRequest) -> dict[str, Any]:
    if _MODEL is None:
        raise HTTPException(status_code=503, detail="Embedding model not initialized")
    texts = [req.input] if isinstance(req.input, str) else list(req.input)
    if not texts:
        return {
            "object": "list",
            "data": [],
            "model": req.model or _MODEL_NAME,
            "usage": {"prompt_tokens": 0, "total_tokens": 0},
        }
    vectors = list(_MODEL.embed(texts))
    data = [
        {
            "object": "embedding",
            "index": idx,
            "embedding": _encode_vector(vec, req.encoding_format),
        }
        for idx, vec in enumerate(vectors)
    ]
    approx_tokens = sum(max(1, len(t)) for t in texts)
    return {
        "object": "list",
        "data": data,
        "model": req.model or _MODEL_NAME,
        "usage": {"prompt_tokens": approx_tokens, "total_tokens": approx_tokens},
    }


if __name__ == "__main__":
    host = os.getenv("EMBEDDING_HOST", "0.0.0.0")
    port = int(os.getenv("EMBEDDING_PORT", "8080"))
    uvicorn.run(api, host=host, port=port)
