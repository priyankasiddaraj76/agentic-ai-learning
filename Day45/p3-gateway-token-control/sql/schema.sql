
CREATE TABLE IF NOT EXISTS public.p3_audit_events (
    id BIGSERIAL PRIMARY KEY,
    request_id UUID NOT NULL,
    user_id TEXT NOT NULL,
    route TEXT NOT NULL,
    outcome TEXT NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_p3_audit_request
    ON public.p3_audit_events(request_id);

CREATE INDEX IF NOT EXISTS idx_p3_audit_user_created
    ON public.p3_audit_events(user_id, created_at DESC);
