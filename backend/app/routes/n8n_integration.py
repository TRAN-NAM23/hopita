"""
n8n Workflow Integration
Receives workflow events from n8n and processes them
"""
from fastapi import APIRouter, HTTPException, Header
from typing import Optional, Dict, Any
import os
import hmac
import hashlib
import json
from app.utils.logger import logger
from app.services.rag_service import RAGService

router = APIRouter()
rag_service = RAGService()

# n8n webhook secret for authentication
N8N_WEBHOOK_SECRET = os.getenv('N8N_WEBHOOK_SECRET', 'your-secret-key')


def verify_n8n_signature(body: str, signature: str) -> bool:
    """Verify n8n webhook signature"""
    expected_signature = hmac.new(
        N8N_WEBHOOK_SECRET.encode(),
        body.encode(),
        hashlib.sha256
    ).hexdigest()
    return hmac.compare_digest(signature, expected_signature)


@router.post("/webhook/document-upload")
async def handle_document_upload(
    payload: Dict[str, Any],
    x_n8n_signature: Optional[str] = Header(None)
) -> Dict:
    """
    Handle document upload workflow from n8n
    Expected payload:
    {
        "department": "hr",
        "file_paths": ["/path/to/file.md"],
        "user_id": "user123"
    }
    """
    try:
        logger.info(f"Received n8n webhook: document-upload")
        
        department = payload.get("department", "general")
        file_paths = payload.get("file_paths", [])
        user_id = payload.get("user_id", "unknown")
        
        if not file_paths:
            raise HTTPException(status_code=400, detail="No file_paths provided")
        
        # Add documents to RAG service
        result = rag_service.add_documents(
            file_paths=file_paths,
            department=department
        )
        
        logger.info(f"Document upload processed by n8n for user {user_id}: {result}")
        
        return {
            "status": "success",
            "message": "Documents processed successfully",
            "data": result,
            "workflow": "document-upload"
        }
    
    except Exception as e:
        logger.error(f"Error in n8n document-upload webhook: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/webhook/rag-query")
async def handle_rag_query(
    payload: Dict[str, Any],
    x_n8n_signature: Optional[str] = Header(None)
) -> Dict:
    """
    Handle RAG query workflow from n8n
    Expected payload:
    {
        "query": "What is the HR policy on vacation?",
        "department": "hr",
        "conversation_history": [],
        "user_id": "user123"
    }
    """
    try:
        logger.info(f"Received n8n webhook: rag-query")
        
        query = payload.get("query")
        department = payload.get("department", "general")
        conversation_history = payload.get("conversation_history", [])
        user_id = payload.get("user_id", "unknown")
        
        if not query:
            raise HTTPException(status_code=400, detail="Query is required")
        
        # Process query with RAG agent
        result = rag_service.query_with_agent(
            question=query,
            department=department,
            conversation_history=conversation_history
        )
        
        logger.info(f"RAG query processed by n8n for user {user_id}: {department}")
        
        return {
            "status": "success",
            "message": "Query processed successfully",
            "data": result,
            "workflow": "rag-query"
        }
    
    except Exception as e:
        logger.error(f"Error in n8n rag-query webhook: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/webhook/initialize-department")
async def handle_initialize_department(
    payload: Dict[str, Any],
    x_n8n_signature: Optional[str] = Header(None)
) -> Dict:
    """
    Initialize department data from n8n workflow
    Expected payload:
    {
        "department": "hr",
        "user_id": "admin123"
    }
    """
    try:
        logger.info(f"Received n8n webhook: initialize-department")
        
        department = payload.get("department")
        user_id = payload.get("user_id", "unknown")
        
        if not department:
            raise HTTPException(status_code=400, detail="Department is required")
        
        # Initialize department data
        result = rag_service.initialize_department_data(department)
        
        logger.info(f"Department {department} initialized by n8n for user {user_id}")
        
        return {
            "status": "success",
            "message": f"Department {department} initialized successfully",
            "data": result,
            "workflow": "initialize-department"
        }
    
    except Exception as e:
        logger.error(f"Error in n8n initialize-department webhook: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/workflow/status")
async def get_workflow_status() -> Dict:
    """Get the status of n8n integration"""
    try:
        stats = rag_service.embedding_manager.get_vectorstore_stats()
        
        return {
            "status": "operational",
            "n8n_integration": "active",
            "vectorstore_type": "FAISS",
            "model": "GPT-4o-mini",
            "departments_initialized": list(stats.keys()),
            "statistics": stats
        }
    
    except Exception as e:
        logger.error(f"Error getting workflow status: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/workflow/trigger")
async def trigger_workflow(
    workflow_name: str,
    payload: Dict[str, Any]
) -> Dict:
    """
    Trigger an n8n workflow from the backend
    This would integrate with n8n's API
    """
    try:
        n8n_url = os.getenv('N8N_URL', 'http://localhost:5678')
        n8n_api_key = os.getenv('N8N_API_KEY', '')
        
        if not n8n_api_key:
            logger.warning("N8N_API_KEY not set, workflow trigger skipped")
            return {
                "status": "warning",
                "message": "N8N not configured"
            }
        
        import requests
        
        webhook_url = f"{n8n_url}/webhook/{workflow_name}"
        headers = {
            "Authorization": f"Bearer {n8n_api_key}",
            "Content-Type": "application/json"
        }
        
        response = requests.post(webhook_url, json=payload, headers=headers, timeout=30)
        response.raise_for_status()
        
        logger.info(f"Workflow {workflow_name} triggered successfully")
        
        return {
            "status": "success",
            "message": f"Workflow {workflow_name} triggered",
            "response": response.json()
        }
    
    except Exception as e:
        logger.error(f"Error triggering workflow {workflow_name}: {e}")
        raise HTTPException(status_code=500, detail=str(e))
