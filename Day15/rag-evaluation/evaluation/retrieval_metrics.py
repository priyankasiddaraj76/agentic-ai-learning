def recall_at_k(retrieved_ids: list[str], relevant_ids: list[str], k: int=5) -> float:
    """
    Fraction of all relevant chunks found in top K results.
    """
    relevant = set(relevant_ids)
    if not relevant:
        return 0.0

    retrieved = set(retrieved_ids[:k])

    found = relevant.intersection(retrieved)
    return len(found)/len(relevant)

def reciprocal_rank(retrieved_ids: list[str], relevant_ids: list[str]) -> float:
    """
    Reciprocal rank of the first relevant result.
    """
    relevant = set(relevant_ids)
    if not relevant:
        return 0.0

    for rank, chunk_id in enumerate(retrieved_ids, start=1):
        if chunk_id in relevant:
            return 1.0/rank

    return 0.0

def mean_reciprocal_rank(all_retrieved_ids: list[list[str]], all_relevant_ids: list[list[str]]) -> float:
    if not all_retrieved_ids:
        return 0.0

    scores = []

    for retrived, relevant in zip(all_retrieved_ids, all_relevant_ids):
        scores.append(reciprocal_rank(retrived, relevant))

    return sum(scores)/len(scores)

def mean_recall_at_k(all_retrieved_ids: list[list[str]], all_relevant_ids: list[list[str]], k: int=5) -> float:
    if not all_retrieved_ids:
        return 0.0

    scores = []

    for retrived, relevant in zip(all_retrieved_ids, all_relevant_ids):
            scores.append(recall_at_k(retrived, relevant, k))

    return sum(scores)/len(scores)