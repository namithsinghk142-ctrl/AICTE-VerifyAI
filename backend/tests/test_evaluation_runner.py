"""The benchmark must measure the real pipeline, never repeat stored answers."""

from __future__ import annotations

from collections import Counter

import pytest

from app.services import evaluation_runner
from app.services.evaluation_runner import BENCHMARK_CASES, LABELS, run_benchmark_evaluation


@pytest.fixture(scope="module")
def results() -> dict:
    return run_benchmark_evaluation()


def test_24_cases_hold_inputs_and_expected_answers_only() -> None:
    assert len(BENCHMARK_CASES) == 24
    assert set(Counter(case["category"] for case in BENCHMARK_CASES).values()) == {6}
    for case in BENCHMARK_CASES:
        assert case["expectedVerdict"] in LABELS
        assert case["documents"]
        assert not {"predictedVerdict", "extractedValue", "confidenceScore"} & set(case)


def test_score_is_counted_from_the_cases(results: dict) -> None:
    summary, cases = results["summary"], results["cases"]
    scored = [case for case in cases if case["status"] != "NOT_RUN"]
    correct = sum(case["predictedVerdict"] == case["expectedVerdict"] for case in scored)
    assert summary["passedCases"] == correct
    assert summary["scoredCases"] + summary["notRunCases"] == 24
    assert summary["overallAccuracy"] == round(100 * correct / len(scored), 1)
    assert sum(map(sum, results["confusionMatrix"]["matrix"])) == len(scored)


def test_land_units_are_really_compared(results: dict) -> None:
    by_id = {case["id"]: case for case in results["cases"]}
    for number in range(1, 5):
        assert by_id[f"tc-unit-0{number}"]["predictedVerdict"] == "MATCH"
    assert by_id["tc-unit-05"]["predictedVerdict"] == "MISMATCH"
    assert "10,000 sq. metres" in by_id["tc-unit-03"]["extractedValue"]


def test_breaking_the_pipeline_lowers_the_score(results: dict, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(evaluation_runner, "run_cross_doc_checks", lambda *_: [])
    broken = run_benchmark_evaluation()
    assert broken["summary"]["passedCases"] < results["summary"]["passedCases"]
    monkeypatch.undo()
    run_benchmark_evaluation()  # leave a genuine result in the cache
