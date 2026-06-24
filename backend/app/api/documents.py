from sys import prefix
from fastapi import APIRouter , File , HTTPException , UploadFile

from app.services.ingestion_service import get_ingestion_status , ingest_document

router = APIRouter(prefix = "/documents", tags = ["documents"])

@router.post("")
async def upload_document(file:UploadFile = File(...)):
    if not file.filename:
        raise HTTPException(status_code = 400 , detail = "filename required")
    
    file_bytes = await file.read()
    
    if not file_bytes:
        raise HTTPException(status_code = 400 , detail = "Empty file.")
    try:
        result = await ingest_document(file_bytes,file.filename)
        return result
    except Exception as exc :
        raise HTTPException(status_code = 400 , detail = f"Ingestion failed {exc}")


@router.get("/{document_id}/status")        
async def document_status(document_id):
    status = get_ingestion_status(document_id)
    if status.get("status") ==  "not_found":
        raise HTTPException(status_code = 400 , detail = "Document not found")
    return status