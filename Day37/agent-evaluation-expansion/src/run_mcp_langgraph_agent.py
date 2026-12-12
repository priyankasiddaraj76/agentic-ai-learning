
# src/run_mcp_langgraph_agent.py

import asyncio

from src.mcp_langgraph_agent import BiologyMCPAgent

async def main():

    agent = BiologyMCPAgent()

    # Question for the LangGraph agent
    question = (
        "Find computational biology exceptions related "
        "to low read quality. Retrieve up to 5 matching "
        "records and summarize their exception IDs, "
        "statuses, and severity."
    )

    # Direct MCP tool test.
    #
    # These arguments assume the Day 30 tool accepts
    # query and limit, as described in this lesson.
    direct_arguments = {
        "query": "LOW_READ_QUALITY",
        "limit": 5,
    }

    await agent.run_demo(
        question=question,
        direct_tool_name="search_transactions",
        direct_tool_arguments=direct_arguments,
    )

if __name__ == "__main__":
    asyncio.run(main())