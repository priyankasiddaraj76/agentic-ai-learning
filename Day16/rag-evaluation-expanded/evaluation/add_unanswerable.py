import json

from pathlib import Path

DATASET_FILE = Path(
    "evaluation/golden_dataset.json"
)

UNANSWERABLE_QUESTIONS = [
    "What was the exact number of GDPR violations reported by Company ABC in 2025?",
    "What is the current share price of a particular bank?",
    "Which employee approved a specific bank transaction yesterday?",
    "What will RBI announce in its next monetary policy meeting?",
    "How many complaints did a specific bank receive last month?",
    "What is the exact internal risk score assigned to a particular customer?",
    "What was the amount of a particular company's regulatory fine if it is not mentioned in the documents?",
    "Which regulator will issue the next circular, and on what date?",
    "What is the personal email address of a specific RBI officer?",
    "What is the current capital adequacy ratio of a bank not covered by the uploaded reports?"
]

def add_unanswerable_questions():

    with open(DATASET_FILE, encoding="utf-8") as file:
        dataset = json.load(file)

    for question in UNANSWERABLE_QUESTIONS:

        dataset.append({
            "question_id": "",
            "question": question,
            "question_type": "unanswerable",
            "reference_answer": None,
            "relevant_chunk_ids": [],
            "source": None,
            "page_numbers": [],
            "expected_behavior": "abstain",
            "review_status": "candidate"
        })

    for index, item in enumerate(dataset, start=1):
        item["question_id"] = f"Q{index:03}"

    with open(DATASET_FILE, "w", encoding="utf-8") as file:
        json.dump(
            dataset,
            file,
            indent=4,
            ensure_ascii=False
        )

    print(f"Dataset now contains {len(dataset)} questions.")


if __name__ == "__main__":
    add_unanswerable_questions()