
# src/mcp_langgraph_agent.py

import os
from pathlib import Path
from typing import Any

from dotenv import load_dotenv

from langchain.mcp import MCPAdapter
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.messages import HumanMessage, SystemMessage

from langgraph.graph import StateGraph, START, MessagesState
from langgraph.prebuilt import ToolNode, tools_condition

load_dotenv()

class BiologyMCPAgent:
    """
    Connects a LangGraph agent to the computational-biology
    PostgreSQL MCP server.
    """

    def __init__(
        self,
        model_name: str | None = None,
        server_path: Path | None = None,
    ):
        self.model_name = (
            model_name
            or os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite")
        )

        # Resolve the MCP server script relative to this file.
        self.server_path = (
            server_path
            or Path(__file__).resolve().parent
            / "biology_exceptions_mcp.py"
        )

        if not self.server_path.exists():
            raise FileNotFoundError(
                f"MCP server not found: {self.server_path}"
            )

        self.model = ChatGoogleGenerativeAI(
            model=self.model_name,
            temperature=0,
        )

        self.tools = []
        self.graph = None

    async def discover_tools(self, adapter: MCPAdapter):
        """
        Ask the MCP server which tools it exposes.
        Convert the discovered MCP tools into LangChain tools.
        """

        self.tools = await adapter.list_tools()

        if not self.tools:
            raise RuntimeError(
                "No tools were discovered from the MCP server."
            )

        print("\nDiscovered MCP tools:")

        for tool in self.tools:
            print(f"\nTool name: {tool.name}")
            print(f"Description: {tool.description}")
            print(f"Arguments: {tool.args}")

        return self.tools

    def build_graph(self):
        """
        Build a LangGraph agent with:
            agent -> tools -> agent
        """

        if not self.tools:
            raise RuntimeError(
                "Discover MCP tools before building the graph."
            )

        model_with_tools = self.model.bind_tools(self.tools)

        async def call_model(state: MessagesState):
            """
            Ask Gemini whether it can answer directly or
            needs to invoke one of the MCP tools.
            """

            response = await model_with_tools.ainvoke(
                state["messages"]
            )

            return {
                "messages": [response]
            }

        builder = StateGraph(MessagesState)

        # LLM decision node
        builder.add_node("agent", call_model)

        # MCP tool execution node
        builder.add_node(
            "tools",
            ToolNode(self.tools),
        )

        # Start with the LLM
        builder.add_edge(START, "agent")

        # If the LLM requests a tool, execute it.
        # Otherwise, finish the graph.
        builder.add_conditional_edges(
            "agent",
            tools_condition,
        )

        # Return tool results to the LLM.
        builder.add_edge("tools", "agent")

        self.graph = builder.compile()

        return self.graph

    async def call_tool_directly(
        self,
        tool_name: str,
        arguments: dict[str, Any],
    ):
        """
        Invoke a discovered MCP tool without using Gemini.

        This helps verify that MCP discovery and execution
        work independently of the LLM.
        """

        tool = next(
            (
                item
                for item in self.tools
                if item.name == tool_name
            ),
            None,
        )

        if tool is None:
            raise ValueError(
                f"Tool '{tool_name}' was not discovered."
            )

        print(f"\nDirectly calling MCP tool: {tool_name}")
        print(f"Arguments: {arguments}")

        result = await tool.ainvoke(arguments)

        print("\nDirect MCP tool result:")
        print(result)

        return result

    async def run_agent(
        self,
        question: str,
    ):
        """
        Send a user question through the LangGraph agent.
        """

        if self.graph is None:
            raise RuntimeError(
                "Build the graph before running the agent."
            )

        messages = [
            SystemMessage(
                content=(
                    "You are a computational biology exception "
                    "assistant. Use the available read-only MCP "
                    "tools to retrieve exception records when "
                    "the question requires database information. "
                    "Do not invent exception IDs or database "
                    "results. Clearly state when no matching "
                    "records are found. You cannot modify data."
                )
            ),
            HumanMessage(content=question),
        ]

        result = await self.graph.ainvoke(
            {"messages": messages}
        )

        return result

    async def run_demo(
        self,
        question: str,
        direct_tool_name: str = "search_transactions",
        direct_tool_arguments: dict[str, Any] | None = None,
    ):
        """
        Run the complete end-to-end demonstration:

        1. Connect to the MCP server.
        2. Discover tools.
        3. Call an MCP tool directly.
        4. Build the LangGraph agent.
        5. Ask Gemini to use the MCP tools.
        """

        async with MCPAdapter(self.server_path) as adapter:

            # Step 1: Discover tools
            await self.discover_tools(adapter)

            # Step 2: Test direct MCP invocation
            if direct_tool_arguments is not None:
                await self.call_tool_directly(
                    direct_tool_name,
                    direct_tool_arguments,
                )

            # Step 3: Build LangGraph
            self.build_graph()

            # Step 4: Run the agent
            print("\nRunning LangGraph agent...")

            result = await self.run_agent(question)

            print("\nFinal agent response:")

            final_message = result["messages"][-1]
            print(final_message.content)

            return result