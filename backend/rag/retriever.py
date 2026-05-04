"""
Retriever for RAG system - handles document retrieval with ranking and filtering
"""
from typing import List, Optional
from langchain_core.documents import Document
from rag.embedding import get_embedding_manager
from app.utils.logger import logger


class DepartmentRetriever:
    """Retrieve documents from department-specific vector stores"""

    def __init__(self):
        self.embedding_manager = get_embedding_manager()

    def retrieve_documents(
        self,
        department: str,
        query: str,
        k: int = 5,
        score_threshold: float = 0.3,
        filter_metadata: Optional[dict] = None
    ) -> List[Document]:
        """Retrieve and rank documents from department vector store"""
        try:
            # Get documents with scores
            results = self.embedding_manager.search_with_scores(
                department=department,
                query=query,
                k=k * 2,  # Get more to filter
                score_threshold=0.0
            )

            # Filter by score threshold and metadata
            filtered_results = []
            for doc, score in results:
                similarity = 1 - score  # Convert distance to similarity
                
                if similarity < score_threshold:
                    continue

                # Apply metadata filters if provided
                if filter_metadata:
                    skip = False
                    for key, value in filter_metadata.items():
                        if doc.metadata.get(key) != value:
                            skip = True
                            break
                    if skip:
                        continue

                filtered_results.append((doc, similarity))

            # Sort by score descending and limit to k
            filtered_results.sort(key=lambda x: x[1], reverse=True)
            filtered_results = filtered_results[:k]

            documents = [doc for doc, _ in filtered_results]
            
            logger.debug(
                f"Retrieved {len(documents)} documents for {department} query: {query[:50]}..."
            )
            
            return documents

        except Exception as e:
            logger.error(f"Error retrieving documents for {department}: {e}")
            return []

    def retrieve_with_context(
        self,
        department: str,
        query: str,
        k: int = 5
    ) -> tuple[List[Document], dict]:
        """Retrieve documents and return with context information"""
        try:
            docs = self.retrieve_documents(department, query, k)
            
            context = {
                "department": department,
                "query": query,
                "num_results": len(docs),
                "sources": list(set(doc.metadata.get("source_file", "unknown") for doc in docs))
            }
            
            return docs, context

        except Exception as e:
            logger.error(f"Error retrieving with context: {e}")
            return [], {}

    def search_across_departments(
        self,
        query: str,
        departments: Optional[List[str]] = None,
        k_per_dept: int = 3
    ) -> dict[str, List[Document]]:
        """Search across multiple departments and return results by department"""
        if departments is None:
            departments = ['hr', 'sales', 'dev', 'ceo']

        results = {}
        
        for dept in departments:
            docs = self.retrieve_documents(
                department=dept,
                query=query,
                k=k_per_dept,
                score_threshold=0.2
            )
            if docs:
                results[dept] = docs
                logger.info(f"Found {len(docs)} documents in {dept}")

        logger.info(f"Cross-department search returned results from {len(results)} departments")
        return results

    def get_retriever_chain(self, department: str):
        """Get a retriever chain for use with LangChain"""
        retriever = self.embedding_manager.get_retriever(department, k=5)
        return retriever

    def format_documents_for_context(
        self,
        documents: List[Document],
        max_length: int = 3000
    ) -> str:
        """Format documents into a single context string"""
        context_parts = []
        total_length = 0

        for doc in documents:
            source = doc.metadata.get("source_file", "unknown")
            content = f"[{source}]\n{doc.page_content}\n"
            
            if total_length + len(content) > max_length:
                logger.debug(f"Context length limit reached. Using {len(context_parts)} documents")
                break

            context_parts.append(content)
            total_length += len(content)

        return "\n---\n".join(context_parts)

    def hybrid_search(
        self,
        department: str,
        query: str,
        keywords: Optional[List[str]] = None,
        k: int = 5
    ) -> List[Document]:
        """Hybrid search combining semantic and keyword matching"""
        try:
            # Get semantic results
            semantic_docs = self.retrieve_documents(department, query, k=k)

            if not keywords:
                return semantic_docs

            # Enhanced by keyword matching
            keyword_matches = []
            for doc in semantic_docs:
                content = doc.page_content.lower()
                matches = sum(1 for kw in keywords if kw.lower() in content)
                if matches > 0:
                    keyword_matches.append((doc, matches))

            # Sort by keyword matches first, then by position in original list
            keyword_matches.sort(key=lambda x: x[1], reverse=True)
            
            # Return keyword matches first, then others
            result_docs = [doc for doc, _ in keyword_matches]
            remaining = [doc for doc in semantic_docs if doc not in result_docs]
            
            return (result_docs + remaining)[:k]

        except Exception as e:
            logger.error(f"Error in hybrid search for {department}: {e}")
            return []


# Singleton instance
_retriever_instance = None


def get_retriever() -> DepartmentRetriever:
    """Get or create the retriever singleton"""
    global _retriever_instance
    if _retriever_instance is None:
        _retriever_instance = DepartmentRetriever()
    return _retriever_instance
