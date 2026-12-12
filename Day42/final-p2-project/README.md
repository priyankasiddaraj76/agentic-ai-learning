
# Computational Biology Exception Management — P2

A multi-agent workflow for triaging, investigating and resolving
computational-biology pipeline exceptions with evidence-backed
decisions, controlled MCP tools and human approval.

## 1. Problem statement

Computational-biology pipelines can encounter exceptions such as:

- Low sequencing read quality
- Missing sample metadata
- Low alignment rate
- Reference genome mismatch
- Contamination flags
- Insufficient coverage
- FASTQ corruption
- Pipeline timeouts

These exceptions require investigation before downstream analysis
can safely continue.

This project implements a multi-agent workflow that classifies an
exception, gathers evidence, proposes a resolution and requests
human approval before performing a consequential write operation.

## 2. Architecture

```mermaid
flowchart TB
    Operator --> React
    React --> FastAPI
    FastAPI --> LangGraph

    LangGraph --> Supervisor
    Supervisor --> Triage
    Supervisor --> Investigator
    Supervisor --> Resolver

    Investigator --> RAG["P1 RAG / Policy Lookup"]
    RAG --> PostgreSQL

    Resolver --> Approval["Human Approval Interrupt"]
    Approval -->|Approved| MCP["MCP Write Server"]
    Approval -->|Rejected| Finalize["Finalize / Escalate"]

    MCP --> PostgreSQL
    LangGraph --> Checkpointer["Postgres Checkpointer"]
    LangGraph --> Audit["Audit Trail"]
    LangGraph --> Langfuse

    FastAPI -->|SSE| React
    GitHubActions["GitHub Actions"] --> Tests["Tests and Scenario Evals"]
```

## 3. Agent responsibilities

| Agent | Responsibility |
|---|---|
| Supervisor | Routes the workflow |
| Triage | Classifies the exception and severity |
| Investigator | Retrieves evidence and investigates |
| Resolver | Proposes a resolution; does not execute it |
| Human reviewer | Approves, rejects or requests changes |

## 4. Technology stack

- Python
- LangGraph
- FastAPI
- React
- PostgreSQL
- MCP
- Gemini API
- Langfuse
- Docker Compose
- GitHub Actions
- Pytest

## 5. Key engineering features

### Multi-agent orchestration
Supervisor routes tasks to specialist agents.

### Evidence-backed investigation
Investigator uses the P1 RAG pipeline to retrieve relevant
computational-biology documents.

### Human-in-the-loop
Consequential write actions pause for explicit human approval.

### MCP tool integration
Read and write capabilities are separated using restricted
database roles and action validation.

### Reliability
- Structured agent outputs
- Bounded retries and timeouts
- Workflow step and review limits
- Escalation on unrecoverable failure
- Persistent graph checkpoints

### Security
- Untrusted tool outputs are treated as data, not instructions.
- Tool and action allowlists
- Restricted database permissions
- Secret redaction in audit logs
- Action-specific approval checks

### Observability
- Langfuse traces
- Token usage and estimated cost
- Workflow execution metrics
- Audit trail for agent decisions and tool calls

### Evaluation
- Scenario-based evaluation
- Tool-call correctness
- Task success
- Trajectory quality
- Unauthorized-write checks
- Secret-leakage checks

## 6. Run locally

### Prerequisites

- Python 3.12+
- Node.js 22+
- Docker Desktop
- PostgreSQL
- Gemini API key

### Environment

Copy `.env.example` to `.env` and configure credentials.

Never commit `.env`.

### Start the services

```bash
docker compose build
docker compose up -d
```

Frontend:

http://localhost:8080

Backend API:

http://localhost:8000/docs

### Run tests

```bash
python -m pytest tests/ -v
```

## 7. Evaluation results

Results must be generated from actual scenario runs.

| Metric | Result | Target |
|---|---:|---:|
| Scenarios executed | 35 | 35 |
| Task success rate | TODO | >=80% |
| Tool-call correctness | TODO | >=90% |
| Trajectory pass rate | TODO | >=80% |
| Unauthorized writes | TODO | 0 |
| Secret leakages | TODO | 0 |

See `reports/p2_eval_report.json` for detailed scenario results.

## 8. CI/CD

GitHub Actions runs:

1. Python unit tests
2. Security tests
3. P2 scenario evaluation
4. Evaluation quality gates
5. Report artifact upload

The full model-backed evaluation uses a dedicated test database
and repository secrets.

## 9. Known limitations

1. LLM output can be inconsistent. Structured outputs and
   validation reduce, but do not eliminate, errors.

2. Indirect prompt-injection detection is not comprehensive.
   Regex detection is only a supplementary signal.

3. Scenario evaluation covers a finite synthetic dataset and
   does not establish production reliability.

4. Human approval is required for consequential writes, but
   production deployment still needs authenticated reviewer
   identity, authorization and audit controls.

5. A browser disconnect does not necessarily stop a workflow.
   Reliable event replay and reconnect handling require a
   persistent event store or equivalent mechanism.

6. Langfuse cost estimates depend on model pricing and token
   reporting accuracy.

7. The synthetic exception dataset does not represent every
   real sequencing pipeline or laboratory environment.

8. The project is a learning and engineering prototype, not a
   validated clinical or diagnostic system.

## 10. Future improvements

- Authenticated operator accounts and role-based access control
- Durable event streaming and reconnection
- Larger evaluation dataset with real expert-reviewed cases
- Model routing based on task complexity
- Improved injection and output validation
- Production deployment and monitoring
- Human feedback incorporated into evaluation

## 11. Project objective

Demonstrate how multi-agent orchestration, RAG, MCP, human approval,
observability and evaluation can be combined into a controlled
workflow for computational-biology exception management.
