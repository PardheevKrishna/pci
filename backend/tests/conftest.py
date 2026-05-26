"""Shared pytest fixtures. The PCI model is built once per test session."""
import pytest
from fastapi.testclient import TestClient

from app import main
from app.state import AppState


@pytest.fixture(scope="session")
def state() -> AppState:
    return AppState()


@pytest.fixture(scope="session")
def client(state) -> TestClient:
    main.STATE = state                      # reuse the model; skip rebuild
    with TestClient(main.app) as c:
        yield c
