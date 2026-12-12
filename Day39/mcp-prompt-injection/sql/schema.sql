CREATE TABLE IF NOT EXISTS public.exception_action_keys (
    idempotency_key TEXT PRIMARY KEY,
    action_name TEXT NOT NULL,
    exception_id TEXT NOT NULL,
    request_hash TEXT NOT NULL,
    response JSONB,
    created_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS public.exception_document_requests (
    request_id BIGSERIAL PRIMARY KEY,
    exception_id TEXT NOT NULL,
    document_name TEXT NOT NULL,
    reason TEXT NOT NULL,
    requested_at TIMESTAMPTZ DEFAULT NOW(),
    status TEXT NOT NULL DEFAULT 'REQUESTED'
);

CREATE ROLE biology_mcp_writer
WITH LOGIN PASSWORD 'replace_with_a_strong_password';

GRANT CONNECT ON DATABASE vectordb
TO biology_mcp_writer;

GRANT USAGE ON SCHEMA public
TO biology_mcp_writer;

GRANT SELECT, UPDATE
ON public.biology_exceptions
TO biology_mcp_writer;

GRANT SELECT, INSERT, UPDATE
ON public.exception_action_keys
TO biology_mcp_writer;

GRANT SELECT, INSERT
ON public.exception_document_requests
TO biology_mcp_writer;

GRANT USAGE, SELECT
ON SEQUENCE public.exception_document_requests_request_id_seq
TO biology_mcp_writer;