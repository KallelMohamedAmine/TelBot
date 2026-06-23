import os
from dotenv import load_dotenv
load_dotenv()

class Settings:
    QDRANT_URL: str = os.getenv("QDRANT_URL", "http://localhost:6333")
    OLLAMA_URL: str = os.getenv("OLLAMA_URL", "http://localhost:11434")
    EMBED_MODEL: str = os.getenv("EMBED_MODEL", "bge-m3")
    CHAT_MODEL: str = os.getenv("CHAT_MODEL", "qwen2.5:3b-instruct")
    COLLECTION_NAME: str = os.getenv("COLLECTION_NAME", "documents")
    EMBEDDING_DIM: int = 1024


settings = Settings()