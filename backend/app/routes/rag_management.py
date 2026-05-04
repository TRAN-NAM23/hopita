"""
RAG management routes - Initialize vector stores, add documents, etc.
"""
from fastapi import APIRouter, Depends, UploadFile, File, Form
from pathlib import Path
from app.services.rag_service import get_rag_service
from app.services.auth_service import get_current_active_user
from app.utils.logger import logger

router = APIRouter()


@router.post("/initialize")
async def initialize_rag(
    department: str = None,
    current_user=Depends(get_current_active_user),
):
    """Initialize RAG system by loading documents from data folder"""
    rag_service = get_rag_service()
    
    if department:
        # Initialize specific department
        result = rag_service.initialize_department_data(department)
        logger.info(f"Initialized {department}: {result['status']}")
        return result
    else:
        # Initialize all departments
        results = rag_service.initialize_all_departments()
        logger.info(f"Initialized all departments")
        return {
            "status": "completed",
            "departments": results
        }


@router.post("/upload-documents")
async def upload_documents(
    files: list[UploadFile] = File(...),
    department: str = Form(default="general"),
    current_user=Depends(get_current_active_user),
):
    """Upload and add documents to a department's knowledge base"""
    rag_service = get_rag_service()
    
    uploaded_files = []
    uploaded_path = Path(__file__).parent.parent.parent / "uploaded_files"
    uploaded_path.mkdir(parents=True, exist_ok=True)

    file_paths = []
    
    try:
        # Save uploaded files
        for file in files:
            file_path = uploaded_path / file.filename
            with open(file_path, "wb") as f:
                contents = await file.read()
                f.write(contents)
            
            file_paths.append(str(file_path))
            uploaded_files.append(file.filename)
            logger.info(f"Uploaded file: {file.filename}")

        # Add documents to vector store
        result = rag_service.add_documents(file_paths, department)
        
        return {
            "status": "success",
            "uploaded_files": uploaded_files,
            "department": department,
            "documents_added": result.get('documents_added', 0),
            "chunks_created": result.get('chunks_created', 0)
        }

    except Exception as e:
        logger.error(f"Error uploading documents: {e}")
        return {
            "status": "error",
            "message": str(e),
            "uploaded_files": uploaded_files
        }


@router.get("/status")
async def rag_status(
    current_user=Depends(get_current_active_user),
):
    """Get RAG system status"""
    rag_service = get_rag_service()
    
    return {
        "vectorstore_stats": rag_service.get_vectorstore_stats(),
        "agents_status": rag_service.get_agents_status()
    }


@router.get("/departments")
async def get_departments(
    current_user=Depends(get_current_active_user),
):
    """Get list of available departments"""
    return {
        "departments": ['hr', 'sales', 'dev', 'ceo', 'marketing', 'finance']
    }
