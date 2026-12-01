from eval.metrics import precision_at_k, recall_at_k, reciprocal_rank, token_f1

def test_precision_recall():
    retrieved = ["a", "x", "b"]
    relevant = {"a", "b", "c"}
    assert precision_at_k(retrieved, relevant, 3) == 2/3
    assert recall_at_k(retrieved, relevant, 3) == 2/3

def test_mrr():
    assert reciprocal_rank(["x", "b", "a"], {"a", "b"}) == 0.5

def test_token_f1():
    assert 0 < token_f1("hybrid retrieval combines dense and sparse", "hybrid retrieval combines dense and sparse search") < 1
