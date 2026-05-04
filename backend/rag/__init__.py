"""
RAG (Retrieval Augmented Generation) module for LangChain integration
Provides document loading, embedding, retrieval, and department-specific AI agents
"""

from .loader import DepartmentDataLoader, get_document_loader
from .embedding import EmbeddingManager, get_embedding_manager
from .retriever import DepartmentRetriever, get_retriever
from .agent import DepartmentAgent, DepartmentAgentManager, get_agent_manager

__all__ = [
    'DepartmentDataLoader',
    'get_document_loader',
    'EmbeddingManager',
    'get_embedding_manager',
    'DepartmentRetriever',
    'get_retriever',
    'DepartmentAgent',
    'DepartmentAgentManager',
    'get_agent_manager',
]
