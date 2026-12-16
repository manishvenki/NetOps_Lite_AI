import logging
from typing import Optional

from motor.motor_asyncio import AsyncIOMotorClient, AsyncIOMotorDatabase
from pymongo import ASCENDING, DESCENDING, IndexModel

from app.core.config import get_settings

logger = logging.getLogger(__name__)


class DatabaseManager:
    """Manages MongoDB async connection lifecycle and collection indexes."""

    def __init__(self) -> None:
        self.client: Optional[AsyncIOMotorClient] = None
        self.db: Optional[AsyncIOMotorDatabase] = None

    async def connect(self) -> None:
        if self.db is not None:
            return
        settings = get_settings()
        self.client = AsyncIOMotorClient(
            settings.mongodb_uri,
            serverSelectionTimeoutMS=5000,
        )
        self.db = self.client[settings.mongodb_db_name]
        await self.ensure_indexes()
        logger.info("Connected to MongoDB database '%s'", settings.mongodb_db_name)

    async def disconnect(self) -> None:
        if self.client is not None:
            self.client.close()
            self.client = None
            self.db = None
            logger.info("Disconnected from MongoDB")

    def set_database(self, db: AsyncIOMotorDatabase) -> None:
        """Allow injecting a test/mock database instance."""
        self.db = db

    async def ping(self) -> bool:
        if self.db is None:
            return False
        try:
            await self.db.command("ping")
            return True
        except Exception as exc:
            logger.warning("MongoDB ping failed: %s", exc)
            return False

    async def ensure_indexes(self) -> None:
        if self.db is None:
            return
        try:
            await self.db.users.create_indexes(
                [
                    IndexModel([("email", ASCENDING)], unique=True),
                    IndexModel([("role", ASCENDING)]),
                    IndexModel([("is_active", ASCENDING)]),
                ]
            )
            await self.db.incidents.create_indexes(
                [
                    IndexModel([("ticket_ref", ASCENDING)], unique=True),
                    IndexModel([("status", ASCENDING), ("priority", ASCENDING)]),
                    IndexModel([("category", ASCENDING)]),
                    IndexModel([("reporter_id", ASCENDING)]),
                    IndexModel([("assignee_id", ASCENDING)]),
                    IndexModel([("created_at", DESCENDING)]),
                    IndexModel([("sla_due_at", ASCENDING)]),
                ]
            )
            await self.db.incident_comments.create_indexes(
                [
                    IndexModel([("incident_id", ASCENDING), ("created_at", ASCENDING)]),
                ]
            )
            await self.db.incident_activities.create_indexes(
                [
                    IndexModel([("incident_id", ASCENDING), ("created_at", DESCENDING)]),
                ]
            )
            await self.db.log_analysis_jobs.create_indexes(
                [
                    IndexModel([("uploaded_by", ASCENDING), ("created_at", DESCENDING)]),
                    IndexModel([("incident_id", ASCENDING)]),
                    IndexModel([("status", ASCENDING)]),
                ]
            )
            await self.db.knowledge_documents.create_indexes(
                [
                    IndexModel([("created_at", DESCENDING)]),
                    IndexModel([("category", ASCENDING)]),
                    IndexModel([("access_roles", ASCENDING)]),
                    IndexModel([("uploaded_by", ASCENDING)]),
                ]
            )
            await self.db.knowledge_chunks_metadata.create_indexes(
                [
                    IndexModel([("document_id", ASCENDING), ("chunk_index", ASCENDING)]),
                    IndexModel([("vector_id", ASCENDING)], unique=True),
                ]
            )
            await self.db.ai_analysis_results.create_indexes(
                [
                    IndexModel([("incident_id", ASCENDING), ("analysis_type", ASCENDING), ("created_at", DESCENDING)]),
                ]
            )
            await self.db.reports.create_indexes(
                [
                    IndexModel([("incident_id", ASCENDING), ("created_at", DESCENDING)]),
                    IndexModel([("generated_by", ASCENDING)]),
                ]
            )
            await self.db.audit_logs.create_indexes(
                [
                    IndexModel([("created_at", DESCENDING)]),
                    IndexModel([("actor_id", ASCENDING)]),
                    IndexModel([("action", ASCENDING)]),
                    IndexModel([("resource_type", ASCENDING)]),
                ]
            )
        except Exception as exc:
            logger.warning("Index creation encountered warning: %s", exc)


db_manager = DatabaseManager()


def get_db() -> AsyncIOMotorDatabase:
    if db_manager.db is None:
        raise RuntimeError("Database is not initialized")
    return db_manager.db
