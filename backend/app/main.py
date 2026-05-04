from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.routes import chat, upload, auth, rag_management, n8n_integration, telegram_bot
from app.routes import conversations
from app.services.db import connect_db, close_db_connection
from app.utils.logger import logger

app = FastAPI(
    title="AI Assistant Backend",
    description="Multi-agent RAG system with FAISS vector DB and GPT-4o-mini",
    version="1.0.0"
)

origins = [
    "http://localhost:5173",
    "http://127.0.0.1:5173",
    "http://localhost:5174",
    "http://127.0.0.1:5174",
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router, prefix="/auth", tags=["auth"])
app.include_router(chat.router, prefix="/chat", tags=["chat"])
app.include_router(upload.router, prefix="/upload", tags=["upload"])
app.include_router(conversations.router, prefix="/conversations", tags=["conversations"])
app.include_router(rag_management.router, prefix="/rag", tags=["rag"])
app.include_router(n8n_integration.router, prefix="/n8n", tags=["n8n"])
app.include_router(telegram_bot.router, prefix="/telegram", tags=["telegram"])


@app.on_event("startup")
async def startup_event():
    logger.info("Starting up FastAPI application...")
    await connect_db(app)
    logger.info("Startup event completed")


@app.on_event("shutdown")
async def shutdown_event():
    logger.info("Shutting down FastAPI application...")
    await close_db_connection(app)


@app.get("/")
async def root():
    return {"message": "AI Assistant backend is running"}
