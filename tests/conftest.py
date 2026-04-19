"""Pytest fixtures — set env before importing the app."""

from __future__ import annotations

import os

os.environ.setdefault("SYNTHFACE_USE_MEMORY", "1")
os.environ.setdefault("SYNTHFACE_INLINE", "1")
os.environ.setdefault("SYNTHFACE_SERVE_STATIC", "1")

import pytest
from fastapi.testclient import TestClient


@pytest.fixture
def client() -> TestClient:
    from backend.main import app

    return TestClient(app)
