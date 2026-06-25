import httpx
from app.config import settings


async def get_embedding(text : str) -> list[float]:
    async with httpx.AsyncClient(timeout=60.0) as client:
        response = await client.post(f"{settings.OLLAMA_URL}/api/embeddings",
                                     json=
                                     {
                                        "model":settings.EMBED_MODEL,
                                        "prompt":text 
                                     },) 
        response.raise_for_status()
        data = response.json()
        return data["embedding"]

async def chat_completion(prompt:str,context:str ="")->str:
    if context :
        full_prompt  = f"""Use the following context to answer the question. 
If the answer is not in the context, say you don't know.
Context:
{context}
Question: {prompt}
Answer:"""
    else:
        full_prompt = prompt
    async with httpx.AsyncClient(timeout = 120.0) as client:
        response = await client.post(f"{settings.OLLAMA_URL}/api/generate",
                                        json = {
                                         "model": settings.CHAT_MODEL,
                                         "prompt": full_prompt,
                                         "stream": False,
                                         "options": {
                                             "temperature": 0,
                                             "num_predict": 512,
                                         },
                                     },)
        response.raise_for_status()
        data = response.json()
        return data["response"]