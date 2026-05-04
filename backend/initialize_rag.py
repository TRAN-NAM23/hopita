#!/usr/bin/env python3
"""Initialize RAG system by loading documents from data folder and embedding them"""
import sys
import os
from pathlib import Path
from dotenv import load_dotenv

# Load environment variables from .env
env_path = Path(__file__).parent / ".env"
load_dotenv(env_path)

sys.path.insert(0, os.path.dirname(__file__))

from app.services.rag_service import get_rag_service
from app.utils.logger import logger

def main():
    rag_service = get_rag_service()
    logger.info("Starting RAG initialization...")
    
    results = rag_service.initialize_all_departments()
    
    logger.info(f"RAG initialization completed")
    
    # Print results
    print("\n" + "="*60)
    print("RAG INITIALIZATION RESULTS")
    print("="*60)
    
    for dept, result in results.items():
        status = result.get('status')
        if status == 'success':
            docs = result.get('documents_loaded', 0)
            chunks = result.get('chunks_created', 0)
            print(f"✓ {dept.upper():10} - {docs} docs, {chunks} chunks")
        else:
            print(f"✗ {dept.upper():10} - {status}")
            if 'error' in result:
                print(f"            Error: {result['error']}")
    
    print("="*60)

if __name__ == "__main__":
    main()
