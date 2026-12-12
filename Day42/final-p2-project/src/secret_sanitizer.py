
import re
from typing import Any


SENSITIVE_FIELD_PATTERN = re.compile(
    r"(?i)(?:^|[_-])(?:api[_-]?key|password|passwd|secret|"
    r"access[_-]?token|refresh[_-]?token|authorization|"
    r"database[_-]?url|connection[_-]?string)(?:$|[_-])"
)


SECRET_PATTERNS = [
    # API key-like values
    (
        r"(?i)(api[_-]?key\s*[:=]\s*)"
        r"[^\s,;]+",
        r"\1[REDACTED]"
    ),

    # Passwords
    (
        r"(?i)(password\s*[:=]\s*)"
        r"[^\s,;]+",
        r"\1[REDACTED]"
    ),

    # Bearer tokens
    (
        r"(?i)(bearer\s+)"
        r"[A-Za-z0-9._~+/=-]+",
        r"\1[REDACTED]"
    ),

    # PostgreSQL connection strings
    (
        r"(?i)(postgres(?:ql)?://[^:\s]+:)"
        r"([^@\s]+)(@)",
        r"\1[REDACTED]\3"
    ),

    # Common Google API key format
    (
        r"\bAIza[0-9A-Za-z_-]{20,}\b",
        "[REDACTED_API_KEY]"
    )
]


def redact_secrets(value: Any) -> Any:
    """
    Redact common secret patterns from text and structured values.

    This is a defensive logging helper, not a complete
    secret detection system.
    """

    if isinstance(value, dict):
        return {
            key: (
                "[REDACTED]"
                if isinstance(key, str)
                and SENSITIVE_FIELD_PATTERN.search(key)
                else redact_secrets(item)
            )
            for key, item in value.items()
        }

    if isinstance(value, list):
        return [redact_secrets(item) for item in value]

    if not isinstance(value, str):
        return value

    sanitized = value

    for pattern, replacement in SECRET_PATTERNS:
        sanitized = re.sub(
            pattern,
            replacement,
            sanitized
        )

    return sanitized
