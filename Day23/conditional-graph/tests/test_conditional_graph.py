
from src.graph import route_after_evidence


def test_sufficient_evidence_routes_to_generate():
    state = {
        "evidence_sufficient": True
    }

    assert route_after_evidence(state) == "generate"


def test_insufficient_evidence_routes_to_abstain():
    state = {
        "evidence_sufficient": False
    }

    assert route_after_evidence(state) == "abstain"
