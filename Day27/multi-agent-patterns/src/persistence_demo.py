
import os
import sys
import time

from typing import TypedDict

from dotenv import load_dotenv

from langgraph.graph import StateGraph, START, END
from langgraph.checkpoint.postgres import PostgresSaver

load_dotenv()


class DemoState(TypedDict, total=False):
    task: str
    prepared: bool
    result: str


def prepare_node(state: DemoState) -> dict:
    print("\n[prepare_node] Preparing task...")

    return {
        "prepared": True
    }


def slow_work_node(state: DemoState) -> dict:
    print("\n[slow_work_node] Starting long operation...")
    print("Wait 30 seconds or terminate this process now.")

    for i in range(30):
        print(f"Working... {i + 1}/30")
        time.sleep(1)

    print("[slow_work_node] Work completed.")

    return {
        "result": "Long operation completed successfully."
    }


def build_graph(checkpointer):

    builder = StateGraph(DemoState)

    builder.add_node("prepare", prepare_node)
    builder.add_node("slow_work", slow_work_node)

    builder.add_edge(START, "prepare")
    builder.add_edge("prepare", "slow_work")
    builder.add_edge("slow_work", END)

    return builder.compile(
        checkpointer=checkpointer
    )


def main():

    database_url = os.environ["DATABASE_URL"]

    thread_id = "crash-recovery-demo-001"

    config = {
        "configurable": {
            "thread_id": thread_id
        }
    }

    mode = (
        sys.argv[1]
        if len(sys.argv) > 1
        else "start"
    )

    with PostgresSaver.from_conn_string(
        database_url
    ) as checkpointer:

        checkpointer.setup()

        graph = build_graph(checkpointer)

        if mode == "start":

            print("\nStarting a new graph execution...")

            result = graph.invoke(
                {
                    "task": "Test crash recovery"
                },
                config,
            )

        elif mode == "resume":

            print("\nResuming from saved checkpoint...")

            result = graph.invoke(
                None,
                config,
            )

        else:
            raise ValueError(
                "Use either 'start' or 'resume'."
            )

        print("\n========== FINAL STATE ==========")
        print(result)


if __name__ == "__main__":
    main()
