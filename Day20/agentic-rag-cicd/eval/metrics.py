import re

def tokens(text):
    return set(re.findall(r"[a-z0-9]+", text.lower()))

def precision_at_k(retrieved_ids, relevant_ids, k):
    top = retrieved_ids[:k]
    return sum(x in relevant_ids for x in top) / max(1, k)

def recall_at_k(retrieved_ids, relevant_ids, k):
    if not relevant_ids:
        return 0.0
    return sum(x in relevant_ids for x in retrieved_ids[:k]) / len(relevant_ids)

def reciprocal_rank(retrieved_ids, relevant_ids):
    for rank, doc_id in enumerate(retrieved_ids, start=1):
        if doc_id in relevant_ids:
            return 1.0 / rank
    return 0.0

def faithfulness_proxy(answer, retrieved_text):
    answer_tokens = tokens(answer)
    if not answer_tokens:
        return 0.0
    return len(answer_tokens & tokens(retrieved_text)) / len(answer_tokens)

def answer_relevance_proxy(question, answer):
    q = tokens(question)
    if not q:
        return 0.0
    return len(q & tokens(answer)) / len(q)

def token_f1(answer, reference):
    a, r = tokens(answer), tokens(reference)
    if not a or not r:
        return 0.0
    overlap = len(a & r)
    p, rec = overlap / len(a), overlap / len(r)
    return 2 * p * rec / (p + rec) if p + rec else 0.0

def mean(values):
    return sum(values) / len(values) if values else 0.0
