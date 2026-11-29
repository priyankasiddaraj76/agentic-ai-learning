import json
from pathlib import Path

from src.advanced_retriever import advanced_search
from src.conversation.streaming_generator import stream_answer
from evaluation.retrieval_metrics import (mean_recall_at_k, mean_reciprocal_rank)
from evaluation.answer_metrics import evaluate_answer

DATASET_PATH = Path("evaluation/golden_dataset.json")
TOP_K = 5

def load_dataset():
    with open(DATASET_PATH, "r", encoding="utf-8") as file:
        return json.load(file)

def run_evaluation():
    dataset = load_dataset()

    all_retrieved_ids = []
    all_relevant_ids = []

    faithfulness_scores = []
    relevance_scores = []

    for item in dataset:
        question = item["question"]
        print(f"\nEvaluating {item['question_id']}: {question}")

        # 1. Retrieve chunks.
        chunks = advanced_search(question)

        chunks = chunks[:TOP_K]

        retrieved_ids = [str(chunk["id"]) for chunk in chunks]
        relevant_ids = [str(chunk_id) for chunk_id in item["relevant_chunk_ids"]]

        all_retrieved_ids.append(retrieved_ids)
        all_relevant_ids.append(relevant_ids)

        # 2. Generate answer.
        answer = "".join(stream_answer(question, chunks))

        # 3. Prepare retrieved context.
        context = "\n\n".join(chunk["context"] for chunk in chunks)

        # 4. Evaluate answer.
        scores = evaluate_answer(question, answer, context)

        faithfulness_scores.append(scores["faithfulness_score"])
        relevance_scores.append(scores["relevance_score"])

        print("Retrieved IDs:", retrieved_ids)
        print("Faithfulness:", scores["faithfulness_score"])
        print("Relevance:", scores["relevance_score"])

    # 5. Aggregate results.
    recall = mean_recall_at_k(all_retrieved_ids, all_relevant_ids, k=TOP_K)
    mrr = mean_reciprocal_rank(all_retrieved_ids, all_relevant_ids)

    avg_faithfulness = sum(faithfulness_scores) / len(faithfulness_scores) if faithfulness_scores else 0
    avg_relevance = sum(relevance_scores)/len(relevance_scores) if relevance_scores else 0

    print("\n========== EVALUATION RESULTS ==========")
    print(f"Questions evaluated: {len(dataset)}")
    print(f"Recall@{TOP_K}: {recall:.3f}")
    print(f"MRR: {mrr:.3f}")
    print(f"Average faithfulness: {avg_faithfulness:.2f}/5")
    print(f"Average relevance: {avg_relevance:.2f}/5")

if __name__ == "__main__":
    run_evaluation()
