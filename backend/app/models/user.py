"""Pydantic schemas for User resources (request/response shapes)."""
from datetime import datetime
from typing import Optional
from pydantic import BaseModel, EmailStr, Field


class UserCreate(BaseModel):
    name: str = Field(min_length=1, max_length=80)
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)


class UserLogin(BaseModel):
    email: EmailStr
    password: str


class UserPublic(BaseModel):
    id: str
    name: str
    email: EmailStr
    theme: str = "dark"
    favorite_language: Optional[str] = None
    created_at: datetime


class UserInDB(BaseModel):
    id: str
    name: str
    email: EmailStr
    hashed_password: str
    theme: str = "dark"
    favorite_language: Optional[str] = None
    created_at: datetime


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserPublic
