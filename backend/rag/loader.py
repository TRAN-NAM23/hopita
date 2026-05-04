"""
Document loaders for RAG system - support multiple file formats and departments
Supports: PDF, DOCX, TXT, CSV, and Markdown files
"""
import os
from pathlib import Path
from typing import List, Optional
from langchain_community.document_loaders import (
    DirectoryLoader,
    TextLoader,
    PyPDFLoader,
    Docx2txtLoader,
)
from langchain_community.document_loaders.csv_loader import CSVLoader
from langchain_core.documents import Document
from app.utils.logger import logger

# Support markdown as plain text (TextLoader)
SUPPORTED_EXTENSIONS = {
    '.pdf': PyPDFLoader,
    '.docx': Docx2txtLoader,
    '.doc': Docx2txtLoader,
    '.txt': TextLoader,
    '.md': TextLoader,  # Markdown files
    '.markdown': TextLoader,
    '.csv': CSVLoader,
}

DEPARTMENTS = ['hr', 'sales', 'dev', 'ceo', 'marketing', 'finance']


class DepartmentDataLoader:
    """Load documents from department-specific data folders"""

    def __init__(self, data_base_path: str = None):
        if data_base_path is None:
            data_base_path = Path(__file__).parent.parent.parent / "data"
        self.data_base_path = Path(data_base_path)
        self.documents_cache = {}

    def load_department_documents(self, department: str) -> List[Document]:
        """Load all documents for a specific department"""
        if department.lower() not in DEPARTMENTS:
            logger.warning(f"Department {department} not recognized. Using available departments.")

        department_path = self.data_base_path / department.lower()

        if not department_path.exists():
            logger.warning(f"Department path does not exist: {department_path}")
            return []

        documents = []
        try:
            for file_path in department_path.rglob('*'):
                if file_path.is_file():
                    doc = self._load_single_file(file_path)
                    if doc:
                        documents.extend(doc)
                        logger.info(f"Loaded {file_path.name} for {department}")

            logger.info(f"Total documents loaded for {department}: {len(documents)}")
            return documents

        except Exception as e:
            logger.error(f"Error loading department documents for {department}: {e}")
            return []

    def load_all_departments(self) -> dict:
        """Load documents for all departments"""
        all_docs = {}
        for dept in DEPARTMENTS:
            docs = self.load_department_documents(dept)
            if docs:
                all_docs[dept] = docs
                logger.info(f"Loaded {len(docs)} documents for {dept}")

        return all_docs

    def load_uploaded_files(self, file_paths: List[str]) -> List[Document]:
        """Load documents from uploaded files"""
        documents = []
        for file_path in file_paths:
            doc = self._load_single_file(file_path)
            if doc:
                documents.extend(doc)

        return documents

    def _load_single_file(self, file_path: str | Path) -> Optional[List[Document]]:
        """Load a single file and return list of documents"""
        file_path = Path(file_path)

        if not file_path.exists():
            logger.warning(f"File not found: {file_path}")
            return None

        try:
            suffix = file_path.suffix.lower()

            # Skip unsupported files
            if suffix not in SUPPORTED_EXTENSIONS:
                logger.debug(f"Skipping unsupported file: {file_path}")
                return None

            loader_class = SUPPORTED_EXTENSIONS[suffix]

            # Special handling for CSV
            if suffix == '.csv':
                loader = loader_class(
                    str(file_path),
                    csv_args={
                        "delimiter": ",",
                        "quotechar": '"',
                    }
                )
            else:
                loader = loader_class(str(file_path))

            documents = loader.load()

            # Add metadata about source department/file
            for doc in documents:
                doc.metadata['source_file'] = file_path.name
                doc.metadata['file_path'] = str(file_path)

            return documents

        except Exception as e:
            logger.error(f"Error loading file {file_path}: {e}")
            return None

    def refresh_cache(self):
        """Refresh the documents cache"""
        self.documents_cache = self.load_all_departments()
        logger.info(f"Cache refreshed. Departments loaded: {list(self.documents_cache.keys())}")


# Singleton instance
_loader_instance = None


def get_document_loader() -> DepartmentDataLoader:
    """Get or create the document loader singleton"""
    global _loader_instance
    if _loader_instance is None:
        _loader_instance = DepartmentDataLoader()
    return _loader_instance
