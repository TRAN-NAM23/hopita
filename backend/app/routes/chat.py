from fastapi import APIRouter, Depends, Query, Header, HTTPException, Request
import re
from pathlib import Path
from app.services.file_service import process_uploaded_file
from app.models.message import ChatRequest, ChatResponse
from app.services.ai_service import get_ai_service
from app.services.auth_service import get_current_active_user
from app.services.db import get_database

router = APIRouter()


@router.post("", response_model=ChatResponse)
async def chat_endpoint(
    request: ChatRequest,
    http_request: Request,
    db=Depends(get_database),
    current_user=Depends(get_current_active_user),
    openai_api_key: str | None = Header(default=None, alias="X-OPENAI-API-KEY"),
):
    """
    Handle chat requests and return AI response using LangChain with RAG.
    Supports department-specific AI agents.
    """
    ai_service = get_ai_service()
    # Detect if conversation contains a recent uploaded file reference
    filename = None
    for msg in request.history or []:
        try:
            content = msg.content if hasattr(msg, 'content') else msg.get('content', '')
        except Exception:
            content = ''
        if not content:
            continue
        # look for markdown link pattern [name](...upload/download?filename=xxx)
        m = re.search(r"\[([^\]]+)\]\([^)]*upload/download\?filename=([^\)\s]+)\)", content)
        if m:
            filename = m.group(1)
            break
        # fallback: plain mention of filename with extension
        m2 = re.search(r"([\w\-. ]+\.(xlsx|xls|csv))", content, flags=re.IGNORECASE)
        if m2:
            filename = m2.group(1).strip()
            break

    # If a file is referenced and user asks to filter/process, run the processor directly
    if filename and re.search(r"\b(l[oó]c|filter|lọc dữ liệu|lọc)\b", request.question, flags=re.IGNORECASE):
        # find uploaded file record
        upload = await db.uploads.find_one({'filename': filename})
        if not upload:
            # try to proceed but inform user
            raise HTTPException(status_code=404, detail=f"Uploaded file {filename} not found on server")

        file_path = upload.get('path')
        role = current_user.get('role', 'user')

        # call existing processor
        result = await process_uploaded_file(file_path, request.question, uploader_role=role)

        processed_path = result.get('processed_path')
        rows = result.get('rows')

        if processed_path:
            processed_name = Path(processed_path).name
            download_url = f"/upload/download?filename={processed_name}"
            base = str(http_request.base_url).rstrip('/')
            abs_url = f"{base}{download_url}"
            answer_text = f"Hoàn thành xử lý. Tải file kết quả: [{processed_name}]({abs_url}). Số dòng kết quả: {rows}."
        else:
            answer_text = f"Không thể xử lý file: {result.get('message', 'Lỗi không xác định')}"

        # store processing record
        await db.uploads.update_one({'_id': upload['_id']}, {'$set': {'last_processed': {'by': current_user['username'], 'instruction': request.question, 'result': result}}})

        # save conversation
        await db.conversations.insert_one(
            {
                "question": request.question,
                "department": request.department,
                "history": [message.dict() for message in request.history],
                "answer": answer_text,
                "sources": [],
                "context_found": True,
                "username": current_user['username'],
                "role": current_user.get('role', 'user'),
            }
        )

        return ChatResponse(answer=answer_text, department=request.department, sources=[], context_found=True)

    # Get response from department-specific agent
    result = ai_service.generate_answer(
        question=request.question,
        department=request.department,
        history=request.history,
        api_key=openai_api_key,
    )

    # Extract answer and metadata
    answer = result.get('answer', 'No response generated')
    department = result.get('department', request.department)
    sources = result.get('sources', [])
    context_found = result.get('context_found', False)

    # Save conversation to database (add created_at timestamp)
    import datetime
    await db.conversations.insert_one(
        {
            "question": request.question,
            "department": department,
            "history": [message.dict() for message in request.history],
            "answer": answer,
            "sources": sources,
            "context_found": context_found,
            "username": current_user['username'],
            "role": current_user.get('role', 'user'),
            "created_at": datetime.datetime.utcnow(),
        }
    )

    return ChatResponse(
        answer=answer,
        department=department,
        sources=sources,
        context_found=context_found
    )


@router.get("/search")
async def search_endpoint(
    query: str = Query(..., description="Search query"),
    department: str = Query("general", description="Department to search in"),
    current_user=Depends(get_current_active_user),
):
    """Search for documents in a specific department"""
    ai_service = get_ai_service()
    results = ai_service.search_documents(query, department)
    
    return {
        "query": query,
        "department": department,
        "results": results,
        "count": len(results)
    }


@router.get("/cross-search")
async def cross_search_endpoint(
    query: str = Query(..., description="Search query"),
    current_user=Depends(get_current_active_user),
):
    """Search across all departments"""
    ai_service = get_ai_service()
    results = ai_service.cross_department_search(query)
    
    return {
        "query": query,
        "results": results,
        "departments": list(results.keys())
    }


@router.get("/rag-status")
async def rag_status_endpoint(
    current_user=Depends(get_current_active_user),
):
    """Get status of RAG system and agents"""
    ai_service = get_ai_service()
    return ai_service.get_rag_status()
