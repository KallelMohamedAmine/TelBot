from fastapi import APIRouter , File , HTTPException , UploadFile
from pathlib import Path
from app.config import settings
from app.services.ingestion_service import get_ingestion_status , ingest_document

router = APIRouter(prefix = "/documents", tags = ["documents"])

@router.post("")
async def upload_document(file:UploadFile = File(...)):
    if not file.filename:
        raise HTTPException(status_code = 400 , detail = "filename required")
    
    extension = Path(file.filename).suffix.lower()
    if extension not in settings.ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported file type '{extension}'. Allowed: {sorted(settings.ALLOWED_EXTENSIONS)}",
        )
    file_bytes = await file.read()
    
    if not file_bytes:
        raise HTTPException(status_code = 400 , detail = "Empty file.")
    
    max_bytes = settings.MAX_UPLOAD_SIZE_MB * 1024 * 1024
    if len(file_bytes) > max_bytes:
        raise HTTPException(
            status_code=400,
            detail=f"File too large. Max size is {settings.MAX_UPLOAD_SIZE_MB} MB.",
        )
  
    try:
        result = await ingest_document(file_bytes,file.filename)
        return result
    except Exception as exc :
        raise HTTPException(status_code = 500 , detail = f"Ingestion failed {exc}")


@router.get("/{document_id}/status")        
async def document_status(document_id):
    status = get_ingestion_status(document_id)
    if status.get("status") ==  "not_found":
        raise HTTPException(status_code = 404 , detail = "Document not found")
    return status