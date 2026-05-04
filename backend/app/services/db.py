import os
from pathlib import Path
from typing import Any, Optional
import ssl
import certifi

from dotenv import load_dotenv
from fastapi import HTTPException, Request
from motor.motor_asyncio import AsyncIOMotorClient
from app.utils.logger import logger

BASE_DIR = Path(__file__).resolve().parent.parent.parent
load_dotenv(BASE_DIR / ".env")

MONGODB_URI = os.getenv('MONGODB_URI', '')
MONGODB_DB = os.getenv('MONGODB_DB', 'ai_assistant')

if not MONGODB_URI:
    logger.warning(f'MONGODB_URI not found in .env, using default MongoDB connection')
    MONGODB_URI = 'mongodb://localhost:27017'

_client: Optional[AsyncIOMotorClient] = None


def get_mongo_client() -> AsyncIOMotorClient:
    global _client
    # Allow an INSECURE debug mode to bypass TLS cert/hostname checks
    # Use only for local debugging: set MONGO_TLS_INSECURE=1 in your env
    insecure_tls = os.getenv('MONGO_TLS_INSECURE', '0') == '1'
    if _client is None:
        # Use proper CA bundle for TLS when connecting to MongoDB Atlas
        if 'mongodb+srv://' in MONGODB_URI:
            client_kwargs = dict(
                tls=True,
                tlsCAFile=certifi.where(),
                serverSelectionTimeoutMS=10000,
                retryWrites=True,
                connectTimeoutMS=10000,
                socketTimeoutMS=10000,
            )
            if insecure_tls:
                # Disable certificate and hostname validation (debug only)
                client_kwargs.update(
                    tlsAllowInvalidCertificates=True,
                    tlsAllowInvalidHostnames=True,
                )
            _client = AsyncIOMotorClient(MONGODB_URI, **client_kwargs)
        else:
            # Local MongoDB doesn't need Atlas TLS options
            _client = AsyncIOMotorClient(
                MONGODB_URI,
                serverSelectionTimeoutMS=10000,
                connectTimeoutMS=10000,
                socketTimeoutMS=10000,
            )
    return _client


async def get_database(request: Request) -> Any:
    """Async database dependency"""
    db = getattr(request.app.state, 'db', None)
    if db is None:
        # Try to reinitialize if it wasn't set on startup
        try:
            client = get_mongo_client()
            db = client[MONGODB_DB]
            request.app.state.mongo_client = client
            request.app.state.db = db
        except Exception as e:
            logger.error(f'Failed to get database: {str(e)}')
            raise HTTPException(status_code=500, detail='MongoDB database is not available')
    return db


async def connect_db(app: Any) -> None:
    """Initialize MongoDB connection on startup"""
    try:
        client = get_mongo_client()
        # Don't test connection on startup to avoid blocking
        # Connection will be established on first use
        app.state.mongo_client = client
        app.state.db = client[MONGODB_DB]
        logger.info(f'MongoDB client initialized for {MONGODB_DB}')
    except Exception as e:
        logger.warning(f'Error initializing MongoDB client: {str(e)}')
        # Don't raise - allow server to start even if MongoDB is not available
        app.state.mongo_client = None
        app.state.db = None


async def close_db_connection(app: Any) -> None:
    """Close MongoDB connection on shutdown"""
    mongo_client = getattr(app.state, 'mongo_client', None)
    if mongo_client:
        mongo_client.close()
        logger.info('Closed MongoDB connection')
