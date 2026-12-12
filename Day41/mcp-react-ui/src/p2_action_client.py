
# src/p2_action_client.py

import json
import sys
import uuid

from pathlib import Path
from typing import Any

from mcp import Client, StdioServerParameters

from src.secret_sanitizer import redact_secrets
from src.security import (
    validate_action,
    validate_document_names
)
from src.p2_observability import trace_step

ALLOWED_WRITE_TOOLS = {
    "place_hold",
    "request_documents",
    "close_exception"
}


class MCPActionClient:
    """
    MCP client for the Day 31 write-action server.

    This class does not decide whether an action is allowed.
    It only discovers and invokes the existing MCP tools.
    """

    def __init__(
        self,
        server_module: str = (
            "src.biology_exception_actions_mcp"
        ),
    ):

        self.server_module = server_module

        self.project_root = (
            Path(__file__).resolve().parents[1]
        )

    def _server_parameters(self):

        return StdioServerParameters(
            command=sys.executable,

            args=[
                "-m",
                self.server_module,
            ],

            cwd=str(self.project_root),
        )

    @staticmethod
    def validate_write_tool(tool_name: str) -> None:
        if tool_name not in ALLOWED_WRITE_TOOLS:
            raise PermissionError(
                f"Write tool '{tool_name}' is not allowed."
            )

    async def discover_tools(self) -> list:

        async with Client(
            self._server_parameters()
        ) as client:

            result = await client.list_tools()

            tools = getattr(
                result,
                "tools",
                result,
            )

            print("\nAvailable write MCP tools:")

            for tool in tools:
                print(
                    f"- {tool.name}: {tool.description}"
                )

            return tools

    async def call_tool(
        self,
        tool_name: str,
        arguments: dict[str, Any],
    ) -> dict:
        """
        Discover and invoke a tool through the Day 31 server.
        """

        validate_write_tool(tool_name)

        validate_action(tool_name)

        if tool_name == "request_documents":
            validate_document_names(
                arguments.get("documents", [])
            )

        async with Client(
            self._server_parameters()
        ) as client:

            result = await client.list_tools()

            tools = getattr(
                result,
                "tools",
                result,
            )

            available_tools = {
                tool.name: tool
                for tool in tools
            }

            if tool_name not in available_tools:

                raise ValueError(
                    f"MCP tool '{tool_name}' was not found. "
                    f"Available tools: {list(available_tools)}"
                )

            print(
                f"\nCalling MCP tool: {tool_name}"
            )

            print(
                "Arguments:",
                json.dumps(
                    redact_secrets(arguments),
                    indent=2,
                ),
            )

            result = await client.call_tool(
                tool_name,
                arguments,
            )

            if getattr(result, "is_error", False):

                raise RuntimeError(
                    f"MCP tool execution failed: {result}"
                )

            return self._normalize_result(result)

    @staticmethod
    def _normalize_result(result: Any) -> dict:
        """
        Convert MCP results into a JSON-friendly dictionary.
        """

        structured = getattr(
            result,
            "structured_content",
            None,
        )

        if structured is not None:

            if isinstance(structured, dict):
                return structured

            return {
                "result": structured
            }

        text_parts = []

        for item in getattr(result, "content", []):

            item_text = getattr(
                item,
                "text",
                None,
            )

            if item_text:
                text_parts.append(item_text)

        combined_text = "\n".join(text_parts)

        if combined_text:

            try:
                parsed = json.loads(combined_text)

                if isinstance(parsed, dict):
                    return parsed

                return {
                    "result": parsed
                }

            except json.JSONDecodeError:
                return {
                    "message": combined_text
                }

        return {
            "message": "MCP tool completed.",
        }


# ==========================================================
# IDEMPOTENCY KEY GENERATION
# ==========================================================

def build_action_arguments(
    exception_id: str,
    proposal: dict,
    thread_id: str,
    dry_run: bool,
) -> dict:
    """
    Build arguments for the Day 31 write-action MCP tools.

    The same logical action receives the same idempotency key
    across preview and actual execution.
    """

    action = proposal["action"]

    reason = proposal["reason"]

    document_names = proposal.get("document_names") or proposal.get(
        "requested_documents",
        [],
    )

    # Deterministic key: retries of the same action use
    # the same idempotency key.
    key_material = json.dumps(
        {
            "thread_id": thread_id,
            "exception_id": str(exception_id),
            "action": action,
            "reason": reason,
            "document_names": document_names,
        },
        sort_keys=True,
    )

    idempotency_key = str(
        uuid.uuid5(
            uuid.NAMESPACE_URL,
            key_material,
        )
    )

    arguments = {
        "exception_id": str(exception_id),
        "idempotency_key": idempotency_key,
        "dry_run": dry_run,
    }

    if action == "place_hold":
        arguments["reason"] = reason
    elif action == "request_documents":
        arguments["documents"] = document_names
        arguments["reason"] = reason
    elif action == "close_exception":
        arguments["resolution_note"] = reason

    return arguments

async def audited_mcp_call(
    client,
    tool_name: str,
    arguments: dict,
):
    safe_input = {
        "tool_name": tool_name,
        "exception_id": arguments.get("exception_id"),
        "dry_run": arguments.get("dry_run"),
    }

    with trace_step(
        name=f"mcp-{tool_name}",
        input_data=safe_input,
    ) as observation:

        try:
            result = await client.call_tool(
                tool_name,
                arguments,
            )

            observation.update(
                output={
                    "tool_name": tool_name,
                    "status": "success",
                }
            )

            return result

        except Exception as exc:
            observation.update(
                level="ERROR",
                status_message=type(exc).__name__,
            )
            raise
