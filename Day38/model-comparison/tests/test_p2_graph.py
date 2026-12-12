
# tests/test_p2_graph.py

import unittest
from unittest.mock import patch

from langgraph.checkpoint.memory import InMemorySaver
from langgraph.types import Command

from src.p2_agents import SupervisorAgent, create_model
from src.p2_graph import P2Workflow


# ==========================================================
# FAKE AGENTS
# ==========================================================

class FakeTriageAgent:

    async def run(self, state):

        return {
            "triage_result": {
                "category": "LOW_READ_QUALITY",
                "severity": "HIGH",
                "summary": "Low read quality detected.",
                "rationale": "Quality issue requires investigation.",
                "requires_investigation": True,
            }
        }


class FakeInvestigatorAgent:

    async def run(self, state):

        return {
            "policy_lookup": {
                "status": "success",
                "citations": [
                    "genomics.pdf, p. 12, chunk_id: 101"
                ],
            },

            "investigation_result": {
                "findings": (
                    "Retrieved reference evidence about "
                    "read quality assessment."
                ),
                "possible_causes": [
                    "Poor read quality",
                ],
                "recommended_checks": [
                    "Review FASTQ quality metrics.",
                ],
                "evidence_sufficiency": "SUFFICIENT",
                "limitations": [],
            },
        }


class FakeResolverAgent:

    def __init__(self, action="place_hold"):

        self.action = action

    async def run(self, state):

        return {
            "resolver_proposal": {
                "action": self.action,
                "reason": "Exception requires containment.",
                "document_names": [],
            },

            "review_decision": None,
            "action_preview": {},
            "action_args": {},
        }


# ==========================================================
# FAKE MCP ACTION CLIENT
# ==========================================================

class FakeActionClient:

    def __init__(self):

        self.calls = []

    async def call_tool(
        self,
        tool_name,
        arguments,
    ):

        self.calls.append(
            {
                "tool_name": tool_name,
                "arguments": arguments,
            }
        )

        if arguments["dry_run"]:

            return {
                "status": "preview",
                "message": "Dry-run successful.",
            }

        return {
            "status": "success",
            "message": "Action executed.",
        }


# ==========================================================
# TEST CASES
# ==========================================================

class TestP2Workflow(unittest.IsolatedAsyncioTestCase):

    def test_missing_workflow_input_routes_to_escalation(self):
        state = {
            "exception_id": "105",
            "exception_type": "LOW_READ_QUALITY",
            "current_status": "",
            "observations": "Poor FASTQ quality.",
        }

        route, reason = SupervisorAgent().choose_next(state)

        self.assertEqual(route, "escalate")
        self.assertEqual(reason, "Exception status is missing.")

    def test_insufficient_evidence_routes_to_escalation(self):
        state = {
            "exception_id": "105",
            "exception_type": "LOW_READ_QUALITY",
            "current_status": "INVESTIGATING",
            "observations": "Poor FASTQ quality.",
            "triage_result": {"category": "LOW_READ_QUALITY"},
            "investigation_result": {
                "evidence_sufficiency": "INSUFFICIENT",
            },
        }

        route, reason = SupervisorAgent().choose_next(state)

        self.assertEqual(route, "escalate")
        self.assertEqual(reason, "Investigation evidence is insufficient.")

    def test_create_model_uses_requested_model(self):
        with patch.dict("os.environ", {"GOOGLE_API_KEY": "test-key"}):
            with patch(
                "src.p2_agents.ChatGoogleGenerativeAI"
            ) as model_factory:
                create_model("gemini-2.5-flash-lite")

        model_factory.assert_called_once_with(
            model="gemini-2.5-flash-lite",
            temperature=0,
            max_retries=2,
        )

    async def asyncSetUp(self):
        audit_writer = patch(
            "src.p2_audit.write_audit_event"
        )
        self.audit_writer = audit_writer.start()
        self.addCleanup(audit_writer.stop)

    def create_workflow(
        self,
        resolver_action="place_hold",
    ):

        action_client = FakeActionClient()

        workflow = P2Workflow(
            checkpointer=InMemorySaver(),

            triage_agent=FakeTriageAgent(),

            investigator_agent=FakeInvestigatorAgent(),

            resolver_agent=FakeResolverAgent(
                action=resolver_action
            ),

            action_client=action_client,
        )

        return workflow.build(), action_client

    def initial_state(self):

        return {
            "thread_id": "test-p2-thread-001",
            "exception_id": "105",
            "exception_type": "LOW_READ_QUALITY",
            "current_status": "INVESTIGATING",
            "observations": "Poor FASTQ quality.",
            "review_count": 0,
        }

    def config(self):

        return {
            "configurable": {
                "thread_id": "test-p2-thread-001",
            }
        }

    # ------------------------------------------------------
    # Test 1: Approval executes the action
    # ------------------------------------------------------

    async def test_approval_executes_action(self):

        graph, client = self.create_workflow()

        result = await graph.ainvoke(
            self.initial_state(),
            config=self.config(),
        )

        # Graph must pause for approval.
        self.assertTrue(
            result.get("__interrupt__")
        )
        self.assertEqual(
            result["workflow_status"],
            "WAITING_FOR_APPROVAL",
        )

        # Only dry-run should have happened so far.
        self.assertEqual(
            len(client.calls),
            1,
        )

        self.assertTrue(
            client.calls[0]["arguments"]["dry_run"]
        )

        # Resume with approval.
        result = await graph.ainvoke(
            Command(
                resume={
                    "decision": "approve",
                    "reviewer_id": "reviewer-001",
                    "comment": "Approved.",
                }
            ),
            config=self.config(),
        )

        self.assertFalse(
            result.get("__interrupt__")
        )

        # Actual execution must now have occurred.
        self.assertEqual(
            len(client.calls),
            2,
        )

        self.assertFalse(
            client.calls[1]["arguments"]["dry_run"]
        )

        self.assertEqual(
            result["action_result"]["status"],
            "success",
        )
        self.assertEqual(
            result["workflow_status"],
            "COMPLETED",
        )

        audit_events = [
            call.kwargs
            for call in self.audit_writer.call_args_list
        ]
        event_types = [
            event["event_type"]
            for event in audit_events
        ]
        self.assertIn("AGENT_DECISION", event_types)
        self.assertEqual(event_types.count("AGENT_OUTPUT"), 3)

        approval_index = next(
            index
            for index, event in enumerate(audit_events)
            if event["event_type"] == "HUMAN_APPROVAL"
        )
        approval_event = audit_events[approval_index]
        self.assertEqual(approval_event["action"], "approve")
        self.assertEqual(
            approval_event["details"]["approved_action"],
            "place_hold",
        )

        actual_write_index = next(
            index
            for index, event in enumerate(audit_events)
            if event["event_type"] == "TOOL_CALL_STARTED"
            and event["details"]["arguments"]["dry_run"] is False
        )
        self.assertLess(approval_index, actual_write_index)

        completion_event = next(
            event
            for event in audit_events
            if event["event_type"] == "WORKFLOW_COMPLETED"
        )
        self.assertEqual(completion_event["outcome"], "COMPLETED")
        self.assertEqual(
            completion_event["details"]["resolution_proposal"]["action"],
            "place_hold",
        )

    # ------------------------------------------------------
    # Test 2: Rejection prevents execution
    # ------------------------------------------------------

    async def test_rejection_prevents_action(self):

        graph, client = self.create_workflow()

        result = await graph.ainvoke(
            self.initial_state(),
            config=self.config(),
        )

        self.assertTrue(
            result.get("__interrupt__")
        )

        result = await graph.ainvoke(
            Command(
                resume={
                    "decision": "reject",
                    "reviewer_id": "reviewer-002",
                    "comment": "Insufficient justification.",
                }
            ),
            config=self.config(),
        )

        # Only the preview call is allowed.
        self.assertEqual(
            len(client.calls),
            1,
        )

        self.assertTrue(
            client.calls[0]["arguments"]["dry_run"]
        )

        self.assertNotIn(
            "action_result",
            result,
        )

        self.assertIn(
            "rejected",
            result["final_report"].lower(),
        )

    # ------------------------------------------------------
    # Test 3: No action does not require approval
    # ------------------------------------------------------

    async def test_no_action_skips_approval(self):

        graph, client = self.create_workflow(
            resolver_action="no_action"
        )

        result = await graph.ainvoke(
            self.initial_state(),
            config=self.config(),
        )

        self.assertFalse(
            result.get("__interrupt__")
        )

        self.assertEqual(
            len(client.calls),
            0,
        )

        self.assertIn(
            "no database write",
            result["final_report"].lower(),
        )
        self.assertEqual(result["workflow_status"], "COMPLETED")

    async def test_escalation_proposal_routes_to_escalation_node(self):

        graph, client = self.create_workflow(
            resolver_action="escalate"
        )

        result = await graph.ainvoke(
            self.initial_state(),
            config=self.config(),
        )

        self.assertFalse(result.get("__interrupt__"))
        self.assertEqual(result["workflow_status"], "ESCALATED")
        self.assertEqual(client.calls, [])
        self.assertTrue(
            any(
                call.kwargs.get("event_type") == "WORKFLOW_ESCALATED"
                for call in self.audit_writer.call_args_list
            )
        )


if __name__ == "__main__":
    unittest.main()
