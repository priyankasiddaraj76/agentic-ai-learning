
import asyncio
import sys

from mcp import Client, StdioServerParameters


async def main():

    server_params = StdioServerParameters(
        command=sys.executable,
        args=[
            "-m",
            "src.biology_exception_actions_mcp"
        ]
    )

    async with Client(server_params) as client:

        print("Connected to Biology Exception Actions MCP")

        # Discover available tools
        tools = await client.list_tools()

        print("\nAvailable tools:")

        for tool in tools.tools:
            print("-", tool.name)

        # 1. Preview placing an exception on hold
        result = await client.call_tool(
            "place_hold",
            {
                "exception_id": "1",
                "reason": "Low read quality",
                "idempotency_key": "hold-1-001",
                "dry_run": True
            }
        )

        print("\nPlace hold preview:")
        print(result.content)

        # 2. Preview requesting documents
        result = await client.call_tool(
            "request_documents",
            {
                "exception_id": "1",
                "documents": [
                    "sample_metadata.csv",
                    "sequencing_quality_report.pdf"
                ],
                "reason": "Required metadata is missing",
                "idempotency_key": "docs-1-001",
                "dry_run": True
            }
        )

        print("\nDocument request preview:")
        print(result.content)

        # 3. Preview closing an exception
        result = await client.call_tool(
            "close_exception",
            {
                "exception_id": "1",
                "resolution_note": "QC issue resolved and verified",
                "idempotency_key": "close-1-001",
                "dry_run": True
            }
        )

        print("\nClose exception preview:")
        print(result.content)


if __name__ == "__main__":
    asyncio.run(main())
