from app.config import settings
from app.services.ollama_client import get_embedding
from app.services.qdrant_client import search_similar


async def retrieve_relevant_chunks(question: str, top_k: int = 5) -> list[dict]:
    query_vector = await get_embedding(question)

    candidate_k = settings.RETRIEVAL_CANDIDATES if settings.USE_RERANKER else top_k
    results = search_similar(query_vector, top_k=candidate_k)

    if settings.USE_RERANKER and results:
        from app.services.rerank_service import rerank_chunks

        return rerank_chunks(question, results, top_k=top_k)

    return results[:top_k]