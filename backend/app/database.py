"""
MongoDB connection management using Motor (async driver).
A single AsyncIOMotorClient is created at app startup and reused
for the lifetime of the process (connection pooling handled by the driver).
"""
import certifi
from motor.motor_asyncio import AsyncIOMotorClient
from app.config import get_settings

settings = get_settings()

client: AsyncIOMotorClient | None = None


def get_client() -> AsyncIOMotorClient:
    global client
    if client is None:
        kwargs = {"serverSelectionTimeoutMS": 5000}
        if settings.mongo_uri.startswith("mongodb+srv://") or "tls=true" in settings.mongo_uri.lower():
            kwargs["tlsCAFile"] = certifi.where()
        client = AsyncIOMotorClient(settings.mongo_uri, **kwargs)
    return client


def get_db():
    return get_client()[settings.mongo_db_name]


async def close_db_connection():
    global client
    if client is not None:
        client.close()
        client = None


async def ensure_indexes():
    """Create indexes needed for correctness/performance. Idempotent."""
    db = get_db()
    await db.users.create_index("email", unique=True)
    await db.chats.create_index([("user_id", 1), ("updated_at", -1)])
    await db.messages.create_index([("chat_id", 1), ("created_at", 1)])
