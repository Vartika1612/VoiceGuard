import pytest
from fastapi.testclient import TestClient
from src.main import app
from src.database import Base, engine

@pytest.fixture
def client():
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    with TestClient(app) as test_client:
        yield test_client
