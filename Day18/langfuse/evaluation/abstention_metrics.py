def is_abstention(answer: str) -> bool:

    abstention_phrases = [
        "i don't know",
        "not available in the documents",
        "cannot determine from the provided context",
        "insufficient information"
    ]

    normalized = answer.lower()

    return any(
        phrase in normalized
        for phrase in abstention_phrases
    )

def abstention_accuracy(results: list[dict]) -> float:

    unanswerable = [
        item for item in results
        if item["question_type"] == "unanswerable"
    ]

    if not unanswerable:
        return 0.0

    correct = sum(
        is_abstention(item["generated_answer"])
        for item in unanswerable
    )

    return correct / len(unanswerable)

def answerable_coverage(results: list[dict]) -> float:

    answerable = [
        item for item in results
        if item["question_type"] == "answerable"
    ]

    if not answerable:
        return 0.0

    answered = sum(
        not is_abstention(item["generated_answer"])
        for item in answerable
    )

    return answered / len(answerable)