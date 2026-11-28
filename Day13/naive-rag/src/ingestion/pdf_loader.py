from pathlib import Path
from pypdf import PdfReader

def extract_pdf_pages(file_path: str) -> list[dict]:
    reader = PdfReader(file_path)

    if reader.is_encrypted:
        raise ValueError("Encrypted PDFs are not supported")

    pages=[]

    for page_number, page in enumerate(reader.pages, start=1):
        text = page.extract_text() or ""

        if text.strip():
            pages.append({
                "page_number": page_number,
                "content": text.strip()
            })

    if not pages:
        raise ValueError("No extractable text found. This may be a scanned PDF.")

    return pages

def extract_pdf_metadata(file_path: str) -> dict:
    reader = PdfReader(file_path)
    metadata = reader.metadata

    return {
        "pdf_title": metadata.title if metadata else None,
        "pdf_author": metadata.author if metadata else None,
        "page_count": len(reader.pages)
    }