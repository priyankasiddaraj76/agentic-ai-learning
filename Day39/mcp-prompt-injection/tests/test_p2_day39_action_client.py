import pytest

from src.p2_action_client import (
    MCPActionClient,
    build_action_arguments,
)


def test_write_tool_allowlist_rejects_non_write_tools():
    with pytest.raises(PermissionError):
        MCPActionClient.validate_write_tool("get_exception")


def test_request_documents_arguments_match_mcp_tool_schema():
    arguments = build_action_arguments(
        exception_id="201",
        proposal={
            "action": "request_documents",
            "reason": "Required QC data is missing.",
            "requested_documents": ["qc_report.pdf"],
        },
        thread_id="day39-test",
        dry_run=True,
    )

    assert arguments["documents"] == ["qc_report.pdf"]
    assert arguments["reason"] == "Required QC data is missing."
    assert "document_names" not in arguments


def test_close_exception_arguments_match_mcp_tool_schema():
    arguments = build_action_arguments(
        exception_id="201",
        proposal={
            "action": "close_exception",
            "reason": "Verification is complete.",
        },
        thread_id="day39-test",
        dry_run=False,
    )

    assert arguments["resolution_note"] == "Verification is complete."
    assert "reason" not in arguments
