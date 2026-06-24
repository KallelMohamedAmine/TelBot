from app.services.ollama_client import get_embedding
from app.services.qdrant_client import search_similar


async def retrieve_relevant_chunks(question:str ,  top_k : int = 5) -> list[dict]:
    query_vector = await get_embedding(question)
    
    results = search_similar(query_vector,top_k=top_k)
    
    return results