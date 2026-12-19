"""Uploads from the review screen must use OCR for pictures and scanned PDFs."""

from __future__ import annotations

import io

import pymupdf
import pytest
from fastapi.testclient import TestClient
from PIL import Image

from app.models import Document
from app.services.ocr_service import OCRResult, OCRService

TEXT = "Institution Name: Scan Test College\nLand Area: 5.20 Acres"


def _picture() -> bytes:
    output = io.BytesIO()
    Image.new("RGB", (300, 200), "white").save(output, "PNG")
    return output.getvalue()


def _scanned_pdf() -> bytes:
    document = pymupdf.open()
    page = document.new_page()
    page.insert_image(page.rect, stream=_picture())
    return document.tobytes()


FILES = [("scan.png", _picture(), "image/png"), ("scan.pdf", _scanned_pdf(), "application/pdf")]


def _upload(client: TestClient, file: tuple) -> dict:
    created = client.post(
        "/api/v1/applications",
        json={
            "institution_name": "Scan Test College",
            "application_category": "New Institution",
            "academic_year": "2025-2026",
        },
    )
    response = client.post(f"/api/v1/submissions/{created.json()['id']}/documents/upload", files={"file": file})
    assert response.status_code == 200, response.text
    return response.json()


@pytest.mark.parametrize("file", FILES, ids=["picture", "scanned-pdf"])
def test_scans_are_sent_to_ocr(client: TestClient, monkeypatch: pytest.MonkeyPatch, file: tuple) -> None:
    # Tesseract itself is replaced here: this checks the wiring, not how well it reads
    monkeypatch.setattr(OCRService, "extract_text", lambda *_: OCRResult(text=TEXT, success=True))
    body = _upload(client, file)
    assert body["ocrUsed"] is True
    assert body["extractedFields"]["landArea"] == "5.20 Acres"


@pytest.mark.parametrize("file", FILES, ids=["picture", "scanned-pdf"])
def test_missing_tesseract_is_reported(
    client: TestClient, db_session, monkeypatch: pytest.MonkeyPatch, file: tuple
) -> None:
    monkeypatch.setattr(OCRService, "is_engine_available", lambda *_: False)
    body = _upload(client, file)
    assert body["ocrUsed"] is False
    assert "Tesseract" in body["ocrStatus"]
    document = db_session.query(Document).filter(Document.sha256_hash == body["checksumSha256"]).one()
    assert document.processing_status.value == "needs_review"
