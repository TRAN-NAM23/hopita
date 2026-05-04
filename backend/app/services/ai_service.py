import os
from typing import List, Optional, Dict
from langchain_openai import ChatOpenAI

from app.models.message import Message
from app.services.rag_service import get_rag_service
from app.utils.logger import logger

logger = logger


class AIService:
    """Main AI service using department-specific agents with RAG"""
    
    def __init__(self):
        self.llm = ChatOpenAI(
            openai_api_key=os.getenv('OPENAI_API_KEY'),
            model="gpt-3.5-turbo",
            temperature=0.7
        )
        self.rag_service = get_rag_service()

    def generate_answer(
        self,
        question: str,
        department: str = 'general',
        history: Optional[List[Message]] = None,
        api_key: Optional[str] = None,
    ) -> Dict:
        """
        Generate AI answer using LangChain with department-specific agent
        
        Args:
            question: User's question
            department: Target department (hr, sales, dev, ceo, etc.)
            history: Conversation history
            
        Returns:
            Dict with answer, department, sources, etc.
        """
        try:
            # Build conversation history
            conversation_history = None
            if history:
                conversation_history = []
                for msg in history[-3:]:  # Keep last 3 messages
                    conversation_history.append({
                        'role': msg.role if hasattr(msg, 'role') else msg.get('role', 'user'),
                        'content': msg.content if hasattr(msg, 'content') else msg.get('content', '')
                    })

            # Process query using department agent
            result = self.rag_service.query_with_agent(
                question=question,
                department=department,
                conversation_history=conversation_history,
              
            )

            logger.info(f"Generated answer for {department} from {result.get('num_sources', 0)} sources")
            return result

        except Exception as e:
            logger.error(f"Error generating answer: {e}")
            return {
                "answer": f"Error processing your question: {str(e)}",
                "error": True,
                "department": department
            }

    def search_documents(
        self,
        query: str,
        department: str
    ) -> List[str]:
        """Search for documents in a specific department"""
        return self.rag_service.retrieve_documents(query, department, k=5)

    def cross_department_search(
        self,
        query: str,
        departments: Optional[List[str]] = None
    ) -> Dict:
        """Search across multiple departments"""
        return self.rag_service.search_across_departments(query, departments)

    def get_rag_status(self) -> Dict:
        """Get status of RAG system"""
        return {
            "vectorstore_stats": self.rag_service.get_vectorstore_stats(),
            "agents_status": self.rag_service.get_agents_status()
        }


# Global AI service instance
_ai_service = None


def get_ai_service() -> AIService:
    """Get or create the AI service singleton"""
    global _ai_service
    if _ai_service is None:
        _ai_service = AIService()
    return _ai_service

    service = get_ai_service()
    return service.generate_answer(question, history)
