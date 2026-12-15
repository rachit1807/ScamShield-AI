from itertools import count
import os
import tempfile
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

test_root = tempfile.TemporaryDirectory()
os.environ["DATABASE_URL"] = f"sqlite:///{Path(test_root.name) / 'test.db'}"
os.environ["APP_ENV"] = "development"
os.environ["JWT_SECRET"] = "isolated-pytest-secret-not-used-by-deployment"

from app.main import app
from app.db import Base, engine

clients = count(1)


@pytest.fixture
def client():
    Base.metadata.drop_all(engine)
    with TestClient(app, client=(f"192.0.2.{next(clients)}", 12345)) as test_client:
        yield test_client
