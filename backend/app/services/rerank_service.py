from functools import lru_cache

from sentence_transformers import CrossEncoder

from app.config import settings


# ---------------------------------------------------------------------------
# RERANKER DEPLOYMENT NOTE
# Model: BAAI/bge-reranker-v2-m3  (multilingual EN/FR/AR cross-encoder, ~2.27GB)
# Dev laptop: SLOW on CPU. Keep USE_RERANKER=false for local development.
# Company station (RTX 4080, 16GB VRAM): run on GPU for real speed.
#   -> CrossEncoder(settings.RERANK_MODEL, device="cuda")
# Future option: if Ollama adds /api/rerank, swap this CrossEncoder for an
#   Ollama call to keep one runtime. (Ollama 0.30.10 does NOT support it yet.)
# ---------------------------------------------------------------------------



@lru_cache(maxsize=1)
def _get_reranker() -> CrossEncoder:
    # Load once and reuse. First call may be slow because it downloads/loads the model.
    return CrossEncoder(settings.RERANK_MODEL,device = settings.RERANK_DEVICE)


def rerank_chunks(question: str, chunks: list[dict], top_k: int) -> list[dict]:
    scorable = [
        item
        for item in chunks
        if item.get("payload") and item["payload"].get("text")
    ]

    if not scorable:
        return []

    pairs = [[question, item["payload"]["text"]] for item in scorable]
    scores = _get_reranker().predict(pairs)

    ranked = []
    for item, score in zip(scorable, scores):
        ranked.append(
            {
                **item,
                "vector_score": item.get("score"),
                "score": float(score),
            }
        )

    ranked.sort(key=lambda item: item["score"], reverse=True)
    return ranked[:top_k]