-- Day 28: Computational Biology Exception Handling
-- Creates a dedicated mock table and inserts 200 deterministic synthetic exceptions.
-- Safe to rerun: stable exception IDs are upserted.
-- No real patient, donor, or research-participant data is included.

CREATE TABLE IF NOT EXISTS biology_exceptions (
    exception_id       TEXT PRIMARY KEY,
    project_id         TEXT NOT NULL,
    sample_id          TEXT,
    pipeline_run_id    TEXT NOT NULL,
    exception_type     TEXT NOT NULL,
    pipeline_stage     TEXT NOT NULL,
    severity           TEXT NOT NULL CHECK (severity IN ('LOW', 'MEDIUM', 'HIGH', 'CRITICAL')),
    status             TEXT NOT NULL CHECK (
        status IN (
            'OPEN', 'TRIAGED', 'INVESTIGATING',
            'AWAITING_APPROVAL', 'RESOLVED', 'CLOSED', 'FAILED'
        )
    ),
    observed_value     TEXT,
    expected_range     TEXT,
    description        TEXT NOT NULL,
    detected_at        TIMESTAMPTZ NOT NULL,
    assigned_agent     TEXT,
    approval_required  BOOLEAN NOT NULL DEFAULT FALSE,
    retry_count        INTEGER NOT NULL DEFAULT 0 CHECK (retry_count >= 0),
    resolution         TEXT,
    metadata           JSONB NOT NULL DEFAULT '{}'::jsonb,
    created_at         TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at         TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_biology_exceptions_status
    ON biology_exceptions(status);

CREATE INDEX IF NOT EXISTS idx_biology_exceptions_severity
    ON biology_exceptions(severity);

CREATE INDEX IF NOT EXISTS idx_biology_exceptions_type
    ON biology_exceptions(exception_type);

CREATE INDEX IF NOT EXISTS idx_biology_exceptions_detected_at
    ON biology_exceptions(detected_at DESC);

CREATE INDEX IF NOT EXISTS idx_biology_exceptions_project
    ON biology_exceptions(project_id);

WITH exception_catalog AS (
    SELECT *
    FROM (VALUES
        (1, 'FASTQ_CORRUPT', 'FASTQ_INGESTION', 'HIGH',
         'FASTQ parser failed: unexpected end of file',
         'Valid gzip-compressed FASTQ with complete four-line records',
         'File validation failed: truncated or malformed FASTQ content'),
        (2, 'CHECKSUM_MISMATCH', 'FASTQ_INGESTION', 'CRITICAL',
         'SHA-256 checksum differs from the submitted manifest',
         'Observed SHA-256 must equal manifest SHA-256',
         'Integrity check failed; file may have changed during transfer'),
        (3, 'LOW_READ_QUALITY', 'QUALITY_CONTROL', 'HIGH',
         'Mean Phred quality below configured assay threshold',
         'Mean Phred quality >= 30 (illustrative threshold)',
         'QC detected lower-than-expected base-call quality'),
        (4, 'LOW_ALIGNMENT_RATE', 'READ_ALIGNMENT', 'HIGH',
         'Fraction of reads aligned to the reference is below target',
         'Alignment rate >= 80% (illustrative threshold)',
         'A low fraction of reads aligned; investigate reference and sample quality'),
        (5, 'SAMPLE_METADATA_MISMATCH', 'SAMPLE_REGISTRATION', 'CRITICAL',
         'Sample identifier in file metadata does not match manifest',
         'File sample ID must exactly match registered sample ID',
         'Sample identity fields disagree between metadata sources'),
        (6, 'CONTAMINATION_FLAG', 'QUALITY_CONTROL', 'CRITICAL',
         'Unexpected taxonomic signal exceeds configured contamination rule',
         'Unexpected organism signal below assay-specific threshold',
         'Contamination screening flagged an unexpected organism signal'),
        (7, 'REFERENCE_MISMATCH', 'READ_ALIGNMENT', 'CRITICAL',
         'Reference genome build differs from project configuration',
         'Reference build must match the approved project reference',
         'Pipeline reference identifier does not match project configuration'),
        (8, 'LOW_COVERAGE', 'COVERAGE_ANALYSIS', 'MEDIUM',
         'Mean sequencing depth is below the project target',
         'Mean depth >= project-specific target',
         'Coverage report indicates insufficient sequencing depth'),
        (9, 'DUPLICATE_SAMPLE', 'SAMPLE_REGISTRATION', 'MEDIUM',
         'Potential duplicate sample identifier detected',
         'Sample identifier must be unique within the project',
         'A duplicate sample record or repeated upload was detected'),
        (10, 'MISSING_METADATA', 'SAMPLE_REGISTRATION', 'MEDIUM',
         'One or more required metadata fields are missing',
         'Required fields must be present before pipeline execution',
         'Sample metadata validation found missing required fields'),
        (11, 'PIPELINE_TIMEOUT', 'PIPELINE_EXECUTION', 'MEDIUM',
         'Pipeline stage exceeded its configured execution timeout',
         'Stage runtime must remain within configured timeout',
         'Pipeline stage did not finish within the allowed execution window'),
        (12, 'VARIANT_CALLING_FAILURE', 'VARIANT_CALLING', 'HIGH',
         'Variant caller exited with a non-zero status',
         'Variant caller must complete successfully and emit valid outputs',
         'Variant calling failed; inspect logs, inputs, and resource usage')
    ) AS c(
        type_no, exception_type, pipeline_stage, base_severity,
        observed_template, expected_range, description_template
    )
),
generated AS (
    SELECT
        g.i,
        c.*,
        CASE
            WHEN c.base_severity = 'CRITICAL' THEN 'CRITICAL'
            WHEN c.base_severity = 'HIGH' AND g.i % 7 = 0 THEN 'CRITICAL'
            WHEN c.base_severity = 'MEDIUM' AND g.i % 9 = 0 THEN 'HIGH'
            WHEN c.base_severity = 'MEDIUM' AND g.i % 4 = 0 THEN 'LOW'
            WHEN c.base_severity = 'HIGH' AND g.i % 5 = 0 THEN 'MEDIUM'
            ELSE c.base_severity
        END AS severity_value,
        CASE
            WHEN g.i % 23 = 0 THEN 'FAILED'
            WHEN g.i % 11 = 0 THEN 'CLOSED'
            WHEN g.i % 7 = 0 THEN 'RESOLVED'
            WHEN g.i % 5 = 0 AND c.base_severity = 'CRITICAL' THEN 'AWAITING_APPROVAL'
            WHEN g.i % 4 = 0 THEN 'INVESTIGATING'
            WHEN g.i % 3 = 0 THEN 'TRIAGED'
            ELSE 'OPEN'
        END AS status_value
    FROM generate_series(1, 200) AS g(i)
    JOIN exception_catalog c
      ON c.type_no = ((g.i - 1) % 12) + 1
)
INSERT INTO biology_exceptions (
    exception_id,
    project_id,
    sample_id,
    pipeline_run_id,
    exception_type,
    pipeline_stage,
    severity,
    status,
    observed_value,
    expected_range,
    description,
    detected_at,
    assigned_agent,
    approval_required,
    retry_count,
    resolution,
    metadata
)
SELECT
    'EXC-' || LPAD(i::TEXT, 4, '0'),
    'PRJ-' || LPAD((1 + ((i * 7) % 18))::TEXT, 3, '0'),
    CASE
        WHEN i % 17 = 0 THEN NULL
        ELSE 'SMP-' || LPAD((1 + ((i * 13) % 240))::TEXT, 4, '0')
    END,
    'RUN-' || LPAD((1 + ((i * 11) % 75))::TEXT, 4, '0'),
    exception_type,
    pipeline_stage,
    severity_value,
    status_value,
    CASE exception_type
        WHEN 'FASTQ_CORRUPT' THEN
            CASE WHEN i % 2 = 0 THEN 'gzip stream ended unexpectedly'
                 ELSE 'record parsing stopped at record ' || (1000 + i * 37)::TEXT END
        WHEN 'CHECKSUM_MISMATCH' THEN 'manifest hash differs from computed hash'
        WHEN 'LOW_READ_QUALITY' THEN
            'mean_phred=' || (18 + (i % 15))::TEXT
        WHEN 'LOW_ALIGNMENT_RATE' THEN
            'alignment_rate=' || (42 + (i % 43))::TEXT || '%'
        WHEN 'SAMPLE_METADATA_MISMATCH' THEN
            'file_sample_id=SMP-' || LPAD((i + 20)::TEXT, 4, '0')
        WHEN 'CONTAMINATION_FLAG' THEN
            'unexpected_taxa_fraction=' || (2 + (i % 18))::TEXT || '%'
        WHEN 'REFERENCE_MISMATCH' THEN
            CASE WHEN i % 2 = 0 THEN 'GRCh38'
                 ELSE 'GRCh37' END
        WHEN 'LOW_COVERAGE' THEN
            'mean_depth=' || (5 + (i % 28))::TEXT || 'x'
        WHEN 'DUPLICATE_SAMPLE' THEN
            'duplicate_candidate_count=' || (1 + (i % 3))::TEXT
        WHEN 'MISSING_METADATA' THEN
            CASE WHEN i % 2 = 0 THEN 'missing=organism,library_type'
                 ELSE 'missing=collection_date' END
        WHEN 'PIPELINE_TIMEOUT' THEN
            'runtime_minutes=' || (90 + (i % 240))::TEXT
        WHEN 'VARIANT_CALLING_FAILURE' THEN
            'exit_code=' || (1 + (i % 5))::TEXT
        ELSE 'unspecified'
    END,
    expected_range,
    description_template || ' [Synthetic case ' || i::TEXT || ']',
    NOW() - ((i * 3) % 90) * INTERVAL '1 day'
          - ((i * 17) % 1440) * INTERVAL '1 minute',
    CASE
        WHEN status_value IN ('RESOLVED', 'CLOSED') THEN 'resolver'
        WHEN status_value = 'INVESTIGATING' THEN 'investigator'
        WHEN status_value = 'TRIAGED' THEN 'triage'
        WHEN status_value = 'AWAITING_APPROVAL' THEN 'human_reviewer'
        ELSE NULL
    END,
    (
        exception_type IN (
            'CHECKSUM_MISMATCH',
            'SAMPLE_METADATA_MISMATCH',
            'CONTAMINATION_FLAG',
            'REFERENCE_MISMATCH'
        )
        OR (exception_type = 'LOW_READ_QUALITY' AND i % 2 = 0)
        OR (exception_type = 'VARIANT_CALLING_FAILURE' AND i % 3 = 0)
    ),
    i % 4,
    CASE
        WHEN status_value IN ('RESOLVED', 'CLOSED') THEN
            CASE exception_type
                WHEN 'FASTQ_CORRUPT' THEN 'Re-uploaded verified FASTQ file'
                WHEN 'CHECKSUM_MISMATCH' THEN 'Quarantined original and requested verified re-transfer'
                WHEN 'LOW_READ_QUALITY' THEN 'Marked run for QC review; replacement data requested'
                WHEN 'LOW_ALIGNMENT_RATE' THEN 'Corrected reference/configuration after review'
                WHEN 'SAMPLE_METADATA_MISMATCH' THEN 'Corrected metadata after authorized identity verification'
                WHEN 'CONTAMINATION_FLAG' THEN 'Escalated for scientific review; affected run quarantined'
                WHEN 'REFERENCE_MISMATCH' THEN 'Aligned against approved reference after authorization'
                WHEN 'LOW_COVERAGE' THEN 'Recorded limitation and requested additional sequencing'
                WHEN 'DUPLICATE_SAMPLE' THEN 'Linked duplicate record to canonical sample after review'
                WHEN 'MISSING_METADATA' THEN 'Completed required metadata from approved source'
                WHEN 'PIPELINE_TIMEOUT' THEN 'Retried with approved resource profile'
                WHEN 'VARIANT_CALLING_FAILURE' THEN 'Re-executed after input and log validation'
                ELSE 'Reviewed and resolved'
            END
        ELSE NULL
    END,
    jsonb_build_object(
        'synthetic', TRUE,
        'generator_version', 'day28-v1',
        'assay_type', (ARRAY['WGS', 'RNA_SEQ', 'WES', 'SINGLE_CELL_RNA_SEQ'])[(i % 4) + 1],
        'instrument', (ARRAY['ILLUMINA', 'ONT', 'PACBIO'])[(i % 3) + 1],
        'attempt', 1 + (i % 3),
        'source_system', (ARRAY['LIMS', 'SEQUENCER', 'WORKFLOW_ENGINE', 'QC_SERVICE'])[(i % 4) + 1]
    )
FROM generated
ON CONFLICT (exception_id) DO UPDATE SET
    project_id = EXCLUDED.project_id,
    sample_id = EXCLUDED.sample_id,
    pipeline_run_id = EXCLUDED.pipeline_run_id,
    exception_type = EXCLUDED.exception_type,
    pipeline_stage = EXCLUDED.pipeline_stage,
    severity = EXCLUDED.severity,
    status = EXCLUDED.status,
    observed_value = EXCLUDED.observed_value,
    expected_range = EXCLUDED.expected_range,
    description = EXCLUDED.description,
    detected_at = EXCLUDED.detected_at,
    assigned_agent = EXCLUDED.assigned_agent,
    approval_required = EXCLUDED.approval_required,
    retry_count = EXCLUDED.retry_count,
    resolution = EXCLUDED.resolution,
    metadata = EXCLUDED.metadata,
    updated_at = NOW();

-- Validation: expected count is 200.
SELECT COUNT(*) AS total_exceptions
FROM biology_exceptions
WHERE exception_id BETWEEN 'EXC-0001' AND 'EXC-0200';

-- Distribution by exception type and severity.
SELECT exception_type, severity, COUNT(*) AS exception_count
FROM biology_exceptions
WHERE exception_id BETWEEN 'EXC-0001' AND 'EXC-0200'
GROUP BY exception_type, severity
ORDER BY exception_type, severity;

-- Work queue: unresolved exceptions, highest severity first.
SELECT exception_id, exception_type, severity, status,
       project_id, sample_id, detected_at, approval_required
FROM biology_exceptions
WHERE status NOT IN ('RESOLVED', 'CLOSED')
ORDER BY
    CASE severity
        WHEN 'CRITICAL' THEN 1
        WHEN 'HIGH' THEN 2
        WHEN 'MEDIUM' THEN 3
        ELSE 4
    END,
    detected_at;
