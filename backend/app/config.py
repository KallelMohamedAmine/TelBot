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
    MAX_UPLOAD_SIZE_MB :int  = int(os.getenv("MAX_UPLOAD_SIZE_MB","20"))
    ALLOWED_EXTENSIONS: set[str] = {
        ".pdf",
        ".docx",
        ".txt",
        ".md",
        ".pptx",
        ".xlsx",
    }
    
    USE_RERANKER : bool = os.getenv("USE_RERANKER","false").lower() in {"1","true","yes"}
    RERANK_MODEL: str = os.getenv("RERANK_MODEL", "BAAI/bge-reranker-v2-m3")
    RETRIEVAL_CANDIDATES: int = int(os.getenv("RETRIEVAL_CANDIDATES", "20"))
    RERANK_DEVICE: str = os.getenv("RERANK_DEVICE", "cpu")
    DATABASE_URL : str = os.getenv("DATABASE_URL","sqlite:///../data/telbot.db")
    FRONTEND_URL: str = os.getenv("FRONTEND_URL", "http://localhost:5173")
settings = Settings()