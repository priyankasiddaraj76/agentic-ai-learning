import asyncio

from mcp import Client


async def main():

    # URL automatically selects Streamable HTTP transport.
    async with Client("http://127.0.0.1:3001/mcp") as client:

        print("Connected over Streamable HTTP")

        tools = await client.list_tools()

        for tool in tools.tools:
            print(tool.name)

        result = await client.call_tool(
            "list_allowed_directories",
            {},
        )

        print(result.content)


if __name__ == "__main__":
    asyncio.run(main())