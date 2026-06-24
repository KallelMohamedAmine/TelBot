from app.services.ollama_client import chat_completion
from app.core.prompts import build_rag_prompt
from app.services.retrieval_service import retrieve_relevant_chunks



async def answer_question(question:str ,  top_k :int = 5) ->dict:
    retrieved = await retrieve_relevant_chunks(question,top_k)
    chunk_texts = [
        item["payload"]["text"]
        for item in retrieved
        if item.get("payload") and item["payload"].get("text")
    ]
    prompt = build_rag_prompt(question,context_chunks=chunk_texts)
    
    answer = await chat_completion(prompt)
    
    sources = []
    for item in retrieved:
        payload = item.get("payload", {})
        sources.append(
            {
                "source": payload.get("source"),
                "document_id": payload.get("document_id"),
                "chunk_id": payload.get("chunk_id"),
                "score": item.get("score"),
                "text": payload.get("text"),
            }
        )
    return {
        "question": question,
        "answer": answer,
        "sources": sources,
    }
    