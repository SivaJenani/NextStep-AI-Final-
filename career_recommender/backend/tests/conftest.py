"""Test setup: a throwaway database and stubs for the heavy optional models.

The admin and learning tests exercise the real FastAPI app, but the app pulls
in torch/whisper/OCR at import time. None of that is used by these paths, so
the modules are stubbed rather than installed.
"""

import os
import sys
import tempfile
import types
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND_DIR))

_TMP_DIR = tempfile.mkdtemp(prefix="nextstep-tests-")
os.environ.setdefault("DATABASE_URL", f"sqlite:///{_TMP_DIR}/test.db")
os.environ.setdefault("ADMIN_PASSWORD", "test-admin-password")


class _Stub:
    def __init__(self, *args, **kwargs):
        pass

    def __call__(self, *args, **kwargs):
        return self

    def __getattr__(self, name):
        return _Stub()

    def fit(self, *args, **kwargs):
        return self


for _name in (
    "sentence_transformers",
    "faiss",
    "openai",
    "faster_whisper",
    "av",
    "rapidocr_onnxruntime",
    "pdfplumber",
    "fitz",
    "docx",
    "htmldocx",
):
    _module = types.ModuleType(_name)
    _module.SentenceTransformer = _Stub
    _module.FaissIndex = _Stub
    _module.OpenAI = _Stub
    _module.WhisperModel = _Stub
    _module.__getattr__ = lambda attr, _s=_Stub: _s
    sys.modules.setdefault(_name, _module)


import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

import models


@pytest.fixture()
def session():
    """A throwaway SQLite database with every table created."""
    engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, future=True)
    models.Base.metadata.create_all(engine)
    factory = sessionmaker(bind=engine, autoflush=False, future=True)
    db = factory()
    try:
        yield db
    finally:
        db.close()


@pytest.fixture()
def client():
    """The real app, against the test database."""
    from fastapi.testclient import TestClient

    import main

    with TestClient(main.app) as test_client:
        yield test_client
