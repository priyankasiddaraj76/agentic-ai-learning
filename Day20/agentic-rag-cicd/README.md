# Day 20 — RAG Evaluation, CI Quality Gates & Docker Compose

A self-contained reference implementation for Day 20. It compares:
1. Dense retrieval
2. Hybrid retrieval (dense + BM25 using Reciprocal Rank Fusion)
3. Hybrid retrieval + cross-encoder reranking

It reports retrieval metrics (Precision@K, Recall@K, MRR) and answer proxies
(faithfulness, answer relevance, token-F1 correctness), writes JSON/Markdown
reports, and supports a GitHub Actions PR regression gate.

> Integration note: this is a runnable Day 20 reference project, not a verified
> patch to your Day 19 repository. The supplied GitHub URL could not be inspected
> from this session, so the Day 19 module names, interfaces, dependencies and
> guardrail API are unknown. Keep your Day 19 guardrail implementation and adapt
> `rag_core.py` to call its actual retriever/generation/guardrail functions.

## Architecture

```text
                    ┌──────────────────────┐
                    │ FastAPI /ask endpoint│
                    └──────────┬───────────┘
                               │
             ┌─────────────────┼──────────────────┐
             │                 │                  │
         Dense search       BM25 search       Reranker
             │                 │                  │
             └────────────── RRF ─────────────────┘
                               │
                       Top-k evidence
                               │
                      Grounded answer
                               │
                         Day 19 guards
                               │
                         Final response

Eval runner ──> dense / hybrid / hybrid+rerank ──> metrics
     │
     └──> reports/eval_report.json + reports/eval_report.md
                          │
                 GitHub Actions PR gate
```

## Quick start (Python)

Use Python 3.11 for the Docker/CI environment or Python 3.13 for a local
Windows install. The pinned NumPy version (2.2.3) does not provide a wheel for
Python 3.15, so pip attempts a source build there and requires a native C
compiler.

```bash
# Windows:
py -3.13 -m venv .venv
# macOS/Linux (Python 3.11):
python3.11 -m venv .venv

# Activate:
# Windows PowerShell:
.\.venv\Scripts\Activate.ps1
# macOS/Linux:
source .venv/bin/activate

# Install dependencies:
python -m pip install -r requirements.txt

python -m eval.run_eval --dataset data/eval_dataset.json --output reports
```

Create a local `.env` file only if you need to override the defaults; this
project does not include an `.env.example` template.

The first run downloads the Sentence Transformers embedding and cross-encoder
models. For a quick CPU run, set `RERANKER_ENABLED=false` in `.env` only if you
also remove the rerank mode from the evaluation modes, or use Docker's eval
profile with the default settings.

## Run API

```bash
uvicorn api.main:app --reload --host 0.0.0.0 --port 8000
```

Open http://localhost:8000/docs.

Example:

```bash
curl -X POST http://localhost:8000/ask \
  -H "Content-Type: application/json" \
  -d '{"question":"What is hybrid retrieval?","mode":"hybrid_rerank"}'
```

## Docker Compose

```bash
docker compose up --build api
```

Run evaluation in a one-off container:

```bash
docker compose --profile eval run --rm eval
```

Or start the full default stack:

```bash
docker compose --profile eval up --build
```

## Evaluation and regression gate

```bash
python -m eval.run_eval --dataset data/eval_dataset.json --output reports
python -m eval.check_regression \
  --current reports/eval_report.json \
  --baseline eval/baseline.json \
  --thresholds eval/thresholds.json
```

`eval/baseline.json` is a checked-in, accepted reference. It is deliberately
separate from a report generated on the current machine. Do not automatically
overwrite the baseline on every PR. Update it only after reviewing an intentional
quality improvement and its trade-offs.

The CI workflow evaluates a small subset (`data/ci_eval_dataset.json`) on every
pull request and fails if any configured metric drops below its baseline by
more than the allowed tolerance.

## Metrics and caveats

- Precision@K = relevant retrieved documents / K.
- Recall@K = relevant retrieved documents / all known relevant documents.
- MRR = mean reciprocal rank of the first relevant result.
- Faithfulness proxy = answer-token coverage by retrieved context.
- Relevance proxy = question-token coverage by answer.
- Correctness proxy = token F1 against a human-written reference answer.

The three answer metrics here are transparent lexical proxies, not substitutes
for human review or a calibrated LLM judge. A production evaluation should use
human-labelled examples, multiple answer judges, citation checks, and
task-specific safety/guardrail metrics. The dataset's `relevant_doc_ids` and
`reference_answer` values are ground truth labels and should be curated by you.

## Day 19 integration checklist

1. Identify the Day 19 function that accepts a user query.
2. Identify the dense retriever and its returned document shape.
3. Add BM25 candidates and RRF fusion (or adapt `rag_core.py`).
4. Pass the selected context through your existing Day 19 input/output guards.
5. Keep guardrail-blocked outputs in the evaluation dataset and report the
   guardrail outcome separately; never count a blocked unsafe answer as a
   successful grounded answer.
6. Replace the reference answer function with your actual LLM generation call.
7. Preserve deterministic evaluation settings (temperature 0, fixed dataset,
   pinned dependencies/model revisions where practical).

## Suggested Day 20 acceptance criteria

- [ ] Evaluation runs from a clean checkout.
- [ ] Report contains retrieval and answer metrics for all three modes.
- [ ] Hybrid and reranked modes are compared with dense baseline.
- [ ] CI runs a small subset on every PR.
- [ ] CI fails on a deliberately lowered metric.
- [ ] Docker Compose starts the API and can run evaluation.
- [ ] Day 19 guardrails are called before returning an answer.
