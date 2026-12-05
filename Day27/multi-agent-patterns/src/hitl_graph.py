
from typing import TypedDict, Any

from langgraph.graph import StateGraph, START, END
from langgraph.types import interrupt

from src.agent_tools import calculate_gc_content


class HITLState(TypedDict, total=False):
    sequence: str
    proposed_action: dict[str, Any]
    decision: dict[str, Any]
    approved_parameters: dict[str, Any]
    status: str
    execution_result: Any


# --------------------------------------------------
# Node 1: Prepare the action
# --------------------------------------------------

def prepare_action(state: HITLState):
    sequence = state["sequence"]

    proposed_action = {
        "action": "calculate_gc_content",
        "parameters": {
            "sequence": sequence
        },
        "description": (
            "Calculate the GC content of the supplied DNA sequence."
        )
    }

    print("\nPreparing action for human review...")

    return {
        "proposed_action": proposed_action,
        "status": "awaiting_approval"
    }


# --------------------------------------------------
# Node 2: Human review / interrupt
# --------------------------------------------------

def human_review(state: HITLState):

    proposed_action = state["proposed_action"]

    # IMPORTANT:
    # Keep interrupt before any side effects.
    # This node restarts from the beginning on resume.

    human_decision = interrupt({
        "message": "Human approval required before execution.",
        "proposed_action": proposed_action,
        "allowed_decisions": [
            "approve",
            "reject",
            "edit"
        ]
    })

    decision_type = human_decision.get("decision")

    if decision_type not in {"approve", "reject", "edit"}:
        raise ValueError("Invalid human decision.")

    if decision_type == "reject":
        return {
            "decision": human_decision,
            "status": "rejected"
        }

    if decision_type == "approve":
        approved_parameters = proposed_action["parameters"]

    else:
        # The human has supplied edited parameters.
        edited_parameters = human_decision.get(
            "edited_parameters", {}
        )

        new_sequence = edited_parameters.get("sequence")

        if not isinstance(new_sequence, str):
            raise ValueError("Edited sequence must be a string.")

        new_sequence = new_sequence.upper()

        if not new_sequence:
            raise ValueError("Edited sequence cannot be empty.")

        if any(base not in "ACGT" for base in new_sequence):
            raise ValueError(
                "Sequence must contain only A, C, G and T."
            )

        approved_parameters = {
            "sequence": new_sequence
        }

    return {
        "decision": human_decision,
        "approved_parameters": approved_parameters,
        "status": "approved"
    }


# --------------------------------------------------
# Node 3: Route based on human decision
# --------------------------------------------------

def route_after_review(state: HITLState):

    if state["status"] == "rejected":
        return "reject"

    return "execute"


# --------------------------------------------------
# Node 4: Execute approved action
# --------------------------------------------------

def execute_action(state: HITLState):

    parameters = state["approved_parameters"]

    # Reuse the Day 23 tool instead of implementing
    # GC-content calculation again.
    result = calculate_gc_content.invoke(parameters)

    print("\nExecuting approved action...")

    return {
        "execution_result": result,
        "status": "completed"
    }


# --------------------------------------------------
# Node 5: Rejection handler
# --------------------------------------------------

def reject_action(state: HITLState):

    print("\nAction rejected. Nothing was executed.")

    return {
        "status": "rejected",
        "execution_result": "Action cancelled by human."
    }


# --------------------------------------------------
# Build the graph
# --------------------------------------------------

def build_hitl_graph(checkpointer):

    builder = StateGraph(HITLState)

    builder.add_node("prepare_action", prepare_action)
    builder.add_node("human_review", human_review)
    builder.add_node("execute_action", execute_action)
    builder.add_node("reject_action", reject_action)

    builder.add_edge(START, "prepare_action")
    builder.add_edge("prepare_action", "human_review")

    builder.add_conditional_edges(
        "human_review",
        route_after_review,
        {
            "execute": "execute_action",
            "reject": "reject_action"
        }
    )

    builder.add_edge("execute_action", END)
    builder.add_edge("reject_action", END)

    return builder.compile(checkpointer=checkpointer)
