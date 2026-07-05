import json
from collections.abc import AsyncIterator



from app.core.prompts import build_rag_prompt
from app.services.retrieval_service import retrieve_relevant_chunks
from app.services.ollama_client import chat_completion, chat_completion_stream

GENERAL_SCORE_THRESHOLD = 0.50
# Drop chunks whose score is more than this below the best match (removes weak irrelevant hits)
SOURCE_RELEVANCE_GAP = 0.10
# Also drop chunks scoring below this fraction of the best match (stops noisy cross-doc pollution)
MIN_RELATIVE_SCORE = 0.88
def _chunk_texts(retrieived :list[dict] ) -> list[str]:
    return [
        item["payload"]["text"]
            for item in retrieived
            if item.get("payload") and item["payload"].get("text")
            ]


def _best_score(retrieved: list[dict]) -> float:

    if not retrieved:
        return 0.0
    return max(item.get("score", 0.0) for item in retrieved)


def _filter_relevant_chunks(retrieved: list[dict]) -> list[dict]:
    """Keep only chunks close to the best score — drops weak noise like unrelated docs."""
    if not retrieved:
        return []
    best = _best_score(retrieved)
    cutoff = max(best - SOURCE_RELEVANCE_GAP, best * MIN_RELATIVE_SCORE)
    return [item for item in retrieved if item.get("score", 0.0) >= cutoff]


def _build_sources(retrieved: list[dict]) -> list[dict]:
    """One entry per unique filename, highest-scoring chunk only."""
    filtered = _filter_relevant_chunks(retrieved)
    by_source: dict[str, dict] = {}

    for item in filtered:
        payload = item.get("payload", {})
        source_name = payload.get("source")
        if not source_name:
            continue

        vector_score = item.get("vector_score")
        ranking_score = item.get("score")

        if vector_score is None:
            vector_score = ranking_score
            rerank_score = None
        else:
            rerank_score = ranking_score

        entry = {
            "source": source_name,
            "document_id": payload.get("document_id"),
            "chunk_id": payload.get("chunk_id"),
            "vector_score": vector_score,
            "rerank_score": rerank_score,
            "text": payload.get("text"),
        }

        existing = by_source.get(source_name)
        if existing is None or (vector_score or 0) > (existing.get("vector_score") or 0):
            by_source[source_name] = entry

    return sorted(
        by_source.values(),
        key=lambda s: s.get("vector_score") or 0,
        reverse=True,
    )

def _build_retrieval_query(question: str, history: list[dict]) -> str:
  
    if not history:
        return question
    user_turns = [h["text"] for h in history if h.get("role") == "user"]
    if not user_turns:
        return question
    last_user = user_turns[-1]
    return f"{last_user} {question}"

def _is_likely_follow_up(question: str) -> bool:
    """Detect vague follow-ups that need history to search correctly."""
    q = question.lower()
    markers = [
        " it ", " that ", " this ", " the report", " the solution",
        " the policy", " the document", " above", " mentioned",
        " those ", " these ", " same ", " about it", " about that",
    ]
    padded = f" {q} "
    return any(marker in padded for marker in markers)


def _prompt_question(question: str, history: list[dict]) -> str:
    """Expand vague follow-ups so the LLM knows what 'it' refers to."""
    if not history or not _is_likely_follow_up(question):
        return question
    user_turns = [h["text"] for h in history if h.get("role") == "user"]
    if not user_turns:
        return question
    return f'About the previous topic ("{user_turns[-1]}"): {question}'




async def answer_question(
    question: str,
    top_k: int = 5,
    history: list[dict] | None = None,
) -> dict:
    if history is None:
        history = []

    # Follow-ups need history in the search query; everything else uses question alone
    # (avoids old turns inflating scores on unrelated new questions).
    if history and _is_likely_follow_up(question):
        retrieval_query = _build_retrieval_query(question, history)
    else:
        retrieval_query = question

    retrieved = await retrieve_relevant_chunks(retrieval_query, top_k)
    is_general = _best_score(retrieved) < GENERAL_SCORE_THRESHOLD

    if is_general:
        retrieved = []
    else:
        retrieved = _filter_relevant_chunks(retrieved)

    prompt = build_rag_prompt(
        question=_prompt_question(question, history),
        context_chunks=_chunk_texts(retrieved) if not is_general else [],
        history=history,
        is_general=is_general,
    )
    answer = await chat_completion(prompt)
    return {
        "question": question,
        "answer": answer,
        "sources": _build_sources(retrieved) if not is_general else [],
        "mode": "general" if is_general else "grounded",
    }
    
    
    
    
async def answer_question_stream(
    question: str,
    top_k: int = 5,
    history: list[dict] | None = None,
) -> AsyncIterator[str]:
    if history is None:
        history = []
    try:
        if history and _is_likely_follow_up(question):
            retrieval_query = _build_retrieval_query(question, history)
        else:
            retrieval_query = question

        retrieved = await retrieve_relevant_chunks(retrieval_query, top_k)
        is_general = _best_score(retrieved) < GENERAL_SCORE_THRESHOLD

        if is_general:
            retrieved = []
        else:
            retrieved = _filter_relevant_chunks(retrieved)

        prompt = build_rag_prompt(
            question=_prompt_question(question, history),
            context_chunks=_chunk_texts(retrieved) if not is_general else [],
            history=history,
            is_general=is_general,
        )
        async for token in chat_completion_stream(prompt):
            yield json.dumps({"type": "token", "content": token}) + "\n"
        yield json.dumps({
            "type": "sources",
            "sources": _build_sources(retrieved) if not is_general else [],
            "mode": "general" if is_general else "grounded",
        }) + "\n"
    except Exception as e:
        yield json.dumps({"type": "error", "detail": str(e)}) + "\n"