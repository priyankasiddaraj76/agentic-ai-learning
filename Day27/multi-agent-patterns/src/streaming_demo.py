
import os
from dotenv import load_dotenv

from langgraph.checkpoint.postgres import PostgresSaver

from src.streaming_graph import build_streaming_graph


load_dotenv()

DATABASE_URL = os.getenv("DATABASE_URL")

if not DATABASE_URL:
    raise RuntimeError("DATABASE_URL is missing")


def main():

    config = {
        "configurable": {
            "thread_id": "streaming-demo-001"
        }
    }

    with PostgresSaver.from_conn_string(DATABASE_URL) as checkpointer:

        checkpointer.setup()

        graph = build_streaming_graph(checkpointer)

        inputs = {
            "sequence": "ATGCGATACG"
        }

        print("\nStarting graph execution...\n")

        for chunk in graph.stream(
            inputs,
            config=config,
            stream_mode="updates",
            subgraphs=True,
            version="v2"
        ):

            if chunk["type"] != "updates":
                continue

            namespace = chunk["ns"]

            graph_path = (
                "parent"
                if not namespace
                else "/".join(
                    item.split(":")[0] for item in namespace
                )
            )

            for node_name, update in chunk["data"].items():

                print(f"\nGraph: {graph_path}")
                print(f"Node completed: {node_name}")
                print(f"Updated state: {update}")

        print("\nGraph execution completed.")


if __name__ == "__main__":
    main()
