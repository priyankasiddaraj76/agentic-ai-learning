
import asyncio
import sys

from mcp import Client, StdioServerParameters


async def main():

    server_params = StdioServerParameters(
        command=sys.executable,
        args=[
            "-m",
            "src.biology_exceptions_mcp"
        ],
    )

    async with Client(server_params) as client:

        print("Connected to PostgreSQL MCP server")

        # 1. Discover tools
        tools_result = await client.list_tools()

        print("\nAvailable MCP tools:")

        for tool in tools_result.tools:
            print(f"- {tool.name}: {tool.description}")

        # 2. Retrieve one exception
        # Replace this with an ID that exists in your table.
        exception_result = await client.call_tool(
            "get_exception",
            {"exception_id": "1"}
        )

        print("\nGet exception result:")

        for item in exception_result.content:
            if hasattr(item, "text"):
                print(item.text)

        # 3. Search exception records
        search_result = await client.call_tool(
            "search_transactions",
            {
                "status": "OPEN",
                "limit": 5
            }
        )

        print("\nSearch result:")

        for item in search_result.content:
            if hasattr(item, "text"):
                print(item.text)


if __name__ == "__main__":
    asyncio.run(main())
