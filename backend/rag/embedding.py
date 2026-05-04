"""
Embedding and vector store management for RAG system with FAISS backend
Supports department-specific stores for multi-agent RAG system
"""
import os
import pickle
import json
from pathlib import Path
from typing import Optional, List, Tuple
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_community.vectorstores import FAISS
from langchain_text_splitters import RecursiveCharacterTextSplitter
from app.utils.logger import logger


class EmbeddingManager:
    """Manage embeddings and FAISS vector stores for multiple departments"""

    def __init__(self, persist_base_path: str = None):
        if persist_base_path is None:
            persist_base_path = Path(__file__).parent.parent.parent / "vectorstore"
        
        self.persist_base_path = Path(persist_base_path)
        self.persist_base_path.mkdir(parents=True, exist_ok=True)

        # Initialize HuggingFace embeddings (Free, Local)
        self.embeddings = HuggingFaceEmbeddings(
            model_name="sentence-transformers/all-MiniLM-L6-v2",  # Fast, free, lightweight
        )

        # Text splitter for chunking documents
        self.text_splitter = RecursiveCharacterTextSplitter(
            chunk_size=1000,
            chunk_overlap=200,
            length_function=len,
            separators=["\n\n", "\n", " ", ""]
        )

        # Store FAISS vector stores for each department (in-memory)
        self.vectorstores = {}
        # Store metadata for each department
        self.metadata = {}

    def get_vectorstore_path(self, department: str) -> Path:
        """Get the path for a department's FAISS index"""
        return self.persist_base_path / department.lower()

    def get_or_create_vectorstore(self, department: str) -> FAISS:
        """Get or create a FAISS vector store for a specific department"""
        if department in self.vectorstores:
            return self.vectorstores[department]

        dept_path = self.get_vectorstore_path(department)
        dept_path.mkdir(parents=True, exist_ok=True)

        try:
            index_path = dept_path / "index.faiss"
            
            if index_path.exists():
                # Load existing FAISS index
                vectorstore = FAISS.load_local(
                    folder_path=str(dept_path),
                    embeddings=self.embeddings,
                    index_name="index",
                    allow_dangerous_deserialization=True
                )
                logger.info(f"Loaded existing FAISS vector store for {department}")
            else:
                # Will be created when documents are added
                vectorstore = None
                logger.info(f"FAISS vector store for {department} will be created on first document add")

            if vectorstore:
                self.vectorstores[department] = vectorstore
            
            return vectorstore

        except Exception as e:
            logger.error(f"Error loading vector store for {department}: {e}")
            return None

    def add_documents_to_department(self, department: str, documents: list) -> int:
        """Add documents to a department's FAISS vector store"""
        try:
            # Split documents into chunks
            split_docs = self.text_splitter.split_documents(documents)
            
            if not split_docs:
                logger.warning(f"No documents to add to {department}")
                return 0

            vectorstore = self.get_or_create_vectorstore(department)
            
            if vectorstore is None:
                # Create new FAISS store from documents
                vectorstore = FAISS.from_documents(
                    split_docs,
                    self.embeddings
                )
                logger.info(f"Created new FAISS vector store for {department} with {len(split_docs)} chunks")
            else:
                # Add documents to existing store
                vectorstore.add_documents(split_docs)
                logger.info(f"Added {len(split_docs)} chunks to {department} FAISS vector store")
            
            # Save the FAISS index
            dept_path = self.get_vectorstore_path(department)
            vectorstore.save_local(folder_path=str(dept_path), index_name="index")
            
            # Update in-memory reference
            self.vectorstores[department] = vectorstore
            
            # Store metadata
            if department not in self.metadata:
                self.metadata[department] = {"total_chunks": 0, "documents": []}
            
            self.metadata[department]["total_chunks"] += len(split_docs)
            for doc in documents:
                self.metadata[department]["documents"].append({
                    "source": doc.metadata.get("source", "unknown"),
                    "chunks": len([d for d in split_docs if d.metadata.get("source") == doc.metadata.get("source", "")])
                })
            
            # Save metadata
            metadata_file = dept_path / "metadata.json"
            with open(metadata_file, "w") as f:
                json.dump(self.metadata[department], f, indent=2)

            return len(split_docs)

        except Exception as e:
            logger.error(f"Error adding documents to {department}: {e}")
            raise

    def search_department_documents(
        self,
        department: str,
        query: str,
        k: int = 3
    ) -> List[Tuple]:
        """Search for documents in a department's FAISS vector store with similarity scores"""
        try:
            vectorstore = self.get_or_create_vectorstore(department)
            if vectorstore is None:
                logger.warning(f"Vector store not initialized for {department}")
                return []
            
            results = vectorstore.similarity_search_with_score(query, k=k)
            return results

        except Exception as e:
            logger.error(f"Error searching documents for {department}: {e}")
            return []

    def search_with_scores(
        self,
        department: str,
        query: str,
        k: int = 3,
        score_threshold: float = 0.7
    ) -> list:
        """Search with similarity scores and threshold filtering"""
        try:
            vectorstore = self.get_or_create_vectorstore(department)
            if vectorstore is None:
                logger.warning(f"Vector store not initialized for {department}")
                return []
            
            results = vectorstore.similarity_search_with_score(query, k=k)
            
            # Filter by score threshold
            # FAISS returns distances (lower is better), convert to similarity (higher is better)
            filtered_results = [
                (doc, 1 - score) for doc, score in results 
                if (1 - score) >= score_threshold
            ]
            
            return filtered_results

        except Exception as e:
            logger.error(f"Error searching with scores for {department}: {e}")
            return []

    def get_retriever(self, department: str, k: int = 3):
        """Get a retriever for a department"""
        try:
            vectorstore = self.get_or_create_vectorstore(department)
            if vectorstore is None:
                logger.warning(f"Vector store not initialized for {department}")
                return None
            return vectorstore.as_retriever(search_kwargs={"k": k})
        except Exception as e:
            logger.error(f"Error getting retriever for {department}: {e}")
            return None

    def clear_department_store(self, department: str):
        """Clear FAISS index for a department"""
        try:
            dept_path = self.get_vectorstore_path(department)
            if dept_path.exists():
                import shutil
                shutil.rmtree(dept_path)
                if department in self.vectorstores:
                    del self.vectorstores[department]
                if department in self.metadata:
                    del self.metadata[department]
                logger.info(f"Cleared FAISS vector store for {department}")
        except Exception as e:
            logger.error(f"Error clearing vector store for {department}: {e}")
            raise

    def get_vectorstore_stats(self) -> dict:
        """Get statistics about all FAISS vector stores"""
        stats = {}
        for department, vectorstore in self.vectorstores.items():
            try:
                metadata = self.metadata.get(department, {})
                stats[department] = {
                    "total_chunks": metadata.get("total_chunks", 0),
                    "documents": metadata.get("documents", []),
                    "vector_store_path": str(self.get_vectorstore_path(department)),
                    "index_type": "FAISS"
                }
            except Exception as e:
                logger.warning(f"Could not get stats for {department}: {e}")
        
        return stats


# Singleton instance
_embedding_manager = None


def get_embedding_manager() -> EmbeddingManager:
    """Get or create the embedding manager singleton"""
    global _embedding_manager
    if _embedding_manager is None:
        _embedding_manager = EmbeddingManager()
    return _embedding_manager
