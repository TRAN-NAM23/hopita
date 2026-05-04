from typing import List, Optional
from pydantic import BaseModel, Field


class Message(BaseModel):
    role: str
    content: str


class ChatRequest(BaseModel):
    question: str
    department: str = Field(default="general", description="Department context (hr, sales, dev, ceo, etc.)")
    history: List[Message] = Field(default_factory=list)


class ChatResponse(BaseModel):
    answer: str
    department: Optional[str] = None
    sources: Optional[List[str]] = None
    context_found: Optional[bool] = None


class FileUploadResponse(BaseModel):
    filename: str
    message: str
    path: str | None = None


class FileProcessRequest(BaseModel):
    filename: str
    instruction: str


class FileProcessResponse(BaseModel):
    filename: str
    processed_path: str | None = None
    rows: int | None = None
    message: str
