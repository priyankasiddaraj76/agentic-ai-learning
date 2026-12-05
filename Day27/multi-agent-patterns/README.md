# Day 27: Multi-Agent Patterns

This project demonstrates three ways to organize agents with LangGraph. The examples use deterministic Python functions and a sample DNA sequence to make the routing and execution flow easy to follow; they do not call an LLM or require a database.

## Patterns

### 1. Supervisor / Router

A supervisor examines the question and routes it to one specialist:

- **Sequence** — calculates GC content and the reverse complement of a DNA sequence.
- **Genomics** — returns a short explanation of genes and genomes.
- **Statistics** — gives guidance for basic biological statistics.
- **General** — handles questions that do not match the other categories.

Routing is keyword-based in this prototype, rather than LLM-driven.

### 2. Planner / Executor

A planner creates an ordered plan, and an executor performs one step at a time. When a DNA sequence is provided, the steps are to validate it, calculate GC content, and calculate the reverse complement. The graph loops until the plan is complete; invalid DNA stops further sequence operations.

### 3. Parallel Specialist Agents

Genomics, sequence, and statistics specialists process the same input independently. LangGraph runs these branches in parallel, then an aggregation node combines their findings.

## Requirements

- Python 3.12 or newer
- Dependencies listed in `requirements.txt`

The demo in `src/multi_agent_patterns.py` uses LangGraph and built-in Python code. It does not need API credentials or a running database.

## Setup on Windows

Run these commands from the `Day27\multi-agent-patterns` directory:

```powershell
py -3.12 -m venv .venv312
.\.venv312\Scripts\python.exe -m pip install -r requirements.txt
```

If `.venv312` already exists, skip the virtual-environment creation command.

## Run the examples

```powershell
.\.venv312\Scripts\python.exe .\src\multi_agent_patterns.py
```

The script runs all three patterns using the sample sequence `ATGCGATC` and prints each graph's routing, plan, or aggregated result.

## Run tests

The focused test file is `tests/test_multi_agent_patterns.py`. If `pytest` is installed in the virtual environment, run:

```powershell
.\.venv312\Scripts\python.exe -m pytest .\tests\test_multi_agent_patterns.py
```

## Relevant files

```text
multi-agent-patterns/
├── src/multi_agent_patterns.py
├── tests/test_multi_agent_patterns.py
├── requirements.txt
└── Dockerfile
```