CREATE TABLE IF NOT EXISTS documents (
    id UUID PRIMARY KEY,
    source_key TEXT UNIQUE NOT NULL,
    title TEXT NOT NULL,
    source_url TEXT,
    publisher TEXT,
    document_type TEXT,
    publication_date DATE,
    effective_date DATE,
    updated_date DATE,
    version_hash TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'active',
    created_at TIMESTAMPTZ DEFAULT NOW(),
    ingested_at TIMESTAMPTZ DEFAULT NOW()
);

ALTER TABLE document_chunks
ADD COLUMN IF NOT EXISTS document_id UUID
    REFERENCES documents(id) ON DELETE CASCADE,
ADD COLUMN IF NOT EXISTS page_number INTEGER,
ADD COLUMN IF NOT EXISTS section TEXT,
ADD COLUMN IF NOT EXISTS chunk_index INTEGER,
ADD COLUMN IF NOT EXISTS content_hash TEXT;