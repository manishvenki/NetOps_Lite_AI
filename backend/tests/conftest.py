import os
import tempfile
from pathlib import Path
from typing import Dict

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from mongomock_motor import AsyncMongoMockClient

# Configure safe offline test defaults before importing app modules
os.environ["APP_ENV"] = "test"
os.environ["LLM_PROVIDER"] = "heuristic"
os.environ["CHROMA_MODE"] = "ephemeral"
os.environ["EMBEDDING_PROVIDER"] = "hash_fallback"
os.environ["UPLOAD_DIR"] = str(Path(tempfile.gettempdir()) / "netops_lite_ai_test_uploads")

from app.core.config import get_settings
from app.core.database import db_manager
from app.core.security import UserRole, hash_password
from app.main import create_app
from app.services.llm_provider import set_llm_provider
from app.services.rag_service import embedding_engine, vector_store


@pytest_asyncio.fixture
async def test_app():
    get_settings.cache_clear()
    mock_client = AsyncMongoMockClient()
    mock_db = mock_client["netops_lite_ai_test"]
    db_manager.set_database(mock_db)

    # Reset vector store & LLM override per test
    embedding_engine._mode = "hash"
    vector_store.reset_for_tests()
    set_llm_provider(None)

    app = create_app(enable_rate_limit=False)
    yield app, mock_db

    set_llm_provider(None)
    db_manager.db = None


@pytest_asyncio.fixture
async def client(test_app):
    app, _ = test_app
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://testserver") as ac:
        yield ac


@pytest_asyncio.fixture
async def seeded_users(client: AsyncClient) -> Dict[str, Dict[str, str]]:
    """Create Admin (first user), Support Engineer, and Employee accounts with tokens."""
    # First registered user automatically becomes Administrator
    admin_resp = await client.post(
        "/api/auth/register",
        json={
            "full_name": "Admin User",
            "email": "admin@netopslite.ai",
            "password": "AdminPassword123!",
            "department": "IT Operations",
        },
    )
    assert admin_resp.status_code == 201
    admin_data = admin_resp.json()

    # Admin creates Support Engineer
    sup_create = await client.post(
        "/api/users",
        headers={"Authorization": f"Bearer {admin_data['access_token']}"},
        json={
            "full_name": "Support Engineer",
            "email": "support@netopslite.ai",
            "password": "SupportPassword123!",
            "role": UserRole.SUPPORT.value,
            "department": "Application Reliability",
        },
    )
    assert sup_create.status_code == 201
    sup_login = await client.post(
        "/api/auth/login",
        json={"email": "support@netopslite.ai", "password": "SupportPassword123!"},
    )
    assert sup_login.status_code == 200
    sup_data = sup_login.json()

    # Self-registered second user becomes Employee
    emp_resp = await client.post(
        "/api/auth/register",
        json={
            "full_name": "Employee One",
            "email": "employee@netopslite.ai",
            "password": "EmployeePassword123!",
            "department": "Finance",
        },
    )
    assert emp_resp.status_code == 201
    emp_data = emp_resp.json()

    return {
        "admin": {
            "id": admin_data["user"]["id"],
            "token": admin_data["access_token"],
            "refresh": admin_data["refresh_token"],
            "headers": {"Authorization": f"Bearer {admin_data['access_token']}"},
        },
        "support": {
            "id": sup_data["user"]["id"],
            "token": sup_data["access_token"],
            "refresh": sup_data["refresh_token"],
            "headers": {"Authorization": f"Bearer {sup_data['access_token']}"},
        },
        "employee": {
            "id": emp_data["user"]["id"],
            "token": emp_data["access_token"],
            "refresh": emp_data["refresh_token"],
            "headers": {"Authorization": f"Bearer {emp_data['access_token']}"},
        },
    }
