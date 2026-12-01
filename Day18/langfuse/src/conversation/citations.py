def build_citations(chunks: list[dict]) -> list[dict]:
    citations = []
    seen = set()

    for index, chunk in enumerate(chunks, start=1):
        key = (str(chunk.get("document_id")), chunk.get("page_number"))

        if key in seen:
            continue

        seen.add(key)

        citations.append({
            "number": index,
            "document_id": str(chunk.get("document_id", "")),
            "chunk_id": str(chunk.get("chunk_id", "")),
            "title": chunk.get("title", "Unknown document"),
            "page_number": chunk.get("page_number"),
            "source_url": chunk.get("source_url")
        })

    return citations