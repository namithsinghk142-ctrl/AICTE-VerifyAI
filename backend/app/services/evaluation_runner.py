"""Benchmark that runs the real document pipeline on 24 labelled cases.

Each case in data/benchmark_cases.json holds the text of two small documents and the verdict a person
expects. For every case this module builds real PDF files, sends them through the same code an upload
uses (PDF reading, OCR, field extraction, cross-document checks, missing-document checks) and compares
the pipeline's answer with the expected one. No predicted answer or score is stored anywhere.
"""

from __future__ import annotations

import hashlib
import json
import tempfile
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import pymupdf
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from app.database import Base
from app.models import Application, Document, DocumentProcessingStatus
from app.services.cross_doc_engine import run_cross_doc_checks
from app.services.document_processor import DocumentProcessor
from app.services.file_storage import FileStorageService
from app.services.validation.engine import ValidationEngine

CASES_FILE = Path(__file__).resolve().parents[2] / "data" / "benchmark_cases.json"
BENCHMARK_CASES: list[dict[str, Any]] = json.loads(CASES_FILE.read_text(encoding="utf-8"))

LABELS = ["MATCH", "MISMATCH", "NEEDS_REVIEW", "MISSING"]
NO_VERDICT = "NO_VERDICT"  # the pipeline has no check that answers this case: counted as wrong
NOT_RUN = "NOT_RUN"  # a scan could not be read because Tesseract is not installed: not scored

_cached_results: dict[str, Any] | None = None


def _build_pdf(lines: list[str], scanned: bool) -> bytes:
    """Write lines to a one-page PDF. A scanned page keeps only a picture of the text."""
    document = pymupdf.open()
    page = document.new_page()
    for row, line in enumerate(lines):
        page.insert_text((72, 72 + row * 24), line, fontsize=12)
    if scanned:
        picture = page.get_pixmap(dpi=150)
        document = pymupdf.open()
        page = document.new_page()
        page.insert_image(page.rect, pixmap=picture)
    return document.tobytes()


def _run_pipeline(case: dict[str, Any], db: Session, storage: FileStorageService) -> tuple[str, str, str]:
    """Return (verdict, values the pipeline read, reason) for one case."""
    application = Application(
        institution_name="Northstar Institute of Technology",
        application_category=case["applicationCategory"],
        academic_year="2025-2026",
    )
    db.add(application)
    db.flush()

    documents = []
    for source in case["documents"]:
        content = _build_pdf(source["lines"], source["scanned"])
        document = Document(
            application_id=application.id,
            original_filename=source["name"],
            filename=source["name"],
            storage_reference=storage.save_file(content, ".pdf"),
            mime_type="application/pdf",
            file_size=len(content),
            sha256_hash=hashlib.sha256(content).hexdigest(),
        )
        db.add(document)
        db.flush()
        documents.append(DocumentProcessor(storage).process_document(document.id, db))

    for document in documents:
        if "Tesseract" in (document.processing_error or ""):
            return NOT_RUN, "", "Scanned page not read: Tesseract OCR is not installed on this machine."

    required = case["requiredDocumentType"]
    if required:
        ValidationEngine.validate_application(application.id, db)
        db.refresh(application)
        for finding in application.findings:
            if finding.finding_code == "DOC_MISSING" and f"'{required}'" in finding.evidence_reference:
                return "MISSING", "", finding.explanation
        return NO_VERDICT, "", f"The checklist for this application type does not require '{required}'."

    for document in documents:
        if document.processing_status != DocumentProcessingStatus.COMPLETED:
            return "NEEDS_REVIEW", "", document.processing_error or "Document needs a person to read it."

    for row in run_cross_doc_checks(application.id, db):
        if row["fieldName"] == case["checkedBy"]:
            values = " | ".join(entry["extractedValue"] for entry in row["entries"])
            status = row["statusText"]
            if "UNABLE TO COMPARE" in status:
                return "NEEDS_REVIEW", values, row["humanReviewRecommendation"]
            verdict = next(label for label in ("MISMATCH", "MISSING", "MATCH") if label in status)
            return verdict, values, row["humanReviewRecommendation"]
    return NO_VERDICT, "", "The pipeline has no check for this field."


def _ratio(part: int, whole: int) -> float:
    return round(part / whole, 3) if whole else 0.0


def _f1(precision: float, recall: float) -> float:
    return round(2 * precision * recall / (precision + recall), 3) if precision + recall else 0.0


def run_benchmark_evaluation() -> dict[str, Any]:
    """Run every case through the pipeline and score the answers it gives."""
    global _cached_results
    started = time.perf_counter()

    # A throwaway database and folder, so a run never touches real applications
    engine = create_engine("sqlite://", poolclass=StaticPool, connect_args={"check_same_thread": False})
    Base.metadata.create_all(engine)
    cases = []
    with tempfile.TemporaryDirectory() as folder, sessionmaker(bind=engine)() as db:
        storage = FileStorageService(folder)
        for case in BENCHMARK_CASES:
            predicted, values, reason = _run_pipeline(case, db, storage)
            expected = case["expectedVerdict"]
            status = NOT_RUN if predicted == NOT_RUN else "PASS" if predicted == expected else "FAIL"
            cases.append({
                "id": case["id"],
                "category": case["category"],
                "documentName": " + ".join(source["name"] for source in case["documents"]),
                "field": case["field"],
                "groundTruth": case["groundTruth"],
                "extractedValue": values or "(nothing read for this field)",
                "expectedVerdict": expected,
                "predictedVerdict": predicted,
                "verdict": predicted,
                "status": status,
                "ruleCitation": case["ruleCitation"],
                "explanation": reason,
            })
    engine.dispose()

    scored = [case for case in cases if case["status"] != NOT_RUN]
    passed = sum(case["status"] == "PASS" for case in scored)
    columns = [*LABELS, NO_VERDICT]
    matrix = [[0] * len(columns) for _ in columns]
    cell_cases: dict[str, list[str]] = {}
    for case in scored:
        expected, predicted = case["expectedVerdict"], case["predictedVerdict"]
        matrix[columns.index(expected)][columns.index(predicted)] += 1
        cell_cases.setdefault(f"{expected}_{predicted}", []).append(case["id"])

    class_metrics = {}
    for i, label in enumerate(LABELS):
        tp, support, flagged = matrix[i][i], sum(matrix[i]), sum(row[i] for row in matrix)
        precision, recall = _ratio(tp, flagged), _ratio(tp, support)
        class_metrics[label] = {
            "tp": tp, "fp": flagged - tp, "fn": support - tp,
            "precision": precision, "recall": recall, "f1": _f1(precision, recall), "support": support,
        }

    # "Is anything wrong at all?": every verdict except MATCH raises a flag. No verdict means no flag.
    def flags(verdict: str) -> bool:
        return verdict in LABELS and verdict != "MATCH"

    true_flags = sum(flags(c["expectedVerdict"]) and flags(c["predictedVerdict"]) for c in scored)
    false_flags = sum(not flags(c["expectedVerdict"]) and flags(c["predictedVerdict"]) for c in scored)
    missed = sum(flags(c["expectedVerdict"]) and not flags(c["predictedVerdict"]) for c in scored)
    flag_precision, flag_recall = _ratio(true_flags, true_flags + false_flags), _ratio(true_flags, true_flags + missed)

    scenarios = []
    for category in dict.fromkeys(case["category"] for case in cases):
        rows = [case for case in scored if case["category"] == category]
        correct = sum(case["status"] == "PASS" for case in rows)
        scenarios.append({
            "category": category,
            "testCount": len(rows),
            "correctCount": correct,
            "notRunCount": sum(c["category"] == category for c in cases) - len(rows),
            "accuracy": round(100 * correct / len(rows), 1) if rows else 0.0,
        })

    def average(metric: str) -> float:
        return round(sum(values[metric] for values in class_metrics.values()) / len(LABELS), 3)

    _cached_results = {
        "summary": {
            "overallAccuracy": round(100 * passed / len(scored), 1) if scored else 0.0,
            "f1Score": average("f1"),
            "precision": average("precision"),
            "recall": average("recall"),
            "totalTestCases": len(cases),
            "scoredCases": len(scored),
            "passedCases": passed,
            "failedCases": len(scored) - passed,
            "notRunCases": len(cases) - len(scored),
            "discrepanciesFlagged": true_flags,
            "falsePositives": false_flags,
            "falseNegatives": missed,
            "discrepancyPrecision": flag_precision,
            "discrepancyRecall": flag_recall,
            "discrepancyF1": _f1(flag_precision, flag_recall),
            "executionTimeMs": round((time.perf_counter() - started) * 1000, 2),
            "benchmarkDataset": "VerifyAI 24-case benchmark (synthetic documents)",
            "lastRunTimestamp": datetime.now(timezone.utc).isoformat(),
        },
        "confusionMatrix": {
            "labels": columns,
            "matrix": matrix,
            "classMetrics": class_metrics,
            "cellCases": cell_cases,
        },
        "scenarioBreakdown": scenarios,
        "cases": cases,
    }
    return _cached_results


def get_latest_evaluation_results() -> dict[str, Any]:
    return _cached_results or run_benchmark_evaluation()
