
# src/policy_lookup.py

from typing import Any

from langchain.tools import tool

from src.retrieval import retrieve


class PolicyLookupService:
    """
    Provides policy/reference lookup using the existing P1 RAG system.

    It does not generate policy content. It retrieves evidence
    from the existing computational-biology document corpus.
    """

    def __init__(self, default_top_k: int = 5):
        self.default_top_k = default_top_k

    @staticmethod
    def _get_value(
        item: Any,
        key: str,
        default: Any = None,
    ):
        """Read a field from either a dictionary or an object."""

        if isinstance(item, dict):
            return item.get(key, default)

        return getattr(item, key, default)

    @classmethod
    def _normalize_chunk(cls, chunk: Any) -> dict:
        """
        Normalize retrieved chunks into a consistent format.

        Supports dictionary-based results and Document-like objects.
        """

        metadata = cls._get_value(
            chunk,
            "metadata",
            {},
        ) or {}

        def get_field(*names, default=None):
            for name in names:
                value = cls._get_value(chunk, name)

                if value is None:
                    value = cls._get_value(metadata, name)

                if value is not None:
                    return value

            return default

        chunk_id = get_field(
            "chunk_id",
            "id",
        )

        source = get_field(
            "source",
            "file_name",
            "filename",
        )

        page = get_field(
            "page",
            "page_number",
        )

        content = get_field(
            "content",
            "page_content",
            "text",
        )

        if not content:
            content = ""

        # Build a citation only from metadata actually returned
        # by the retrieval system.
        citation_parts = []

        if source:
            citation_parts.append(str(source))

        if page is not None:
            citation_parts.append(f"p. {page}")

        if chunk_id:
            citation_parts.append(f"chunk_id: {chunk_id}")

        citation = (
            ", ".join(citation_parts)
            if citation_parts
            else "Citation metadata unavailable"
        )

        return {
            "chunk_id": chunk_id,
            "source": source,
            "page": page,
            "content": str(content),
            "citation": citation,
        }

    @staticmethod
    def _extract_chunks(results: Any) -> list:
        """
        Accept common retrieval result shapes.
        """

        if results is None:
            return []

        if isinstance(results, list):
            return results

        if isinstance(results, tuple):
            return list(results)

        if isinstance(results, dict):
            for key in ("chunks", "results", "documents"):
                if isinstance(results.get(key), list):
                    return results[key]

        return [results]

    def lookup(
        self,
        query: str,
        top_k: int | None = None,
    ) -> dict:
        """
        Search the P1 computational-biology corpus.
        """

        if not query or not query.strip():
            raise ValueError("Query cannot be empty.")

        if top_k is None:
            top_k = self.default_top_k

        if not isinstance(top_k, int) or not 1 <= top_k <= 10:
            raise ValueError("top_k must be an integer from 1 to 10.")

        # Reuse the existing P1 hybrid retrieval implementation.
        results = retrieve(
            question=query,
            mode="hybrid",
        )

        raw_chunks = self._extract_chunks(results)

        normalized_chunks = [
            self._normalize_chunk(chunk)
            for chunk in raw_chunks[:top_k]
        ]

        # Discard empty results.
        evidence = [
            chunk
            for chunk in normalized_chunks
            if chunk["content"].strip()
        ]

        if not evidence:
            return {
                "status": "no_evidence",
                "query": query,
                "message": (
                    "No supporting evidence was found "
                    "in the P1 document corpus."
                ),
                "evidence": [],
                "citations": [],
            }

        citations = [
            chunk["citation"]
            for chunk in evidence
            if chunk["chunk_id"] is not None
        ]

        return {
            "status": "success",
            "query": query,
            "evidence_count": len(evidence),
            "evidence": evidence,
            "citations": citations,
        }


def create_policy_lookup_tool(
    service: PolicyLookupService | None = None,
):
    """
    Convert the lookup service into a LangChain tool.
    """

    lookup_service = service or PolicyLookupService()

    @tool("lookup_policy")
    def lookup_policy(
        query: str,
        top_k: int = 5,
    ) -> dict:
        """
        Search the P1 computational-biology reference corpus
        for evidence relevant to a policy or investigation question.

        Use this tool when investigating an exception and you need
        supporting information from the indexed documents.

        Args:
            query: Specific question about the exception or procedure.
            top_k: Maximum number of supporting chunks to retrieve.
        """

        return lookup_service.lookup(
            query=query,
            top_k=top_k,
        )

    return lookup_policy
