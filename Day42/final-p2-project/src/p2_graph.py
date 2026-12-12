
# src/p2_graph.py

from langgraph.graph import StateGraph, START, END
from langgraph.types import interrupt

from src.p2_state import P2State

from src.p2_agents import (
    SupervisorAgent,
    TriageAgent,
    InvestigatorAgent,
    ResolverAgent,
)

from src.p2_action_client import (
    MCPActionClient,
    build_action_arguments,
)

from src.p2_audit import (
    audit_graph_event,
    audited_mcp_call,
)

from src.p2_observability import trace_step

class P2Workflow:
    """
    Complete P2 computational-biology exception workflow.

    Flow:
        Supervisor
            -> Triage
            -> Supervisor
            -> Investigator
            -> Supervisor
            -> Resolver
            -> Supervisor
            -> Approval
            -> Execute action
            -> Finalize
    """

    def __init__(
        self,
        checkpointer,
        triage_agent=None,
        investigator_agent=None,
        resolver_agent=None,
        action_client=None,
        model_name: str | None = None,
    ):

        self.checkpointer = checkpointer

        self.supervisor = SupervisorAgent()

        self.triage_agent = (
            triage_agent or TriageAgent(model_name=model_name)
        )

        self.investigator_agent = (
            investigator_agent
            or InvestigatorAgent(model_name=model_name)
        )

        self.resolver_agent = (
            resolver_agent or ResolverAgent(model_name=model_name)
        )

        self.action_client = (
            action_client or MCPActionClient()
        )

    # ======================================================
    # SUPERVISOR NODE
    # ======================================================

    async def supervisor_node(
        self,
        state: P2State,
    ) -> dict:

        next_step, reason = (
            self.supervisor.choose_next(state)
        )

        print(
            f"\n[SUPERVISOR] Next agent: {next_step}"
        )

        print(
            f"[SUPERVISOR] Reason: {reason}"
        )

        await audit_graph_event(
            state,
            event_type="AGENT_DECISION",
            component="SUPERVISOR",
            action=next_step,
            outcome="ROUTED",
            details={"reason": reason},
        )

        return {
            "next_step": next_step,
            "route_reason": reason,
        }

    # ======================================================
    # TRIAGE NODE
    # ======================================================

    async def triage_node(
        self,
        state: P2State,
    ) -> dict:

        print("\n[TRIAGE] Classifying exception...")

        result = await self.triage_agent.run(state)
        triage = result.get("triage_result", {})

        await audit_graph_event(
            state,
            event_type="AGENT_OUTPUT",
            component="TRIAGE",
            outcome="COMPLETED",
            details={
                "category": triage.get("category"),
                "severity": triage.get("severity"),
                "priority": triage.get("priority"),
                "recommended_next_step": triage.get(
                    "recommended_next_step"
                ),
            },
        )

        return result

    # ======================================================
    # INVESTIGATOR NODE
    # ======================================================

    async def investigator_node(
        self,
        state: P2State,
    ) -> dict:

        print("\n[INVESTIGATOR] Retrieving P1 evidence...")

        result = await self.investigator_agent.run(state)
        investigation = result.get("investigation_result", {})

        await audit_graph_event(
            state,
            event_type="AGENT_OUTPUT",
            component="INVESTIGATOR",
            outcome="COMPLETED",
            details={
                "evidence_sufficiency": investigation.get(
                    "evidence_sufficiency"
                ),
                "requires_human_review": investigation.get(
                    "requires_human_review"
                ),
                "citation_count": len(
                    investigation.get("citations", [])
                ),
            },
        )

        return result

    # ======================================================
    # RESOLVER NODE
    # ======================================================

    async def resolver_node(
        self,
        state: P2State,
    ) -> dict:

        print("\n[RESOLVER] Preparing resolution proposal...")

        result = await self.resolver_agent.run(state)
        proposal = result.get("resolver_proposal", {})

        await audit_graph_event(
            state,
            event_type="AGENT_OUTPUT",
            component="RESOLVER",
            action=proposal.get("action"),
            outcome="COMPLETED",
            details={
                "action": proposal.get("action"),
                "requires_approval": proposal.get(
                    "requires_approval"
                ),
            },
        )

        return result

    # ======================================================
    # PREPARE APPROVAL NODE
    # ======================================================

    async def prepare_approval_node(
        self,
        state: P2State,
    ) -> dict:
        """
        Run the MCP tool in dry-run mode.

        This must not modify the database.
        The actual write happens only after approval.
        """

        proposal = state["resolver_proposal"]

        action_name = proposal["action"]

        if action_name == "no_action":
            raise ValueError(
                "no_action does not require approval."
            )

        thread_id = state["thread_id"]

        # Build arguments for actual execution.
        action_args = build_action_arguments(
            exception_id=state["exception_id"],
            proposal=proposal,
            thread_id=thread_id,
            dry_run=False,
        )

        # Preview using dry_run=True.
        preview_args = {
            **action_args,
            "dry_run": True,
        }

        print(
            "\n[APPROVAL] Preparing dry-run preview..."
        )

        preview = await audited_mcp_call(
            client=self.action_client,
            tool_name=action_name,
            arguments=preview_args,
            thread_id=thread_id,
            exception_id=state["exception_id"],
        )

        print(
            "[APPROVAL] Dry-run completed."
        )

        return {
            "action_args": action_args,
            "action_preview": preview,
            "workflow_status": "WAITING_FOR_APPROVAL",
        }

    # ======================================================
    # HUMAN APPROVAL NODE
    # ======================================================

    async def approval_node(
        self,
        state: P2State,
    ) -> dict:
        """
        Pause for a human decision.

        IMPORTANT:
        No database write is performed in this node
        before or during interrupt().
        """

        proposal = state["resolver_proposal"]

        preview_arguments = {
            **state["action_args"],
            "dry_run": True,
        }

        approval_payload = {
            "type": "write_action_approval",

            "exception_id": state["exception_id"],

            "exception_type": state["exception_type"],

            "current_status": state.get(
                "current_status",
                "UNKNOWN",
            ),

            "proposed_action": proposal,

            "dry_run_preview": state.get(
                "action_preview",
                {},
            ),

            "arguments": preview_arguments,

            "message": (
                "Review the proposed database action. "
                "The actual write will occur only if approved."
            ),

            "allowed_decisions": [
                "approve",
                "reject",
                "request_changes",
            ],
        }

        print(
            "\n[HUMAN APPROVAL] Workflow paused."
        )

        # LangGraph pauses here and persists the graph state.
        # On resume, this call returns the reviewer's response.
        human_decision = interrupt(
            approval_payload
        )

        if not isinstance(human_decision, dict):
            raise ValueError(
                "Human decision must be a dictionary."
            )

        decision = human_decision.get(
            "decision"
        )

        reviewer_id = human_decision.get(
            "reviewer_id"
        )

        comment = human_decision.get(
            "comment",
            "",
        )

        if decision not in {
            "approve",
            "reject",
            "request_changes",
        }:

            raise ValueError(
                "Invalid human decision."
            )

        if not reviewer_id or not str(reviewer_id).strip():

            raise ValueError(
                "Reviewer ID is required."
            )

        review_count = (
            state.get("review_count", 0) + 1
        )

        print(
            f"\n[HUMAN APPROVAL] Decision: {decision}"
        )

        await audit_graph_event(
            state,
            event_type="HUMAN_APPROVAL",
            component="APPROVAL_GATE",
            actor=reviewer_id,
            action=decision,
            outcome=decision.upper(),
            details={
                "approved_action": (
                    state["resolver_proposal"]["action"]
                    if decision == "approve"
                    else None
                ),
                "comment": comment,
                "review_count": review_count,
            },
        )

        return {
            "human_review": {
                "reviewer_id": reviewer_id,
                "decision": decision,
                "comment": comment,
            },

            "review_decision": decision,

            "review_feedback": comment,

            "review_count": review_count,
            "workflow_status": "RUNNING",
        }

    # ======================================================
    # EXECUTE ACTION NODE
    # ======================================================

    async def execute_action_node(
        self,
        state: P2State,
    ) -> dict:
        """
        Execute the actual MCP write action.

        This node can only be reached after approval.
        """

        if state.get("review_decision") != "approve":

            raise PermissionError(
                "Cannot execute without human approval."
            )

        human_review = state.get(
            "human_review",
            {},
        )

        if not human_review.get("reviewer_id"):

            raise PermissionError(
                "Approved reviewer identity is missing."
            )

        proposal = state["resolver_proposal"]

        action_name = proposal["action"]

        action_args = {
            **state["action_args"],
            "dry_run": False,
        }

        print(
            f"\n[EXECUTOR] Executing approved action: "
            f"{action_name}"
        )

        result = await audited_mcp_call(
            client=self.action_client,
            tool_name=action_name,
            arguments=action_args,
            thread_id=state["thread_id"],
            exception_id=state["exception_id"],
        )

        print(
            "[EXECUTOR] MCP action completed."
        )

        return {
            "action_result": result,
        }

    # ======================================================
    # ESCALATION NODE
    # ======================================================

    async def escalate_node(
        self,
        state: P2State,
    ) -> dict:
        proposal = state.get("resolver_proposal", {})
        reason = (
            state.get("failure_reason")
            or proposal.get("reason")
            or "Workflow requires human intervention."
        )

        await audit_graph_event(
            state,
            event_type="WORKFLOW_ESCALATED",
            component=state.get("failed_component") or "WORKFLOW",
            outcome="ESCALATED",
            details={
                "reason": reason,
                "proposal": proposal,
                "action_preview": state.get("action_preview"),
            },
        )

        return {
            "workflow_status": "ESCALATED",
            "failure_reason": reason,
            "final_report": (
                "This exception requires human investigation. "
                f"Reason: {reason}"
            ),
        }

    # ======================================================
    # FINALIZE NODE
    # ======================================================

    async def finalize_node(
        self,
        state: P2State,
    ) -> dict:
        """
        Create the final exception investigation report.
        """

        triage = state.get(
            "triage_result",
            {},
        )

        investigation = state.get(
            "investigation_result",
            {},
        )

        proposal = state.get(
            "resolver_proposal",
            {},
        )

        lookup = state.get(
            "policy_lookup",
            {},
        )

        citations = lookup.get(
            "citations",
            [],
        )

        action_result = state.get(
            "action_result"
        )

        review = state.get(
            "human_review",
            {},
        )

        if action_result:
            execution_status = (
                "Action executed. See MCP result below."
            )

        elif state.get("review_decision") == "reject":
            execution_status = (
                "Human rejected the proposed action. "
                "No database write was executed."
            )

        elif proposal.get("action") == "no_action":
            execution_status = (
                "No database write was proposed."
            )

        else:
            execution_status = (
                "No database write was executed."
            )

        citation_text = (
            "\n".join(
                f"- {citation}"
                for citation in citations
            )
            if citations
            else "- No P1 citations were retrieved."
        )

        await audit_graph_event(
            state,
            event_type="WORKFLOW_COMPLETED",
            component="P2_WORKFLOW",
            outcome="COMPLETED",
            details={
                "final_status": "COMPLETED",
                "resolution_proposal": proposal,
                "execution_result": action_result,
                "review_decision": review.get("decision"),
            },
        )

        report = f"""
====================================================
P2 COMPUTATIONAL BIOLOGY EXCEPTION REPORT
====================================================

EXCEPTION

Exception ID: {state["exception_id"]}
Exception Type: {state["exception_type"]}
Current Status: {state.get("current_status", "UNKNOWN")}

----------------------------------------------------
1. TRIAGE
----------------------------------------------------

Category: {triage.get("category")}
Severity: {triage.get("severity")}

Summary:
{triage.get("summary")}

Rationale:
{triage.get("rationale")}

----------------------------------------------------
2. INVESTIGATION
----------------------------------------------------

Findings:
{investigation.get("findings")}

Possible Causes:
{investigation.get("possible_causes")}

Recommended Checks:
{investigation.get("recommended_checks")}

Evidence Sufficiency:
{investigation.get("evidence_sufficiency")}

Limitations:
{investigation.get("limitations")}

----------------------------------------------------
3. P1 REFERENCES
----------------------------------------------------

{citation_text}

----------------------------------------------------
4. RESOLUTION PROPOSAL
----------------------------------------------------

Proposed Action:
{proposal.get("action")}

Reason:
{proposal.get("reason")}

----------------------------------------------------
5. HUMAN REVIEW
----------------------------------------------------

Reviewer:
{review.get("reviewer_id", "Not reviewed")}

Decision:
{review.get("decision", "Not required")}

Comment:
{review.get("comment", "")}

----------------------------------------------------
6. EXECUTION
----------------------------------------------------

{execution_status}

MCP Result:
{action_result}

====================================================
END OF REPORT
====================================================
"""

        print(report)

        return {
            "final_report": report,
            "workflow_status": "COMPLETED",
        }

    # ======================================================
    # BUILD GRAPH
    # ======================================================

    def build(self):

        builder = StateGraph(P2State)

        # Register nodes.
        builder.add_node(
            "supervisor",
            self.supervisor_node,
        )

        builder.add_node(
            "triage",
            self.triage_node,
        )

        builder.add_node(
            "investigator",
            self.investigator_node,
        )

        builder.add_node(
            "resolver",
            self.resolver_node,
        )

        builder.add_node(
            "prepare_approval",
            self.prepare_approval_node,
        )

        builder.add_node(
            "approval",
            self.approval_node,
        )

        builder.add_node(
            "execute_action",
            self.execute_action_node,
        )

        builder.add_node(
            "finalize",
            self.finalize_node,
        )

        builder.add_node("escalate", self.escalate_node)

        # Start with the Supervisor.
        builder.add_edge(
            START,
            "supervisor",
        )

        # Supervisor decides which node runs next.
        builder.add_conditional_edges(
            "supervisor",

            lambda state: state["next_step"],

            {
                "triage": "triage",
                "investigator": "investigator",
                "resolver": "resolver",
                "prepare_approval": "prepare_approval",
                "approval": "approval",
                "execute_action": "execute_action",
                "finalize": "finalize",
                "escalate": "escalate",
            },
        )

        # Specialists return control to the Supervisor.
        builder.add_edge(
            "triage",
            "supervisor",
        )

        builder.add_edge(
            "investigator",
            "supervisor",
        )

        builder.add_edge(
            "resolver",
            "supervisor",
        )

        # Dry-run preview must happen before approval.
        builder.add_edge(
            "prepare_approval",
            "approval",
        )

        # After the reviewer responds, the Supervisor decides
        # whether to execute, reject, or request a revision.
        builder.add_edge(
            "approval",
            "supervisor",
        )

        # Execute only after approval.
        builder.add_edge(
            "execute_action",
            "finalize",
        )

        builder.add_edge(
            "finalize",
            END,
        )

        builder.add_edge("escalate", END)

        return builder.compile(
            checkpointer=self.checkpointer
        )

    async def traced_node(self, node_name, node_function, state):
        with trace_step(
            name=node_name,
            input_data={
                "exception_id": state.get("exception_id"),
            },
        ) as observation:
            result = await node_function(state)

            observation.update(
                output={
                    "status": "success",
                    "node": node_name,
                }
            )

            return result


# ==========================================================
# PUBLIC GRAPH FACTORY
# ==========================================================

def build_p2_graph(
    checkpointer,
    **kwargs,
):
    """
    Build the P2 graph.

    kwargs allow fake agents and clients to be injected in tests.
    """

    workflow = P2Workflow(
        checkpointer=checkpointer,
        **kwargs,
    )

    return workflow.build()
