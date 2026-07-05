import hashlib
from pathlib import Path
from typing import Any
import uuid
from markitdown import MarkItDown

from app.core.chunking import chunk_text
from app.services.ollama_client import get_embedding
from app.services.qdrant_client import (
    count_document_chunks,
    delete_by_source,
    document_exists,
    ensure_collection_exists,
    get_document_source,
    upsert_vectors,
)




INGESTION_STATUS: dict[str, dict[str, Any]] = {}

def _project_root() -> Path:
    return Path(__file__).resolve().parents[3]

def _upload_dir()->Path:
    upload_dir = _project_root() / "data" / "uploads"
    upload_dir.mkdir(parents=True,exist_ok=True)
    return upload_dir

def _extract_text(file_path: Path) -> str:
    if file_path.suffix.lower() == ".md":
        return file_path.read_text(encoding="utf-8").strip()

    md = MarkItDown()
    result = md.convert(str(file_path))
    return (result.text_content or "").strip()

async def ingest_document(file_bytes : bytes , original_filename :str) ->dict[str,Any]:
    document_id = hashlib.sha256(file_bytes).hexdigest()
    INGESTION_STATUS[document_id] = {"status":"processing","filename":original_filename}
    
    try:
        ensure_collection_exists()
        if document_exists(document_id):
            existing_filename = get_document_source(document_id)
            existing_chunks = count_document_chunks(document_id)

            if existing_filename:
                message = (
                    f"This exact file content was already ingested as '{existing_filename}'."
                )
            else:
                message = "This exact file content was already ingested."

            # Stored status reflects the document's TRUE state: it is fully ingested.
            INGESTION_STATUS[document_id] = {
                "status": "done",
                "filename": existing_filename or original_filename,
                "chunks_count": existing_chunks,
            }

            # The upload RESPONSE still tells the caller it was a duplicate (not re-ingested).
            return {
                "status": "already_exists",
                "document_id": document_id,
                "filename": original_filename,
                "existing_filename": existing_filename,
                "chunks_count": existing_chunks,
                "message": message,
            }
        
        delete_by_source(original_filename)
        extension = Path(original_filename).suffix
        saved_name = f"{document_id}{extension}"
        file_path = _upload_dir() / saved_name
        file_path.write_bytes(file_bytes)
        
        text = _extract_text(file_path)
        if not text:
            raise ValueError("No text extracted from document.")

        chunks = chunk_text(text , chunk_size=1000,overlap=150)
        if not chunks:
            raise ValueError("Chunking produced no chunks.")

        points = []
        
        for idx,chunk in enumerate(chunks):
            vector = await get_embedding(chunk)
            points.append(
                {
                    "id": str(uuid.uuid5(uuid.NAMESPACE_DNS, f"{document_id}-{idx}")),
                    "vector":vector,
                    "payload":{
                        "text":chunk,
                        "source":original_filename,
                        "document_id":document_id,
                        "chunk_id":idx,
                    },
                }
            )
        upsert_vectors(points)
        INGESTION_STATUS[document_id] = {
            "status": "done",
            "filename": original_filename,
            "chunks_count": len(chunks),
        }
        return {
            "document_id": document_id,
            "filename": original_filename,
            "chunks_count": len(chunks),
            "status": "done",
        }
    except Exception as exc:
        INGESTION_STATUS[document_id] = {
            "status": "failed",
            "filename": original_filename,
            "error": str(exc),
        }
        raise
    
    
def get_ingestion_status(document_id: str) -> dict[str, Any]:
    return INGESTION_STATUS.get(document_id, {"status": "not_found"})