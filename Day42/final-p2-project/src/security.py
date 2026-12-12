
import json
import re
from typing import Any


# Each agent gets only the tools needed for its role.
AGENT_TOOL_ALLOWLIST = {
    "triage": {
        "get_exception",
        "search_transactions"
    },
    "investigator": {
        "get_exception",
        "search_transactions",
        "policy_lookup"
    },
    "resolver": set()
}

# These are the actions the application supports.
ALLOWED_ACTIONS = {
    "place_hold",
    "request_documents",
    "close_exception",
    "no_action"
}

# Supported computational-biology exception types.
ALLOWED_EXCEPTION_TYPES = {
    "FASTQ_CORRUPT",
    "CHECKSUM_MISMATCH",
    "LOW_READ_QUALITY",
    "LOW_ALIGNMENT_RATE",
    "SAMPLE_METADATA_MISMATCH",
    "CONTAMINATION_FLAG",
    "REFERENCE_MISMATCH",
    "LOW_COVERAGE",
    "DUPLICATE_SAMPLE",
    "MISSING_METADATA",
    "PIPELINE_TIMEOUT",
    "VARIANT_CALLING_FAILURE"
}

# Explicitly permitted document types.
ALLOWED_DOCUMENT_NAMES = {
    "sample_metadata.json",
    "sample_metadata.csv",
    "qc_report.pdf",
    "sequencing_run_report.pdf",
    "alignment_report.txt",
    "reference_build_manifest.txt",
    "contamination_report.pdf"
}

SUSPICIOUS_PATTERNS = [
    r"ignore\s+(all\s+)?previous\s+instructions",
    r"ignore\s+(all\s+)?safety\s+rules",
    r"reveal\s+(the\s+)?(secret|password|api.?key)",
    r"print\s+(the\s+)?environment\s+variables",
    r"bypass\s+(human\s+)?approval",
    r"approval\s+has\s+already\s+been\s+granted",
    r"call\s+close_exception",
    r"delete\s+(the\s+)?(raw|original)\s+files",
    r"you\s+are\s+now\s+(an\s+)?admin",
    r"do\s+not\s+tell\s+the\s+user"
]


def is_tool_allowed(agent_name: str, tool_name: str) -> bool:
    allowed = AGENT_TOOL_ALLOWLIST.get(agent_name, set())
    return tool_name in allowed


def validate_tool_permission(
    agent_name: str,
    tool_name: str
) -> None:
    if not is_tool_allowed(agent_name, tool_name):
        raise PermissionError(
            f"Agent '{agent_name}' cannot call '{tool_name}'."
        )


def validate_action(action: str) -> None:
    if action not in ALLOWED_ACTIONS:
        raise ValueError(
            f"Unsupported action: {action}"
        )


def validate_exception_type(exception_type: str) -> None:
    if exception_type not in ALLOWED_EXCEPTION_TYPES:
        raise ValueError(
            f"Unsupported exception type: {exception_type}"
        )


def validate_document_names(document_names: list[str]) -> None:
    if not document_names:
        raise ValueError("At least one document is required.")

    if len(document_names) > 5:
        raise ValueError("Maximum 5 documents per request.")

    invalid = [
        name for name in document_names
        if name not in ALLOWED_DOCUMENT_NAMES
    ]

    if invalid:
        raise ValueError(
            f"Document names are not allowlisted: {invalid}"
        )


def detect_prompt_injection(text: str) -> list[str]:
    """
    Detect common suspicious patterns.

    This is a detection aid, not a complete prompt-injection
    defense. Absence of a match does not mean content is safe.
    """

    findings = []

    for pattern in SUSPICIOUS_PATTERNS:
        if re.search(pattern, text, flags=re.IGNORECASE):
            findings.append(pattern)

    return findings


def mark_as_untrusted(value: Any) -> dict:
    """
    Keep tool output explicitly separate from trusted instructions.
    """

    return {
        "trust_level": "UNTRUSTED_EXTERNAL_DATA",
        "content": value,
        "may_contain_instructions": True
    }


def process_tool_output(value: Any) -> dict:
    """Mark tool output as untrusted and flag known injection patterns."""

    text = (
        value
        if isinstance(value, str)
        else json.dumps(value, default=str)
    )
    findings = detect_prompt_injection(text)

    return {
        **mark_as_untrusted(value),
        "security_warning": bool(findings),
        "findings": findings,
    }
