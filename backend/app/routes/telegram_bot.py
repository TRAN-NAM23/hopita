"""
Telegram Bot Integration
Allows users to interact with the AI Assistant via Telegram
"""
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import Optional, Dict, Any
import os
import logging
from app.services.rag_service import RAGService
from app.utils.logger import logger

router = APIRouter()
rag_service = RAGService()

# Telegram configuration
TELEGRAM_BOT_TOKEN = os.getenv('TELEGRAM_BOT_TOKEN', '')
TELEGRAM_WEBHOOK_PATH = os.getenv('TELEGRAM_WEBHOOK_PATH', '/telegram/webhook')

# In-memory user sessions (should be in database for production)
user_sessions = {}


class TelegramMessage(BaseModel):
    """Telegram message model"""
    chat_id: int
    user_id: int
    username: Optional[str]
    text: str
    message_type: str = "text"  # text, document, etc.


class TelegramUpdate(BaseModel):
    """Telegram webhook update"""
    update_id: int
    message: Optional[Dict[str, Any]] = None
    callback_query: Optional[Dict[str, Any]] = None


def get_user_session(user_id: int) -> Dict:
    """Get or create user session"""
    if user_id not in user_sessions:
        user_sessions[user_id] = {
            "user_id": user_id,
            "department": "general",
            "conversation_history": [],
            "last_activity": None,
            "selected_agent": None
        }
    return user_sessions[user_id]


def update_user_session(user_id: int, updates: Dict):
    """Update user session"""
    session = get_user_session(user_id)
    session.update(updates)
    return session


async def send_telegram_message(chat_id: int, text: str) -> bool:
    """
    Send message to Telegram user
    In production, use python-telegram-bot library
    """
    try:
        if not TELEGRAM_BOT_TOKEN:
            logger.warning("TELEGRAM_BOT_TOKEN not configured")
            return False
        
        import requests
        
        url = f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/sendMessage"
        payload = {
            "chat_id": chat_id,
            "text": text,
            "parse_mode": "HTML"
        }
        
        response = requests.post(url, json=payload, timeout=10)
        return response.status_code == 200
    
    except Exception as e:
        logger.error(f"Error sending Telegram message: {e}")
        return False


async def process_telegram_message(message: TelegramMessage) -> str:
    """
    Process Telegram message and return response
    """
    try:
        user_id = message.user_id
        user_session = get_user_session(user_id)
        text = message.text.strip()
        
        # Commands
        if text.startswith('/'):
            return await handle_telegram_command(text, user_session, message.chat_id)
        
        # Regular message - query RAG
        result = rag_service.query_with_agent(
            question=text,
            department=user_session["department"],
            conversation_history=user_session["conversation_history"]
        )
        
        # Update conversation history
        user_session["conversation_history"].append({"role": "user", "content": text})
        user_session["conversation_history"].append({
            "role": "assistant",
            "content": result.get("answer", "Sorry, I couldn't generate a response.")
        })
        
        return result.get("answer", "No answer generated")
    
    except Exception as e:
        logger.error(f"Error processing Telegram message: {e}")
        return f"❌ Error: {str(e)}"


async def handle_telegram_command(
    command: str,
    user_session: Dict,
    chat_id: int
) -> str:
    """
    Handle Telegram commands
    """
    if command == '/start':
        return "👋 Welcome to AI Assistant!\n\nUse:\n/departments - Select department\n/help - Show help"
    
    elif command == '/help':
        return """🤖 Commands:
/start - Welcome message
/departments - List departments
/select [dept] - Select department
/chat - Chat with AI
/history - View conversation
/clear - Clear history
/status - Service status"""
    
    elif command == '/departments':
        return """Select a department:
• hr - Human Resources
• sales - Sales & Marketing
• dev - Development
• finance - Finance
• marketing - Marketing
• ceo - Executive/CEO"""
    
    elif command.startswith('/select '):
        dept = command.replace('/select ', '').strip().lower()
        valid_depts = ['hr', 'sales', 'dev', 'finance', 'marketing', 'ceo', 'general']
        
        if dept in valid_depts:
            update_user_session(user_session['user_id'], {'department': dept})
            return f"✅ Department changed to: {dept.upper()}"
        else:
            return f"❌ Invalid department: {dept}"
    
    elif command == '/status':
        stats = rag_service.embedding_manager.get_vectorstore_stats()
        status_text = "📊 Service Status:\n\n"
        status_text += f"Model: GPT-4o-mini\n"
        status_text += f"Vector DB: FAISS\n"
        status_text += f"Departments: {len(stats)}\n"
        for dept, info in stats.items():
            status_text += f"  • {dept}: {info.get('total_chunks', 0)} chunks\n"
        return status_text
    
    elif command == '/clear':
        update_user_session(user_session['user_id'], {'conversation_history': []})
        return "✅ Conversation history cleared"
    
    elif command == '/history':
        history = user_session.get('conversation_history', [])
        if not history:
            return "📝 No conversation history"
        
        history_text = "📝 Recent messages:\n\n"
        for msg in history[-6:]:  # Last 3 exchanges
            role = "👤 You" if msg['role'] == 'user' else "🤖 AI"
            history_text += f"{role}: {msg['content'][:100]}...\n\n"
        return history_text
    
    else:
        return f"❓ Unknown command: {command}\nType /help for available commands"


@router.post("/webhook")
async def handle_telegram_webhook(update: TelegramUpdate) -> Dict:
    """
    Handle incoming Telegram webhook updates
    """
    try:
        logger.info(f"Received Telegram webhook update: {update.update_id}")
        
        if update.message:
            message_data = update.message
            
            # Extract message info
            chat_id = message_data.get('chat', {}).get('id')
            user_id = message_data.get('from', {}).get('id')
            username = message_data.get('from', {}).get('username', 'unknown')
            text = message_data.get('text', '')
            
            if not text or not chat_id or not user_id:
                return {"status": "ignored", "reason": "Invalid message format"}
            
            # Process message
            tg_message = TelegramMessage(
                chat_id=chat_id,
                user_id=user_id,
                username=username,
                text=text
            )
            
            response = await process_telegram_message(tg_message)
            
            # Send response
            await send_telegram_message(chat_id, response)
            
            logger.info(f"Message from @{username} ({user_id}) processed")
            
            return {"status": "success", "message_processed": True}
        
        return {"status": "ok"}
    
    except Exception as e:
        logger.error(f"Error handling Telegram webhook: {e}")
        return {"status": "error", "details": str(e)}


@router.get("/status")
async def get_telegram_status() -> Dict:
    """Get Telegram bot status"""
    try:
        bot_token_set = bool(TELEGRAM_BOT_TOKEN)
        active_users = len(user_sessions)
        
        return {
            "status": "operational" if bot_token_set else "not_configured",
            "bot_token_configured": bot_token_set,
            "active_users": active_users,
            "users": list(user_sessions.keys()),
            "webhook_path": TELEGRAM_WEBHOOK_PATH
        }
    
    except Exception as e:
        logger.error(f"Error getting Telegram status: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/send-message")
async def send_direct_message(
    user_id: int,
    message: str
) -> Dict:
    """
    Send direct message to Telegram user (for admin use)
    """
    try:
        session = get_user_session(user_id)
        chat_id = session.get('chat_id')
        
        if not chat_id:
            return {
                "status": "warning",
                "message": f"Chat ID not found for user {user_id}"
            }
        
        success = await send_telegram_message(chat_id, message)
        
        return {
            "status": "success" if success else "failed",
            "user_id": user_id,
            "message_sent": success
        }
    
    except Exception as e:
        logger.error(f"Error sending direct message: {e}")
        raise HTTPException(status_code=500, detail=str(e))
