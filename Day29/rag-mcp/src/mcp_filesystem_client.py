
import asyncio
from pathlib import Path

from mcp import Client, StdioServerParameters


# -------------------------------------------------
# PROJECT PATHS
# -------------------------------------------------

PROJECT_ROOT = Path(__file__).resolve().parents[1]

DEMO_DIR = PROJECT_ROOT / "data" / "mcp_demo"
DEMO_FILE = DEMO_DIR / "biology_notes.txt"


# -------------------------------------------------
# MCP CLIENT
# -------------------------------------------------

async def main():

    if not DEMO_FILE.exists():
        raise FileNotFoundError(
            f"Demo file not found: {DEMO_FILE}"
        )

    # Configure the existing filesystem MCP server.
    # Windows uses cmd /c to launch npx.
    server_params = StdioServerParameters(
        command="cmd",
        args=[
            "/c",
            "npx",
            "-y",
            "@modelcontextprotocol/server-filesystem",
            "--read-only",
            str(DEMO_DIR),
        ],
    )

    print("Starting MCP client...")

    # Client starts the MCP server as a child process.
    async with Client(server_params) as client:

        print("\nConnected to MCP server.")

        # -----------------------------------------
        # 1. SERVER INFORMATION
        # -----------------------------------------

        print("\n========== SERVER INFORMATION ==========")

        if client.server_info:
            print("Server name:", client.server_info.name)
            print("Server version:", client.server_info.version)

        print("Protocol version:", client.protocol_version)

        # -----------------------------------------
        # 2. DISCOVER TOOLS
        # -----------------------------------------

        print("\n========== AVAILABLE TOOLS ==========")

        tools_result = await client.list_tools()

        for tool in tools_result.tools:
            print(f"\nTool: {tool.name}")
            print("Description:", tool.description)

        # -----------------------------------------
        # 3. CALL list_directory TOOL
        # -----------------------------------------

        print("\n========== LIST DIRECTORY ==========")

        directory_result = await client.call_tool(
            "list_directory",
            {
                "path": str(DEMO_DIR)
            },
        )

        if directory_result.is_error:
            print("Directory listing failed:", directory_result.content)
        else:
            for item in directory_result.content:
                if hasattr(item, "text"):
                    print(item.text)

        # -----------------------------------------
        # 4. CALL read_text_file TOOL
        # -----------------------------------------

        print("\n========== READ FILE USING TOOL ==========")

        file_result = await client.call_tool(
            "read_text_file",
            {
                "path": str(DEMO_FILE)
            },
        )

        if file_result.is_error:
            print("File read failed:", file_result.content)
        else:
            for item in file_result.content:
                if hasattr(item, "text"):
                    print(item.text)

        # -----------------------------------------
        # 5. READ THE SAME FILE AS A RESOURCE
        # -----------------------------------------

        print("\n========== READ FILE AS RESOURCE ==========")

        resource_uri = DEMO_FILE.as_uri()

        resource_result = await client.read_resource(resource_uri)

        for item in resource_result.contents:
            if hasattr(item, "text"):
                print("Resource URI:", item.uri)
                print(item.text)

        # -----------------------------------------
        # 6. CHECK PROMPTS
        # -----------------------------------------

        print("\n========== AVAILABLE PROMPTS ==========")

        prompts_result = await client.list_prompts()

        if prompts_result.prompts:
            for prompt in prompts_result.prompts:
                print(prompt.name)
        else:
            print("This filesystem server exposes no prompts.")

    # Exiting async which closes the connection
    # and shuts down the child server process.
    print("\nMCP client disconnected.")


if __name__ == "__main__":
    asyncio.run(main())
