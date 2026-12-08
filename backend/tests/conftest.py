import os
import tempfile
from pathlib import Path

import pytest

# Isolate test database & JWT secret before importing application modules
_test_dir = tempfile.TemporaryDirectory()
os.environ["JWT_SECRET_KEY"] = "pytest-yieldsense-super-secret-key-2026"
os.environ["DATABASE_URL"] = f"sqlite:///{Path(_test_dir.name, 'pytest_yieldsense.db').as_posix()}"

from fastapi.testclient import TestClient  # noqa: E402
from app.database.session import engine  # noqa: E402
from main import app  # noqa: E402


@pytest.fixture(scope="session")
def client():
    with TestClient(app) as test_client:
        yield test_client
    engine.dispose()
    _test_dir.cleanup()
