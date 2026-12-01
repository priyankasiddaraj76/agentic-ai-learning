import json

from pathlib import Path

from evaluation.llm_judge import evaluate_with_llm_judge


INPUT_FILE = Path("evaluation/judge_samples.json")

OUTPUT_FILE = Path("evaluation/judge_results.json")

def run_judge():
    with open(INPUT_FILE, encoding="utf-8") as file:
        samples = json.load(file)

    results = []

    for sample in samples:

        print(
            f"\nEvaluating {sample['question_id']}..."
        )

        result = evaluate_with_llm_judge(
            question=sample["question"],
            answer=sample["generated_answer"],
            retrieved_context=sample["retrieved_context"],
            reference_answer=sample["reference_answer"],
            question_type=sample["question_type"]
        )

        results.append({
            "question_id": sample["question_id"],
            **result
        })

        print(
            "Faithfulness:",
            result["faithfulness_score"]
        )

        print(
            "Correctness:",
            result["correctness_score"]
        )

    with open(OUTPUT_FILE, "w", encoding="utf-8") as file:

        json.dump(
            results,
            file,
            indent=4,
            ensure_ascii=False
        )

    print(
        f"\nSaved judge results for {len(results)} examples."
    )

if __name__ == "__main__":
    run_judge()