
# src/retrieval.py

from typing import Literal

from src.repository import repository
from src.embeddings import generate_embeddings


RetrievalMode = Literal[
    "vector",
    "fulltext",
    "hybrid",
]


class RetrievalPipeline:
    """
    Implements vector, full-text, and hybrid retrieval.
    """

    def __init__(
        self,
        top_k: int = 5,
        candidate_k: int = 20,
        rrf_constant: int = 60,
    ):

        self.top_k = top_k
        self.candidate_k = candidate_k
        self.rrf_constant = rrf_constant

    # --------------------------------------------------
    # 1. Generate Query Embedding
    # --------------------------------------------------

    @staticmethod
    def generate_query_embedding(
        question: str,
    ) -> list[float]:
        """
        Generate an embedding for the user's question.

        Uses the existing Gemini embedding module.
        """

        embeddings = generate_embeddings(
            [question]
        )

        if not embeddings:
            raise ValueError(
                "Query embedding generation returned no result."
            )

        return embeddings[0]

    # --------------------------------------------------
    # 2. Vector Search
    # --------------------------------------------------

    def vector_search(
        self,
        question: str,
    ) -> list[dict]:

        query_embedding = (
            self.generate_query_embedding(question)
        )

        return repository.vector_search(
            query_embedding=query_embedding,
            top_k=self.candidate_k,
        )

    # --------------------------------------------------
    # 3. Full-Text Search
    # --------------------------------------------------

    def fulltext_search(
        self,
        question: str,
    ) -> list[dict]:

        return repository.fulltext_search(
            query=question,
            top_k=self.candidate_k,
        )

    # --------------------------------------------------
    # 4. Reciprocal Rank Fusion
    # --------------------------------------------------

    def reciprocal_rank_fusion(
        self,
        result_lists: list[list[dict]],
    ) -> list[dict]:
        """
        Combine rankings from multiple retrieval systems.
        """

        fused_results = {}

        for results in result_lists:

            for rank, result in enumerate(
                results,
                start=1,
            ):

                chunk_id = result["chunk_id"]

                if chunk_id not in fused_results:

                    fused_results[chunk_id] = {
                        **result,
                        "score": 0.0,
                    }

                fused_results[chunk_id]["score"] += (
                    1.0 / (
                        self.rrf_constant + rank
                    )
                )

        ranked_results = sorted(
            fused_results.values(),
            key=lambda item: item["score"],
            reverse=True,
        )

        return ranked_results

    # --------------------------------------------------
    # 5. Hybrid Search
    # --------------------------------------------------

    def hybrid_search(
        self,
        question: str,
    ) -> list[dict]:
        """
        Combine vector and full-text search using RRF.
        """

        vector_results = self.vector_search(
            question
        )

        fulltext_results = self.fulltext_search(
            question
        )

        fused_results = self.reciprocal_rank_fusion(
            [
                vector_results,
                fulltext_results,
            ]
        )

        return fused_results[:self.top_k]

    # --------------------------------------------------
    # 6. Main Retrieval Function
    # --------------------------------------------------

    def retrieve(
        self,
        question: str,
        mode: RetrievalMode = "hybrid",
    ) -> list[dict]:
        """
        Entry point used by the RAG pipeline
        and Day 33 policy lookup tool.
        """

        if not question or not question.strip():
            raise ValueError(
                "Question cannot be empty."
            )

        if mode == "vector":

            results = self.vector_search(
                question
            )

        elif mode == "fulltext":

            results = self.fulltext_search(
                question
            )

        elif mode == "hybrid":

            results = self.hybrid_search(
                question
            )

        else:

            raise ValueError(
                f"Unsupported retrieval mode: {mode}"
            )

        # Normalize output for downstream modules.
        normalized_results = []

        for result in results[:self.top_k]:

            normalized_results.append(
                {
                    "chunk_id": result["chunk_id"],
                    "document_id": result["document_id"],
                    "content": result["content"],
                    "source": result["source"],
                    "document_title": result["document_title"],
                    "page": result["page_number"],
                    "chunk_index": result["chunk_index"],
                    "score": float(result["score"]),
                }
            )

        return normalized_results


# ------------------------------------------------------
# Singleton Retrieval Pipeline
# ------------------------------------------------------

retrieval_pipeline = RetrievalPipeline()


def retrieve(
    question: str,
    mode: RetrievalMode = "hybrid",
) -> list[dict]:
    """
    Public function used by other modules.
    """

    return retrieval_pipeline.retrieve(
        question=question,
        mode=mode,
    )


if __name__ == "__main__":

    question = (
        "What is the importance of read quality assessment?"
    )

    results = retrieve(
        question=question,
        mode="hybrid",
    )

    for result in results:

        print("\n-----------------------------")

        print("Chunk ID:", result["chunk_id"])
        print("Source:", result["source"])
        print("Page:", result["page"])
        print("Score:", result["score"])
        print("Content:", result["content"])
