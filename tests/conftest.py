import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.store import reset_store
from mcp_server.api_client import set_client


@pytest.fixture(autouse=True)
def reset_api_state() -> None:
    reset_store()
    set_client(TestClient(app))
    yield
    set_client(None)
    reset_store()


@pytest.fixture
def anyio_backend() -> str:
    return "asyncio"
