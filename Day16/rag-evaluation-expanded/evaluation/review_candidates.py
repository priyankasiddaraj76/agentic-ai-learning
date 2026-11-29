import json
from pathlib import Path

CANDIDATE_FILE = Path("evaluation/candidate_questions.json")
OUTPUT_FILE = Path("evaluation/golden_dataset.json")

def load_candidates():
    with open(CANDIDATE_FILE, encoding="utf-8") as file:
        return json.load(file)

def review_candidates():
    candidates = load_candidates()
    approved = []

    for index, candidate in enumerate(candidates, start=1):
        print("\n" + "=" * 60)

        print(f"Candidate {index}")
        print("Question:", candidate["question"])
        print("Draft answer:", candidate["draft_answer"])

        print("Chunk IDs:", candidate["relevant_chunk_ids"] )

        print("Source:", candidate["source"])
        print("Pages:", candidate["page_numbers"])

        decision = input(
            "\nApprove this question? (y/n): "
        ).strip().lower()

        if decision != "y":
            print("Rejected.")
            continue

        # Review and correct the generated values.
        question = input(
            "Final question (Enter to keep): "
        ).strip()

        answer = input(
            "Verified reference answer (Enter to keep draft): "
        ).strip()

        chunk_ids = input(
            "Verified chunk IDs, comma-separated (Enter to keep): "
        ).strip()

        if question:
            candidate["question"] = question

        if answer:
            candidate["draft_answer"] = answer

        if chunk_ids:
            candidate["relevant_chunk_ids"] = [
                value.strip()
                for value in chunk_ids.split(",")
                if value.strip()
            ]

        approved.append({
            "question_id": f"Q{len(approved) + 1:03}",
            "question": candidate["question"],
            "question_type": "answerable",
            "reference_answer": candidate["draft_answer"],
            "relevant_chunk_ids": candidate["relevant_chunk_ids"],
            "source": candidate["source"],
            "page_numbers": candidate["page_numbers"],
            "expected_behavior": "answer_with_citations",
            "review_status": "approved"
        })

    existing = []

    if OUTPUT_FILE.exists():
        with open(OUTPUT_FILE, encoding="utf-8") as file:
            existing = json.load(file)

    # Avoid overwriting the 20 questions from Day 15.
    existing.extend(approved)

    # Renumber all questions.
    for index, question in enumerate(existing, start=1):
        question["question_id"] = f"Q{index:03}"

    with open(OUTPUT_FILE, "w", encoding="utf-8") as file:
        json.dump(
            existing,
            file,
            indent=4,
            ensure_ascii=False
        )

    print(
        f"\nSaved {len(approved)} newly approved questions."
    )

    print(
        f"Total dataset size: {len(existing)}"
    )

if __name__ == "__main__":
    review_candidates()