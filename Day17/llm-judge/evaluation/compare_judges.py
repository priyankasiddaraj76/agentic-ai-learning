import json

from pathlib import Path


HUMAN_FILE = Path("evaluation/human_labels.json")

JUDGE_FILE = Path("evaluation/judge_results.json")

def load_json(path):
    with open(path, encoding="utf-8") as file:
        return json.load(file)

def compare_scores():
    human_labels = load_json(HUMAN_FILE)
    judge_results = load_json(JUDGE_FILE)

    human_by_id = {
        item["question_id"]: item for item in human_labels
    }

    judge_by_id = {
        item["question_id"]: item
        for item in judge_results
    }

    faithfulness_errors = []
    correctness_errors = []

    print("\n========== HUMAN VS LLM JUDGE ==========\n")

    for question_id, human in human_by_id.items():
        judge = judge_by_id.get(question_id)

        if judge is None:
            print(f"Missing judge result for {question_id}")
            continue

        human_f = human["human_faithfulness_score"]
        judge_f = judge["faithfulness_score"]

        human_c = human["human_correctness_score"]
        judge_c = judge["correctness_score"]

        f_error = abs(human_f - judge_f)
        c_error = abs(human_c - judge_c)

        faithfulness_errors.append(f_error)
        correctness_errors.append(c_error)

        print(f"\nQuestion: {question_id}")

        print(
            f"Faithfulness: Human={human_f}, "
            f"LLM={judge_f}, Difference={f_error}"
        )

        print(
            f"Correctness: Human={human_c}, "
            f"LLM={judge_c}, Difference={c_error}"
        )

        if f_error > 1 or c_error > 1:
            print("REVIEW: Significant disagreement")

    if not faithfulness_errors:
        print("No matching examples to compare.")
        return

    mean_f_error = (
        sum(faithfulness_errors) / len(faithfulness_errors)
    )

    mean_c_error = (
        sum(correctness_errors) / len(correctness_errors)
    )

    f_exact = sum(
        error == 0 for error in faithfulness_errors
    )

    c_exact = sum(
        error == 0 for error in correctness_errors
    )

    print("\n========== SUMMARY ==========")

    print(
        "Faithfulness exact agreement:",
        f"{f_exact}/{len(faithfulness_errors)}"
    )

    print(
        "Correctness exact agreement:",
        f"{c_exact}/{len(correctness_errors)}"
    )

    print(
        "Faithfulness mean absolute error:",
        round(mean_f_error, 2)
    )

    print(
        "Correctness mean absolute error:",
        round(mean_c_error, 2)
    )


if __name__ == "__main__":
    compare_scores()