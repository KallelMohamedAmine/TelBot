from app.services.ollama_client import chat_completion
from app.core.prompts import build_rag_prompt
from app.services.retrieval_service import retrieve_relevant_chunks
import json
from collections.abc import AsyncIterator

from app.services.ollama_client import chat_completion, chat_completion_stream

def _chunk_texts(retrieived :list[dict] ) -> list[str]:
    return [
        item["payload"]["text"]
            for item in retrieived
            if item.get("payload") and item["payload"].get("text")
            ]


def _build_sources(retrieved:list[dict] ) -> list[str]:
    
    sources = []
    for item in retrieved:
        payload = item.get("payload",{})
        vector_score = item.get("vector_score")
        ranking_score = item.get("score")
        
        
        if vector_score is None:
            vector_score = ranking_score
            rerank_score = None
        else:
            rerank_score = ranking_score
        sources.append({
            "source": payload.get("source"),
            "document_id": payload.get("document_id"),
            "chunk_id": payload.get("chunk_id"),
            "vector_score": vector_score,
            "rerank_score": rerank_score,
            "text": payload.get("text"),
        })
    return sources
    
    
    
    
async def answer_question(question:str ,  top_k :int = 5) ->dict:
    retrieved = await retrieve_relevant_chunks(question,top_k)
    
    prompt = build_rag_prompt(question,context_chunks=_chunk_texts(retrieved))
    
    answer = await chat_completion(prompt)
   
    return {
        "question": question,
        "answer": answer,
        "sources": _build_sources(retrieved),
    }
    
    
async def answer_question_stream(question:str , top_k:int = 5)-> AsyncIterator[str]:
    try:
        retrieved = await retrieve_relevant_chunks(question,top_k)
        prompt = build_rag_prompt(question,context_chunks=_chunk_texts(retrieved))
        async for token in chat_completion_stream(prompt):
            yield json.dumps({"type":"token","content":token}) + "\n"
        
        yield json.dumps({"type":"sources","sources":_build_sources(retrieved)}) + "\n"
    
    except Exception as e :
        yield json.dumps({"type": "error", "detail": str(e)}) + "\n"
            
    