-- to create roles and grant privileges
CREATE ROLE biology_mcp_reader
WITH LOGIN PASSWORD 'replace_with_a_strong_password';

GRANT CONNECT ON DATABASE vectordb
TO biology_mcp_reader;

GRANT USAGE ON SCHEMA public
TO biology_mcp_reader;

GRANT SELECT ON TABLE public.biology_exceptions
TO biology_mcp_reader;