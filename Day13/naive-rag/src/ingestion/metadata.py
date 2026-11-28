from pathlib import Path

def build_document_metadata(filename: str, pdf_metadata: dict, source_url: str | None=None,
                            publisher: str | None=None, document_type: str = "regulatory_guidance",
                            publication_date: str | None=None, effective_date: str | None=None,
                            updated_date: str | None=None) -> dict:
    return {
        "title": (
            pdf_metadata.get("pdf_title")
            or Path(filename).stem
        ),
        "source_url": source_url,
        "publisher": publisher,
        "document_type": document_type,
        "publication_date": publication_date,
        "effective_date": effective_date,
        "updated_date": updated_date,
        "page_count": pdf_metadata["page_count"],
    }