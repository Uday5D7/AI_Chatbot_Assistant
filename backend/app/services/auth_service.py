"""
Business logic for authentication: registering users, verifying login
credentials, and looking users up by id. Keeps routers thin.
"""
from datetime import datetime, timezone
from typing import Optional

from bson import ObjectId
from fastapi import HTTPException, status

from app.database import get_db
from app.models.user import UserCreate, UserInDB
from app.utils.security import hash_password, verify_password


def _doc_to_user(doc: dict) -> UserInDB:
    return UserInDB(
        id=str(doc["_id"]),
        name=doc["name"],
        email=doc["email"],
        hashed_password=doc["hashed_password"],
        theme=doc.get("theme", "dark"),
        favorite_language=doc.get("favorite_language"),
        created_at=doc["created_at"],
    )


async def create_user(payload: UserCreate) -> UserInDB:
    db = get_db()
    email = payload.email.strip().lower()
    existing = await db.users.find_one({"email": email})
    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email already exists.",
        )

    doc = {
        "name": payload.name.strip(),
        "email": email,
        "hashed_password": hash_password(payload.password),
        "theme": "dark",
        "favorite_language": None,
        "created_at": datetime.now(timezone.utc),
    }
    result = await db.users.insert_one(doc)
    doc["_id"] = result.inserted_id
    return _doc_to_user(doc)


async def authenticate_user(email: str, password: str) -> UserInDB:
    db = get_db()
    doc = await db.users.find_one({"email": email.strip().lower()})
    if not doc or not verify_password(password, doc["hashed_password"]):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password.",
        )
    return _doc_to_user(doc)


async def get_user_by_id(user_id: str) -> Optional[UserInDB]:
    db = get_db()
    if not ObjectId.is_valid(user_id):
        return None
    doc = await db.users.find_one({"_id": ObjectId(user_id)})
    return _doc_to_user(doc) if doc else None
