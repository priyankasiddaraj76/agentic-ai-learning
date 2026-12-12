import pytest
from pydantic import ValidationError

from src.p2_api import (
    StartRunRequest,
    DecisionRequest,
)


def test_start_run_request():
    request = StartRunRequest(
        exception_id="105",
        exception_type="LOW_READ_QUALITY",
        exception_status="INVESTIGATING",
        observations="Low quality score.",
    )

    assert request.exception_id == "105"


def test_decision_request_approve():
    request = DecisionRequest(
        decision="approve",
        reviewer_id="reviewer-1",
        comment="Approved.",
    )

    assert request.decision == "approve"


def test_decision_request_requires_decision():
    with pytest.raises(ValidationError):
        DecisionRequest(
            reviewer_id="reviewer-1",
        )