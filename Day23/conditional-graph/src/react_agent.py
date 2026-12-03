
import os

from dotenv import load_dotenv

from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.messages import SystemMessage

from langgraph.graph import (
    StateGraph,
    MessagesState,
    START,
    END,
)

from langgraph.prebuilt import ToolNode, tools_condition

from src.agent_tools import BIOLOGY_TOOLS


load_dotenv()


# 1. Initialize Gemini
llm = ChatGoogleGenerativeAI(
    model=os.getenv(
        "LLM_MODEL",
        "gemini-3.5-flash-lite"
    ),
    google_api_key=os.getenv("GEMINI_API_KEY"),
    temperature=0,
)


# 2. Bind tools to the model
llm_with_tools = llm.bind_tools(BIOLOGY_TOOLS)


# 3. Define agent node
def agent_node(state: MessagesState) -> dict:
    """
    Ask Gemini to respond or request a tool.
    """

    system_message = SystemMessage(
        content=(
            "You are a computational biology assistant. "
            "Answer questions about DNA sequences and basic "
            "computational biology. "
            "Use the available tools when calculations or "
            "sequence transformations are needed. "
            "Do not invent tool results. "
            "Explain the result clearly."
        )
    )

    response = llm_with_tools.invoke(
        [system_message] + state["messages"]
    )

    return {
        "messages": [response]
    }


# 4. Build graph
def build_agent():

    builder = StateGraph(MessagesState)

    builder.add_node("agent", agent_node)

    builder.add_node(
        "tools",
        ToolNode(
            BIOLOGY_TOOLS,
            handle_tool_errors=True,
        ),
    )

    # Start with the LLM
    builder.add_edge(START, "agent")

    # If the LLM requests a tool, execute it.
    # Otherwise, finish.
    builder.add_conditional_edges(
        "agent",
        tools_condition,
    )

    # Return tool results to the LLM
    builder.add_edge("tools", "agent")

    return builder.compile()


react_agent = build_agent()


if __name__ == "__main__":

    result = react_agent.invoke({
        "messages": [
            {
                "role": "user",
                "content": (
                    "Calculate the GC content of "
                    "ATGCGCGTTA"
                ),
            }
        ]
    })

    print("\n========== AGENT RESPONSE ==========")

    for message in result["messages"]:
        message.pretty_print()
