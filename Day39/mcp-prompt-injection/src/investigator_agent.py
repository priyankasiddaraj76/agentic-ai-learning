
# src/investigator_agent.py

import os

from dotenv import load_dotenv

from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.messages import HumanMessage, SystemMessage

from langgraph.graph import StateGraph, START, MessagesState
from langgraph.prebuilt import ToolNode, tools_condition

from src.policy_lookup import create_policy_lookup_tool


load_dotenv()


class InvestigatorAgent:
    """
    Investigates computational-biology exceptions using
    P1 reference retrieval and citation-backed evidence.
    """

    def __init__(
        self,
        model_name: str | None = None,
    ):

        self.model_name = (
            model_name
            or os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite")
        )

        self.model = ChatGoogleGenerativeAI(
            model=self.model_name,
            temperature=0,
        )

        # Create the P1 lookup tool.
        self.policy_tool = create_policy_lookup_tool()

        self.tools = [
            self.policy_tool,
        ]

        self.graph = None

    def build_graph(self):

        model_with_tools = self.model.bind_tools(
            self.tools
        )

        async def investigator_node(state: MessagesState):

            response = await model_with_tools.ainvoke(
                state["messages"]
            )

            return {
                "messages": [response]
            }

        builder = StateGraph(MessagesState)

        builder.add_node(
            "investigator",
            investigator_node,
        )

        builder.add_node(
            "tools",
            ToolNode(self.tools),
        )

        builder.add_edge(
            START,
            "investigator",
        )

        builder.add_conditional_edges(
            "investigator",
            tools_condition,
        )

        builder.add_edge(
            "tools",
            "investigator",
        )

        self.graph = builder.compile()

        return self.graph

    async def investigate(
        self,
        exception_id: str,
        exception_type: str,
        observations: str,
    ):
        """
        Investigate an exception and retrieve supporting evidence.
        """

        if self.graph is None:
            self.build_graph()

        system_prompt = """
You are the Investigator agent in a computational-biology
exception-handling workflow.

Your responsibilities:

1. Examine the exception details.
2. Identify what evidence is needed to investigate it.
3. Use the lookup_policy tool to retrieve relevant P1 documents.
4. Base conclusions on the retrieved evidence.
5. Cite supporting sources using the exact source, page,
   and chunk_id returned by the tool.
6. Clearly distinguish documented facts from your own
   interpretation.
7. If no relevant evidence is found, say that the available
   P1 corpus does not establish the answer.
8. Never invent policy requirements, thresholds, page numbers,
   source names, or chunk IDs.
9. Do not modify database records or resolve the exception.

Return your findings in this structure:

EXCEPTION
- Exception ID:
- Exception type:

INVESTIGATION FINDINGS
- Observed issue:
- Relevant evidence:
- Possible explanation:

P1 REFERENCES
- Claim:
- Source:
- Page:
- Chunk ID:

RECOMMENDATION
- Suggested next investigation step:
- Evidence limitations:
"""

        user_prompt = f"""
Investigate this computational-biology exception.

Exception ID: {exception_id}

Exception type: {exception_type}

Observations:
{observations}

Retrieve relevant P1 evidence before preparing your findings.
"""

        result = await self.graph.ainvoke(
            {
                "messages": [
                    SystemMessage(content=system_prompt),
                    HumanMessage(content=user_prompt),
                ]
            }
        )

        return result

    async def investigate_and_print(
        self,
        exception_id: str,
        exception_type: str,
        observations: str,
    ):

        result = await self.investigate(
            exception_id=exception_id,
            exception_type=exception_type,
            observations=observations,
        )

        final_message = result["messages"][-1]

        print("\n========== INVESTIGATION REPORT ==========\n")
        print(final_message.content)

        return result
