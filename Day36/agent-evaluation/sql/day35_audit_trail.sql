
CREATE TABLE IF NOT EXISTS public.p2_audit_events (
    event_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),

    thread_id TEXT NOT NULL,
    exception_id TEXT NOT NULL,

    event_type TEXT NOT NULL,
    component TEXT NOT NULL,
    actor TEXT,

    action TEXT,
    outcome TEXT,

    details JSONB NOT NULL DEFAULT '{}'::jsonb,

    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_p2_audit_thread
ON public.p2_audit_events(thread_id, created_at);

CREATE INDEX IF NOT EXISTS idx_p2_audit_exception
ON public.p2_audit_events(exception_id, created_at);

CREATE INDEX IF NOT EXISTS idx_p2_audit_event_type
ON public.p2_audit_events(event_type);

-- The application should append events, not edit or delete history.
-- Run these grants as the appropriate database administrator.
GRANT SELECT, INSERT ON public.p2_audit_events TO appuser;

REVOKE UPDATE, DELETE, TRUNCATE
ON public.p2_audit_events FROM appuser;
