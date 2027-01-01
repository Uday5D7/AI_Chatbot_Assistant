"""Pydantic schemas for Chat and Message resources."""
from datetime import datetime
from typing import Literal, Optional
from pydantic import BaseModel, Field


class ChatCreate(BaseModel):
    title: str = Field(default="New Chat", max_length=200)


class ChatRename(BaseModel):
    title: str = Field(min_length=1, max_length=200)


class ChatOut(BaseModel):
    id: str
    title: str
    pinned: bool = False
    model: str = "gemini-helium"
    created_at: datetime
    updated_at: datetime


class MessageCreate(BaseModel):
    content: str = Field(min_length=1, max_length=20000)
    model: Optional[str] = None  # allow overriding model per-message


class MessageOut(BaseModel):
    id: str
    chat_id: str
    role: Literal["user", "assistant", "system"]
    content: str
    created_at: datetime
