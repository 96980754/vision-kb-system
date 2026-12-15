"""本地离线 OpenAI 兼容文本嵌入服务（默认 BAAI/bge-m3，1024 维，8192 窗口）。

默认通过 ONNX Runtime 运行量化版 BAAI/bge-m3（零 PyTorch 依赖，支持中英混排与型号编码），
同时兼容在 .env 中切换其他 fastembed 模型，或在 rag_service 中直接指向 8k 商业 Embedding API。
"""

from __future__ import annotations

import base64
import os
from contextlib import asynccontextmanager
from typing import Any, Literal, Protocol

import numpy as np
import onnxruntime as ort
import uvicorn
from fastapi import FastAPI, HTTPException
from fastembed import TextEmbedding
from huggingface_hub import hf_hub_download
from pydantic import BaseModel, ConfigDict, Field
from tokenizers import Tokenizer

DEFAULT_MODEL = "BAAI/bge-m3"
BGE_M3_ONNX_REPO = "gpahal/bge-m3-onnx-int8"
BGE_M3_ALIASES = {"BAAI/bge-m3", "bge-m3", BGE_M3_ONNX_REPO}


class EmbedderBackend(Protocol):
    dim: int

    def embed(self, texts: list[str]) -> list[np.ndarray]: ...


class OnnxBgeM3Embedder:
    """基于 ONNX Runtime 的 BAAI/bge-m3 推理封装（8192 窗口，1024 维，已 L2 归一化）。"""

    def __init__(self, cache_dir: str, max_length: int = 8192, batch_size: int = 8) -> None:
        onnx_repo = os.getenv("BGE_M3_ONNX_REPO", BGE_M3_ONNX_REPO)
        model_path = hf_hub_download(repo_id=onnx_repo, filename="model_quantized.onnx", cache_dir=cache_dir)
        tok_path = hf_hub_download(repo_id=onnx_repo, filename="tokenizer.json", cache_dir=cache_dir)

        self._tokenizer = Tokenizer.from_file(tok_path)
        pad_id = self._tokenizer.token_to_id("<pad>")
        pad_id = 1 if pad_id is None else int(pad_id)
        self._tokenizer.enable_truncation(max_length=max_length)
        self._tokenizer.enable_padding(pad_id=pad_id, pad_token="<pad>")

        sess_opts = ort.SessionOptions()
        sess_opts.graph_optimization_level = ort.GraphOptimizationLevel.ORT_ENABLE_ALL
        self._session = ort.InferenceSession(model_path, sess_options=sess_opts, providers=["CPUExecutionProvider"])
        self._output_name = self._session.get_outputs()[0].name
        self._batch_size = max(1, batch_size)
        self.dim = int(len(self.embed(["warmup"])[0]))

    def embed(self, texts: list[str]) -> list[np.ndarray]:
        vectors: list[np.ndarray] = []
        for start in range(0, len(texts), self._batch_size):
            batch = texts[start : start + self._batch_size]
            encoded = self._tokenizer.encode_batch(batch)
            input_ids = np.asarray([e.ids for e in encoded], dtype=np.int64)
            attention_mask = np.asarray([e.attention_mask for e in encoded], dtype=np.int64)
            dense = self._session.run(
                [self._output_name],
                {"input_ids": input_ids, "attention_mask": attention_mask},
            )[0]
            dense_arr = np.asarray(dense, dtype=np.float32)
            norms = np.linalg.norm(dense_arr, axis=-1, keepdims=True)
            dense_arr = dense_arr / np.maximum(norms, 1e-12)
            vectors.extend(dense_arr[i] for i in range(dense_arr.shape[0]))
        return vectors


class FastEmbedBackend:
    """其他 fastembed 内置模型的通用后端。"""

    def __init__(self, model_name: str, cache_dir: str) -> None:
        self._model = TextEmbedding(model_name=model_name, cache_dir=cache_dir)
        probe = next(self._model.embed(["warmup"]))
        self.dim = int(len(probe))

    def embed(self, texts: list[str]) -> list[np.ndarray]:
        return [np.asarray(v, dtype=np.float32) for v in self._model.embed(texts)]


_BACKEND: EmbedderBackend | None = None
_MODEL_NAME: str = DEFAULT_MODEL
_MAX_TOKEN_SIZE: int = 8192


class EmbeddingRequest(BaseModel):
    model_config = ConfigDict(extra="ignore")

    input: str | list[str]
    model: str | None = None
    encoding_format: Literal["float", "base64"] = "float"
    dimensions: int | None = Field(default=None, ge=1)


def _load_backend() -> tuple[EmbedderBackend, str, int]:
    model_name = os.getenv("EMBEDDING_MODEL", DEFAULT_MODEL).strip() or DEFAULT_MODEL
    cache_dir = os.getenv("EMBEDDING_CACHE_DIR", "/app/cache")
    max_tokens = int(os.getenv("EMBEDDING_MAX_TOKEN_SIZE", "8192"))
    os.makedirs(cache_dir, exist_ok=True)
    if model_name in BGE_M3_ALIASES:
        backend: EmbedderBackend = OnnxBgeM3Embedder(cache_dir=cache_dir, max_length=max_tokens)
    else:
        backend = FastEmbedBackend(model_name=model_name, cache_dir=cache_dir)
    return backend, model_name, max_tokens


@asynccontextmanager
async def lifespan(_app: FastAPI):
    global _BACKEND, _MODEL_NAME, _MAX_TOKEN_SIZE
    _BACKEND, _MODEL_NAME, _MAX_TOKEN_SIZE = _load_backend()
    yield


api = FastAPI(title="Vision KB Local Embedding Service", lifespan=lifespan)


@api.get("/health")
def health() -> dict[str, Any]:
    return {
        "status": "ok" if _BACKEND is not None else "loading",
        "model": _MODEL_NAME,
        "dim": _BACKEND.dim if _BACKEND is not None else 0,
        "max_token_size": _MAX_TOKEN_SIZE,
    }


@api.get("/v1/models")
def list_models() -> dict[str, Any]:
    return {
        "object": "list",
        "data": [{"id": _MODEL_NAME, "object": "model", "owned_by": "local-onnx"}],
    }


def _encode_vector(vec: np.ndarray, encoding_format: Literal["float", "base64"]) -> list[float] | str:
    arr = np.asarray(vec, dtype=np.float32)
    if encoding_format == "base64":
        return base64.b64encode(arr.tobytes()).decode("ascii")
    return arr.tolist()


@api.post("/v1/embeddings")
def create_embeddings(req: EmbeddingRequest) -> dict[str, Any]:
    if _BACKEND is None:
        raise HTTPException(status_code=503, detail="Embedding model not initialized")
    texts = [req.input] if isinstance(req.input, str) else list(req.input)
    if not texts:
        return {
            "object": "list",
            "data": [],
            "model": req.model or _MODEL_NAME,
            "usage": {"prompt_tokens": 0, "total_tokens": 0},
        }
    vectors = _BACKEND.embed(texts)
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
