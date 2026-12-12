
# src/run_p2.py

import argparse
import asyncio
import json
import os
import uuid

from dotenv import load_dotenv

from langgraph.checkpoint.postgres.aio import (
    AsyncPostgresSaver,
)

from src.p2_graph import build_p2_graph

from src.p2_observability import (
    start_workflow_trace,
    flush_traces,
)

load_dotenv()


def print_interrupts(result: dict):
    """Display pending human approval requests."""

    interrupts = result.get(
        "__interrupt__",
        [],
    )

    for item in interrupts:

        print("\n========== HUMAN REVIEW REQUIRED ==========\n")

        print(
            json.dumps(
                item.value,
                indent=2,
                default=str,
            )
        )

        print(
            "\n===========================================\n"
        )


async def main():

    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--exception-id",
        default="105",
    )

    parser.add_argument(
        "--exception-type",
        default="LOW_READ_QUALITY",
    )

    parser.add_argument(
        "--status",
        default="INVESTIGATING",
    )

    parser.add_argument(
        "--observations",
        default=(
            "FASTQ quality assessment indicates poor read quality. "
            "The sample has been flagged for investigation. Determine "
            "the possible causes, relevant supporting evidence, and "
            "appropriate resolution."
        ),
        help="Scenario-specific exception observations.",
    )

    parser.add_argument(
        "--thread-id",
        default=None,
    )

    parser.add_argument(
        "--model",
        choices=[
            "gemini-2.5-flash-lite",
            "gemini-2.5-flash",
        ],
        default=None,
        help="Gemini model for all workflow agents; defaults to GEMINI_MODEL.",
    )

    args = parser.parse_args()

    database_url = os.getenv(
        "DATABASE_URL"
    )

    if not database_url:
        raise ValueError(
            "DATABASE_URL is missing from .env"
        )

    thread_id = (
        args.thread_id
        or f"p2-{args.exception_id}-{uuid.uuid4()}"
    )

    print("\nStarting P2 workflow")

    print("Exception ID:", args.exception_id)

    print("Thread ID:", thread_id)

    initial_state = {

        "thread_id": thread_id,

        "exception_id": args.exception_id,

        "exception_type": args.exception_type,

        "current_status": args.status,

        "observations": args.observations,

        "review_count": 0,

        "workflow_status": "RUNNING",
        "failure_reason": None,
        "failed_component": None,

        "step_count": 0,
        "max_steps": 20,

        "review_count": 0,
        "max_review_count": 2,

        "agent_outputs": {},
    }

    config = {
        "configurable": {
            "thread_id": thread_id,
        }
    }

    try:
        with start_workflow_trace(
            thread_id=thread_id,
            exception_id=str(exception_id),
            exception_type=exception_type,
        ) as trace:

            result = await graph.ainvoke(
                initial_state,
                config,
            )

            trace.update(
                output={
                    "workflow_status": result.get(
                        "workflow_status"
                    ),
                    "exception_id": str(exception_id),
                }
            )

    finally:
        flush_traces()

    async with AsyncPostgresSaver.from_conn_string(
        database_url
    ) as checkpointer:

        # Create checkpoint tables/migrations if required.
        await checkpointer.setup()

        graph = build_p2_graph(
            checkpointer=checkpointer,
            model_name=args.model,
        )

        result = await graph.ainvoke(
            initial_state,
            config=config,
        )

        if result.get("__interrupt__"):

            print_interrupts(result)

            print("Workflow is paused.")

            print(
                "Use resume_p2.py with the same thread ID "
                "to approve, reject, or request changes."
            )

        else:

            print("\nWorkflow completed.")

            print(
                result.get(
                    "final_report",
                    "No final report generated.",
                )
            )


if __name__ == "__main__":
    asyncio.run(main())
