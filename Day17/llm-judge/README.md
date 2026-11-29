# Day 17: LLM-as-a-Judge for RAG

Day 17 adds an LLM judge and human-score comparison workflow to the
computational-biology RAG project. The judge evaluates generated answers on
two separate dimensions:

- **Faithfulness**: whether factual claims are supported by retrieved context.
- **Correctness**: whether the answer matches a verified reference answer.

Each score is from 1 to 5. The judge also records explanations, unsupported
claims, and identified errors. For unanswerable questions, it checks whether
the system appropriately abstains.

## Project layout

```text
llm-judge/
  evaluation/
    abstention_metrics.py  # Abstention accuracy and answerable coverage
    answer_metrics.py      # Basic Gemini answer scoring
    compare_judges.py      # Compare human labels with judge results
    generate_questions.py  # Generate candidate questions from DB chunks
    judge_rubrics.py       # Faithfulness and correctness rubrics
    llm_judge.py           # Structured Gemini judge
    review_candidates.py   # Interactive candidate review
    run_judge.py           # Run judge over judge_samples.json
    candidate_questions.json
    golden_dataset.json
    human_labels.json
    judge_results.json
    judge_samples.json
  src/
    api/main.py            # FastAPI streaming endpoint
    conversation/          # Answer streaming and conversation helpers
    advanced_retriever.py  # Query rewrite, hybrid search, fusion, reranking
    evidence_checker.py    # Evidence sufficiency check
    rag_pipeline.py        # Retrieval, abstention, and answer generation
    ...
  Dockerfile
  requirements.txt
```

## Evaluation workflow

1. Prepare or generate RAG question candidates.
2. Review candidates and maintain the golden question dataset.
3. Prepare `evaluation/judge_samples.json` with the question, question type,
   retrieved context, generated answer, and reference answer.
4. Run the LLM judge. It writes structured scores to
   `evaluation/judge_results.json`.
5. Add human ratings to `evaluation/human_labels.json` using matching
   `question_id` values.
6. Compare the human and judge scores to find disagreements.

The judge evaluates faithfulness against retrieved context and correctness
against the reference answer; these should not be treated as the same score.
The comparison script reports exact agreement and mean absolute error for
both dimensions.

## Requirements and configuration

- Python 3.13 or Docker Desktop.
- A Gemini API key with access to the configured model.
- PostgreSQL with pgvector and populated `document_chunks` for the
  database-backed question generator and RAG API.
- Docker on Windows if Windows Application Control blocks PyTorch or other
  native dependencies.

Create a local `.env` file in the project root:

```dotenv
GEMINI_API_KEY=your-gemini-api-key
DATABASE_URL=postgresql://appuser:your-password@day9-postgre:5432/vectordb
EMBEDDING_MODEL=gemini-embedding-001
EMBEDDING_DIMENSION=768
```

Do not commit `.env` or share its contents. Use `EMBEDDING_DIMENSION`
(singular); that is the variable read by `src/config.py`. When running inside
Docker, use the PostgreSQL container/service name rather than `localhost`.
The example assumes the database is attached to `vector-database_default`.
The vector column dimension must match the configured embedding dimension.

## Build the Docker image

The Dockerfile installs Python dependencies. The source is mounted into the
container when it runs. In PowerShell from this project directory:

```powershell
cd "C:\path\to\agentic-ai\Day17\llm-judge"
docker build -t day17-llm-judge .
```

PyTorch and CrossEncoder model downloads can require substantial disk space.
On Windows, run model-dependent components in the Linux container rather than
trying to bypass Application Control.

## Run the streaming RAG API

```powershell
docker run --rm -it `
  -p 8007:8000 `
  --network vector-database_default `
  --mount "type=bind,source=$($PWD.Path),target=/app" `
  -w /app `
  --env-file .env `
  day17-llm-judge `
  python -m uvicorn src.api.main:app --host 0.0.0.0 --port 8000
```

Open the API docs at
[`http://127.0.0.1:8007/docs`](http://127.0.0.1:8007/docs). If host port 8007
is in use, select another host port in `-p HOST_PORT:8000`.

The API endpoint is `POST /ask/stream` and accepts a JSON request such as:

```json
{
  "question": "What does the document say about genome sequencing?"
}
```

The response is Server-Sent Events with answer text in `data:` records and
`data: [DONE]` when generation completes. The question must contain 3–2000
characters.

## Run the LLM judge

Run from the project root. This command uses the included samples and writes
the output to `evaluation/judge_results.json`:

```powershell
docker run --rm -it `
  --mount "type=bind,source=$($PWD.Path),target=/app" `
  -w /app `
  --env-file .env `
  day17-llm-judge `
  python -m evaluation.run_judge
```

The judge calls Gemini for each sample, so it makes external API requests and
may consume quota. Running with the temporary `--rm` container means the
results are written to the mounted project folder, while installed packages
remain in the built image.

Add human scores in `evaluation/human_labels.json` with fields
`question_id`, `human_faithfulness_score`, `human_correctness_score`, and
optional `human_notes`. Then compare:

```powershell
docker run --rm -it `
  --mount "type=bind,source=$($PWD.Path),target=/app" `
  -w /app `
  day17-llm-judge `
  python -m evaluation.compare_judges
```

Only IDs present in both `human_labels.json` and `judge_results.json` are
compared.

## Generate and review question candidates

The candidate generator reads chunks from PostgreSQL, calls Gemini, and
updates `evaluation/candidate_questions.json`. Run it with the database Docker
network:

```powershell
docker run --rm -it `
  --network vector-database_default `
  --mount "type=bind,source=$($PWD.Path),target=/app" `
  -w /app `
  --env-file .env `
  day17-llm-judge `
  python -m evaluation.generate_questions --limit 30
```

Use `--source "exact-source-name"` to select one source. The default limit is
30 chunks. Review candidates interactively from the project root:

```powershell
python -m evaluation.review_candidates
```

Approved candidates are appended to `evaluation/golden_dataset.json`.

## Abstention helpers

`evaluation/abstention_metrics.py` provides functions to calculate:

- **Abstention accuracy** for unanswerable questions.
- **Answerable coverage** for answerable questions.

These are metric helpers; the project does not currently include an automated
runner that evaluates the entire golden dataset and aggregates these metrics.

## Notes

- The API and evaluation tools use the pre-populated database; this project
  does not include a PDF ingestion endpoint.
- Keep human labels independent from LLM judge results to avoid biasing the
  comparison.
- Review generated candidates and judge disagreements before using scores to
  make model or pipeline decisions.