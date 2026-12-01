import argparse, json
from pathlib import Path
from rag_core import RAGEngine
from eval.metrics import (precision_at_k, recall_at_k, reciprocal_rank,
                          faithfulness_proxy, answer_relevance_proxy, token_f1, mean)

MODES = ["dense", "hybrid", "hybrid_rerank"]

def evaluate(dataset_path, output_dir, top_k=5, candidate_k=20):
    dataset = json.loads(Path(dataset_path).read_text(encoding="utf-8"))
    engine = RAGEngine()
    results = {}
    for mode in MODES:
        rows = []
        for item in dataset:
            docs = engine.retrieve(item["question"], mode, top_k, candidate_k)
            answer = engine.answer(item["question"], docs)
            ids = [d["id"] for d in docs]
            relevant = set(item["relevant_doc_ids"])
            context = " ".join(d["text"] for d in docs)
            rows.append({
                "question": item["question"],
                "retrieved_ids": ids,
                "answer": answer,
                "precision_at_5": precision_at_k(ids, relevant, top_k),
                "recall_at_5": recall_at_k(ids, relevant, top_k),
                "mrr": reciprocal_rank(ids, relevant),
                "faithfulness": faithfulness_proxy(answer, context),
                "answer_relevance": answer_relevance_proxy(item["question"], answer),
                "answer_correctness": token_f1(answer, item["reference_answer"])
            })
        metric_names = ["precision_at_5", "recall_at_5", "mrr", "faithfulness",
                        "answer_relevance", "answer_correctness"]
        results[mode] = {
            "num_examples": len(rows),
            "metrics": {m: round(mean([r[m] for r in rows]), 4) for m in metric_names},
            "examples": rows
        }

    # Add absolute deltas relative to dense retrieval.
    base = results["dense"]["metrics"]
    for mode in MODES:
        results[mode]["delta_vs_dense"] = {
            key: round(value - base[key], 4)
            for key, value in results[mode]["metrics"].items()
        }

    report = {
        "dataset": str(dataset_path),
        "num_examples": len(dataset),
        "k": top_k,
        "modes": results
    }
    out = Path(output_dir)
    out.mkdir(parents=True, exist_ok=True)
    (out / "eval_report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    lines = ["# RAG Evaluation Report", "", f"- Dataset: `{dataset_path}`",
             f"- Examples: {len(dataset)}", f"- K: {top_k}", "",
             "| Mode | Precision@5 | Recall@5 | MRR | Faithfulness | Relevance | Correctness |",
             "|---|---:|---:|---:|---:|---:|---:|"]
    for mode in MODES:
        m = results[mode]["metrics"]
        lines.append("| " + " | ".join([mode] + [f"{m[x]:.4f}" for x in
            ["precision_at_5","recall_at_5","mrr","faithfulness","answer_relevance","answer_correctness"]]) + " |")
    lines += ["", "## Delta vs dense baseline", "",
              "| Mode | Precision@5 | Recall@5 | MRR | Faithfulness | Relevance | Correctness |",
              "|---|---:|---:|---:|---:|---:|---:|"]
    for mode in ["hybrid", "hybrid_rerank"]:
        d = results[mode]["delta_vs_dense"]
        lines.append("| " + " | ".join([mode] + [f"{d[x]:+.4f}" for x in
            ["precision_at_5","recall_at_5","mrr","faithfulness","answer_relevance","answer_correctness"]]) + " |")
    lines += ["", "> Answer metrics are lexical proxies, not semantic or human-judged scores."]
    (out / "eval_report.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines[:12]))
    return report

if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--dataset", default="data/eval_dataset.json")
    p.add_argument("--output", default="reports")
    p.add_argument("--k", type=int, default=5)
    p.add_argument("--candidate-k", type=int, default=20)
    a = p.parse_args()
    evaluate(a.dataset, a.output, a.k, a.candidate_k)
