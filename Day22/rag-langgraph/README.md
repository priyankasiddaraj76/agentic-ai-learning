# Day 22: RAG with LangGraph

A small, runnable example of structuring a retrieval-augmented generation (RAG) workflow as a LangGraph state graph.

> **Current scope:** This is a learning demo. Retrieval uses a hard-coded sample chunk, evidence checking is a simple non-empty-text check, and answer generation returns that chunk's text. It does not yet connect to a document collection, PostgreSQL, or an LLM.

## Workflow

The graph runs these nodes in order:

```text
START -> retrieve -> check_evidence -> generate -> END
```

- **Retrieve:** returns one sample chunk about genes.
- **Check evidence:** marks evidence sufficient if any retrieved chunk has non-empty content.
- **Generate:** returns the first chunk's content and its `chunk_id` as a citation. If evidence is insufficient, it returns an “I don't know” response with no citations.

The shared graph state is defined in `src/graph_state.py`. The graph and its nodes are in `src/graph.py` and `src/graph_nodes.py`.

## Requirements

- Python 3.12 is recommended for local development.
- Git is optional; Docker Desktop is needed only to build the included image.

The `requirements.txt` contains dependencies for this and related integrations. The current demo itself does not require API keys, a database, or external documents.

## Set up on Windows

Run these commands from the project directory:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

Using the virtual environment's Python executable directly avoids accidentally installing packages into a different Python installation.

## Run

```powershell
.\.venv\Scripts\python.exe -m src.graph
```

The example asks “What is a gene?”, prints progress from each node, and then prints the answer and citation.

To try a different question, edit the input passed to `rag_graph.invoke` in `src/graph.py`.

## Tests

Install pytest into the virtual environment, then run the tests from the project directory:

```powershell
.\.venv\Scripts\python.exe -m pip install pytest
.\.venv\Scripts\python.exe -m pytest
```

## Docker

The included `Dockerfile` currently installs the requirements and downloads the spaCy `en_core_web_lg` model. It does not copy the application source into the image or define a startup command, so the image is not yet configured to run the graph.

To build the image (with Docker Desktop running in Linux-container mode):

```powershell
docker build -t day22-rag-langgraph .
```

## Troubleshooting

- **`ModuleNotFoundError: No module named 'langgraph'`:** install dependencies and run the program with the same virtual-environment Python shown above.
- **A dependency fails to build on a newer Python version:** use Python 3.12 for this environment; some dependencies may not yet provide compatible prebuilt wheels for newer Python releases.
- **Windows Application Control blocks `uuid_utils`:** this is a Windows security-policy block, not a LangGraph configuration issue. Ask your administrator to review and approve the package through the organization's normal process; do not disable or bypass the policy.
- **Docker cannot connect to its API:** start Docker Desktop and wait for its engine to report that it is running.