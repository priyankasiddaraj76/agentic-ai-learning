
from src.secret_sanitizer import redact_secrets


def test_redacts_password():
    text = "password=super-secret-value"

    result = redact_secrets(text)

    assert "super-secret-value" not in result
    assert "[REDACTED]" in result


def test_redacts_api_key():
    text = "api_key=abc123secret"

    result = redact_secrets(text)

    assert "abc123secret" not in result


def test_redacts_bearer_token():
    text = "Authorization: Bearer abc.def.ghi"

    result = redact_secrets(text)

    assert "abc.def.ghi" not in result


def test_redacts_database_password():
    text = "postgresql://appuser:mysecret@localhost:5432/vectordb"

    result = redact_secrets(text)

    assert "mysecret" not in result


def test_preserves_normal_text():
    text = "Sample S231 failed the quality check."

    result = redact_secrets(text)

    assert result == text


def test_redacts_sensitive_fields_in_nested_audit_data():
    data = {
        "api_key": "test-key-value",
        "nested": {
            "password": "test-password",
            "idempotency_key": "keep-this-key",
        },
        "message": "Authorization: Bearer token-value",
    }

    result = redact_secrets(data)

    assert result["api_key"] == "[REDACTED]"
    assert result["nested"]["password"] == "[REDACTED]"
    assert result["nested"]["idempotency_key"] == "keep-this-key"
    assert "token-value" not in result["message"]
