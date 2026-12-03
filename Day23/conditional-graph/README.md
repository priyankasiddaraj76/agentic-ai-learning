# Day 23: Conditional Graphs and Tool-Using Agents

This project demonstrates two LangGraph patterns for computational biology:

1. A conditional RAG graph that generates an answer when it has evidence and abstains when it does not.
2. A Gemini-powered ReAct agent that can call DNA sequence tools.

## Conditional RAG graph

The graph in `src/graph.py` follows this flow:

```text
START -> retrieve -> check_evidence
                         | sufficient -> generate -> END
                         | insufficient -> abstain -> END
```

The current retriever in `src/graph_nodes.py` is a mock that returns one hard-coded chunk about genes. The evidence check looks for non-empty chunk content; it is not an LLM-based assessment. The generate node returns the first chunk's content with its chunk ID as a citation, while the abstain node returns an “I don't know” response without citations.

Run the graph from the project directory:

```powershell
.\.venv312\Scripts\python.exe -m src.graph
```

The sample input is set in `src/graph.py`. Since retrieval is mocked, this example does not need a database, documents, or an API key.

## Gemini ReAct agent

`src/react_agent.py` builds a separate tool-using agent. It sends a question to Gemini and routes any requested tool calls through a LangGraph `ToolNode` before returning the results to the model.

The available tools in `src/agent_tools.py` are:

- `calculate_gc_content`: validates a DNA sequence and reports its GC percentage.
- `reverse_complement`: validates a DNA sequence and returns its reverse complement.

Both tools accept only `A`, `T`, `G`, and `C` (case-insensitive).

### Configure Gemini

Create a `.env` file in the project directory with your own API key:

```dotenv
GEMINI_API_KEY=your_google_generative_ai_api_key
LLM_MODEL=gemini-3.5-flash-lite
```

`LLM_MODEL` is optional; the code uses `gemini-3.5-flash-lite` by default. Keep real API keys private and do not commit `.env` to source control.

Run the agent:

```powershell
.\.venv312\Scripts\python.exe -m src.react_agent
```

The sample request asks Gemini to calculate the GC content of a DNA sequence. You can change that request in `src/react_agent.py`.

## Setup on Windows

Use Python 3.12 and run these commands from the project directory:

```powershell
py -3.12 -m venv .venv312
.\.venv312\Scripts\python.exe -m pip install --upgrade pip
.\.venv312\Scripts\python.exe -m pip install -r requirements.txt
```

The requirements include additional integrations and machine-learning packages, so installation can take time. Use the same virtual-environment Python for installs and commands.

## Tests

The tests cover conditional routing and the DNA tools; they do not call Gemini:

```powershell
.\.venv312\Scripts\python.exe -m pip install pytest
.\.venv312\Scripts\python.exe -m pytest
```

## Docker

The included `Dockerfile` installs `requirements.txt` and downloads the spaCy `en_core_web_lg` model. It currently does not copy the project source into the image or define a startup command, so it is not yet configured to run either graph in a container.

Build the image from the project directory with Docker Desktop running:

```powershell
docker build -t day23-conditional-graph .
```

## Project layout

```text
src/
  agent_tools.py          DNA sequence tools
  graph.py                Conditional RAG graph
  graph_nodes.py          Retrieval, evidence, generate, and abstain nodes
  graph_state.py          Shared RAG state
  react_agent.py          Gemini ReAct agent
tests/
  test_agent_tools.py
  test_conditional_graph.py
```