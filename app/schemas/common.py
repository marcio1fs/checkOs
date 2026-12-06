"""Schemas comuns."""
from datetime import date, datetime
from typing import Any, Optional

from pydantic import BaseModel, ConfigDict


class Message(BaseModel):
    message: str


class ApiResponse(BaseModel):
    success: bool = True
    data: Optional[Any] = None
    message: Optional[str] = None


class AttachmentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    entity: str
    entity_id: Optional[int] = None
    filename: str
    path: str
    content_type: Optional[str] = None
    created_at: datetime


class UploadResult(BaseModel):
    id: int
    filename: str
    path: str
    content_type: Optional[str] = None


class Paginated(BaseModel):
    total: int
    page: int
    page_size: int
    items: list


class DateRange(BaseModel):
    start: Optional[date] = None
    end: Optional[date] = None
