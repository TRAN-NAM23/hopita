import os
from fastapi import APIRouter, Depends, File, UploadFile, HTTPException, Form
from app.models.message import FileUploadResponse
from app.services.auth_service import get_current_active_user
from app.services.file_service import save_uploaded_file
from app.services.rag_service import get_rag_service
from app.services.db import get_database
from app.models.message import FileProcessRequest, FileProcessResponse
from app.services.file_service import process_uploaded_file
import json

router = APIRouter()

UPLOAD_DIR = os.path.join(os.path.dirname(__file__), "../../uploaded_files")


@router.post("", response_model=FileUploadResponse)
async def upload_file(
    file: UploadFile = File(...),
    add_to_kb: bool = Form(True),
    db=Depends(get_database),
    current_user=Depends(get_current_active_user),
):
    """Receive a file upload, store it on the server, and add to knowledge base."""
    if not file.filename:
        raise HTTPException(status_code=400, detail="No file was uploaded")

    saved_path = await save_uploaded_file(file)

    # Optionally add document to RAG knowledge base
    if add_to_kb:
        try:
            rag_service = get_rag_service()
            rag_service.add_documents([saved_path])
            kb_message = " và đã thêm vào knowledge base"
        except Exception as e:
            kb_message = f" nhưng có lỗi khi thêm vào knowledge base: {str(e)}"
    else:
        kb_message = " (không thêm vào knowledge base)"

    await db.uploads.insert_one(
        {
            "filename": file.filename,
            "content_type": file.content_type,
            "path": saved_path,
            "uploader": current_user['username'],
            "uploader_role": current_user.get('role', 'user'),
        }
    )
    # return a download URL (relative) rather than server filesystem path
    download_url = f"/upload/download?filename={file.filename}"
    return FileUploadResponse(
        filename=file.filename,
        message=f"File saved to {saved_path}{kb_message}",
        path=download_url,
    )








@router.post('/process', response_model=FileProcessResponse)
async def process_file(request: FileProcessRequest, db=Depends(get_database), current_user=Depends(get_current_active_user)):
    """Process an existing uploaded file using simple data operations.

    This is a lightweight processor that handles common filters (birthdays, purchases).
    """
    # find file in uploads collection
    upload = await db.uploads.find_one({'filename': request.filename})
    if not upload:
        return FileProcessResponse(filename=request.filename, processed_path=None, rows=None, message='File not found in uploads')

    file_path = upload.get('path')
    role = current_user.get('role', 'user')

    result = await process_uploaded_file(file_path, request.instruction, uploader_role=role)

    # store process record
    await db.uploads.update_one({'_id': upload['_id']}, {'$set': {'last_processed': {'by': current_user['username'], 'instruction': request.instruction, 'result': result}}})

    return FileProcessResponse(filename=request.filename, processed_path=result.get('processed_path'), rows=result.get('rows'), message=result.get('message', ''))




@router.get('/download')
async def download_file(filename: str):
    """Download an uploaded file by filename."""
    file_record_path = os.path.join(UPLOAD_DIR, filename)
    if not os.path.exists(file_record_path):
        raise HTTPException(status_code=404, detail="File not found")
    from fastapi.responses import FileResponse

    return FileResponse(path=file_record_path, filename=filename, media_type='application/octet-stream')
