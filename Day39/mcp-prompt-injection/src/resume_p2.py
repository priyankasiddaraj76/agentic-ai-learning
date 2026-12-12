
# src/resume_p2.py

import argparse
import asyncio
import json
import os

from dotenv import load_dotenv

from langgraph.checkpoint.postgres.aio import (
    AsyncPostgresSaver,
)

from langgraph.types import Command

from src.p2_graph import build_p2_graph


load_dotenv()


async def main():

    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--thread-id",
        required=True,
    )

    parser.add_argument(
        "--decision",
        required=True,
        choices=[
            "approve",
            "reject",
            "request_changes",
        ],
    )

    parser.add_argument(
        "--reviewer-id",
        required=True,
    )

    parser.add_argument(
        "--comment",
        default="",
    )

    parser.add_argument(
        "--model",
        choices=[
            "gemini-2.5-flash-lite",
            "gemini-2.5-flash",
        ],
        default=None,
        help="Use the same Gemini model selected for the original run.",
    )

    args = parser.parse_args()

    database_url = os.getenv(
        "DATABASE_URL"
    )

    if not database_url:
        raise ValueError(
            "DATABASE_URL is missing."
        )

    config = {
        "configurable": {
            "thread_id": args.thread_id,
        }
    }

    review = {
        "decision": args.decision,
        "reviewer_id": args.reviewer_id,
        "comment": args.comment,
    }

    async with AsyncPostgresSaver.from_conn_string(
        database_url
    ) as checkpointer:

        graph = build_p2_graph(
            checkpointer=checkpointer,
            model_name=args.model,
        )

        print(
            "\nResuming thread:",
            args.thread_id,
        )

        result = await graph.ainvoke(
            Command(resume=review),
            config=config,
        )

        interrupts = result.get(
            "__interrupt__",
            [],
        )

        if interrupts:

            print(
                "\nAnother approval request is pending:"
            )

            for item in interrupts:

                print(
                    json.dumps(
                        item.value,
                        indent=2,
                        default=str,
                    )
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
