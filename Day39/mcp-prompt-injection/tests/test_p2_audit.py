
from src import p2_audit


def test_write_audit_event_executes_insert(monkeypatch):
    captured = {}
    monkeypatch.setenv("DATABASE_URL", "postgresql://test")

    class FakeCursor:
        def execute(self, query, params):
            captured["query"] = query
            captured["params"] = params

        def __enter__(self):
            return self

        def __exit__(self, *args):
            pass

    class FakeConnection:
        def cursor(self):
            return FakeCursor()

        def __enter__(self):
            return self

        def __exit__(self, *args):
            pass

    monkeypatch.setattr(
        p2_audit.psycopg,
        "connect",
        lambda url: FakeConnection(),
    )

    p2_audit.write_audit_event(
        thread_id="test-thread",
        exception_id="105",
        event_type="AGENT_DECISION",
        component="SUPERVISOR",
        actor="P2_WORKFLOW",
        action="INVESTIGATOR",
        outcome="ROUTED",
        details={
            "reason": "Evidence required",
            "api_key": "test-api-key",
            "credentials": {
                "password": "test-password",
            },
        },
    )

    assert "INSERT INTO public.p2_audit_events" in captured["query"]

    params = captured["params"]

    assert params[0] == "test-thread"
    assert params[1] == "105"
    assert params[2] == "AGENT_DECISION"
    assert params[3] == "SUPERVISOR"
    assert params[5] == "INVESTIGATOR"
    assert params[6] == "ROUTED"

    import json

    stored_details = json.loads(params[7])
    assert stored_details["api_key"] == "[REDACTED]"
    assert stored_details["credentials"]["password"] == "[REDACTED]"
