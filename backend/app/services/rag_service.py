"""
RAG Service - Manages document loading, embedding, and retrieval for department-specific AI agents
"""
import os
from typing import List, Optional, Dict
from pathlib import Path

from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_groq import ChatGroq

from rag.loader import get_document_loader
from rag.embedding import get_embedding_manager
from rag.retriever import get_retriever
from rag.agent import get_agent_manager

from app.utils.logger import logger

logger = logger


class RAGService:
    """
    Main RAG service that orchestrates document loading, embedding, and retrieval
    for department-specific AI agents
    """
    
    def __init__(self):
        self.document_loader = get_document_loader()
        self.embedding_manager = get_embedding_manager()
        self.retriever = get_retriever()
        self.agent_manager = get_agent_manager()

        # Use Groq for fast, free LLM responses (LLaMA 3.1 70B)
        
        self.llm = ChatGroq(
            api_key=os.getenv('GROQ_API_KEY'),
    
            model="llama-3.3-70b-versatile",  # Ví dụ với model được khuyên dùng nhất
   
            temperature=0.7,
            max_tokens=2048
        )

        self.text_splitter = RecursiveCharacterTextSplitter(
            chunk_size=1000,
            chunk_overlap=200,
        )

        logger.info("RAGService initialized with Groq LLM and HuggingFace embeddings")

    def initialize_department_data(self, department: str) -> Dict:
        """
        Initialize or update documents for a specific department
        Load from data/{department} folder and add to vector store
        """
        try:
            logger.info(f"Initializing data for department: {department}")
            
            # Load documents from department folder
            documents = self.document_loader.load_department_documents(department)
            
            if not documents:
                logger.warning(f"No documents found for department: {department}")
                return {
                    "department": department,
                    "status": "no_documents",
                    "documents_loaded": 0,
                    "chunks_created": 0
                }

            # Add documents to vector store
            chunks_count = self.embedding_manager.add_documents_to_department(
                department=department,
                documents=documents
            )

            logger.info(f"Department {department} initialized with {len(documents)} docs, {chunks_count} chunks")

            return {
                "department": department,
                "status": "success",
                "documents_loaded": len(documents),
                "chunks_created": chunks_count
            }

        except Exception as e:
            logger.error(f"Error initializing department {department}: {e}")
            return {
                "department": department,
                "status": "error",
                "error": str(e)
            }

    def initialize_all_departments(self) -> Dict:
        """Initialize documents for all departments"""
        results = {}
        departments = ['hr', 'sales', 'dev', 'ceo', 'marketing', 'finance']
        
        for dept in departments:
            result = self.initialize_department_data(dept)
            results[dept] = result
            logger.info(f"Department {dept} initialization: {result['status']}")

        return results

    def add_documents(self, file_paths: List[str], department: str = 'general'):
        """Add documents to the vector store for a specific department"""
        try:
            documents = []

            for file_path in file_paths:
                path = Path(file_path)
                if not path.exists():
                    logger.warning(f"File not found: {file_path}")
                    continue

                doc = self.document_loader._load_single_file(file_path)
                if doc:
                    documents.extend(doc)

            if documents:
                chunks_count = self.embedding_manager.add_documents_to_department(
                    department=department,
                    documents=documents
                )
                logger.info(f"Added {len(documents)} docs ({chunks_count} chunks) to {department}")
                return {
                    "status": "success",
                    "documents_added": len(documents),
                    "chunks_created": chunks_count,
                    "department": department
                }
            else:
                logger.warning("No documents to add")
                return {"status": "no_documents", "department": department}

        except Exception as e:
            logger.error(f"Error adding documents to {department}: {e}")
            return {
                "status": "error",
                "error": str(e),
                "department": department
            }

    def query_with_agent(
        self,
        question: str,
        department: str,
        conversation_history: Optional[List] = None,
        api_key: Optional[str] = None,
    ) -> Dict:
        """Query using department-specific AI agent, with optional per-request OpenAI API key"""
        return self.agent_manager.process_query(
            query=question,
            department=department,
            conversation_history=conversation_history,
            api_key=api_key,
        )

    def retrieve_documents(
        self,
        question: str,
        department: str,
        k: int = 5
    ) -> List[str]:
        """Retrieve relevant documents for a query from a specific department"""
        try:
            docs = self.retriever.retrieve_documents(
                department=department,
                query=question,
                k=k
            )
            return [doc.page_content for doc in docs]

        except Exception as e:
            logger.error(f"Error retrieving documents: {e}")
            return []

    def search_across_departments(
        self,
        question: str,
        departments: Optional[List[str]] = None
    ) -> Dict:
        """Search for documents across multiple departments"""
        return self.retriever.search_across_departments(
            query=question,
            departments=departments,
            k_per_dept=3
        )

    def get_agent(self, department: str):
        """Get the agent for a specific department"""
        return self.agent_manager.get_agent(department)

    def get_vectorstore_stats(self) -> Dict:
        """Get statistics about vector stores"""
        return self.embedding_manager.get_vectorstore_stats()

    def get_agents_status(self) -> Dict:
        """Get status of all agents"""
        return self.agent_manager.get_all_agents_status()


# Global RAG service instance
_rag_service = None


def get_rag_service() -> RAGService:
    """Get or create the RAG service singleton"""
    global _rag_service
    if _rag_service is None:
        _rag_service = RAGService()
    return _rag_service