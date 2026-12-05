
import sys
import os

from langgraph.types import Command
from langgraph.checkpoint.postgres import PostgresSaver

from src.hitl_graph import build_hitl_graph


DATABASE_URL = os.getenv("DATABASE_URL")
from dotenv import load_dotenv

load_dotenv()

THREAD_ID = os.getenv(
    "HITL_THREAD_ID",
    "hitl-gc-analysis-001"
)

if not DATABASE_URL:
    raise RuntimeError("DATABASE_URL is missing from .env")

THREAD_ID = "hitl-gc-analysis-001"

config = {
    "configurable": {
        "thread_id": THREAD_ID
    }
}


def main():

    if len(sys.argv) < 2:
        print("Usage:")
        print("  python -m src.hitl_demo start")
        print("  python -m src.hitl_demo resume approve")
        print("  python -m src.hitl_demo resume reject")
        print("  python -m src.hitl_demo resume edit ACGTTAGC")
        return

    mode = sys.argv[1]

    with PostgresSaver.from_conn_string(DATABASE_URL) as checkpointer:

        checkpointer.setup()

        graph = build_hitl_graph(checkpointer)

        if mode == "start":

            initial_state = {
                "sequence": "ATGCGATACG"
            }

            result = graph.invoke(initial_state, config)

            if result.get("__interrupt__"):
                print("\nWorkflow paused for human approval.")

                for item in result["__interrupt__"]:
                    print("\nApproval request:")
                    print(item.value)

            else:
                print(result)

        elif mode == "resume":

            if len(sys.argv) < 3:
                print("Specify approve, reject, or edit.")
                return

            decision = sys.argv[2].lower()

            if decision == "approve":
                resume_value = {
                    "decision": "approve"
                }

            elif decision == "reject":
                resume_value = {
                    "decision": "reject"
                }

            elif decision == "edit":

                if len(sys.argv) < 4:
                    print("Provide an edited DNA sequence.")
                    return

                resume_value = {
                    "decision": "edit",
                    "edited_parameters": {
                        "sequence": sys.argv[3]
                    }
                }

            else:
                print("Invalid decision.")
                return

            result = graph.invoke(
                Command(resume=resume_value),
                config
            )

            print("\nFinal workflow result:")
            print(result)

        elif mode == "inspect":

            snapshot = graph.get_state(config)

            print("Current state:")
            print(snapshot.values)

            print("\nNext graph node:")
            print(snapshot.next)

            print("\nPending interrupts:")
            for task in snapshot.tasks:
                for item in task.interrupts:
                    print(item.value)

        else:
            print("Unknown command.")


if __name__ == "__main__":
    main()
