# P2 Design Document: Computational Biology Exception Handling System

**Project:** Computational Biology Pipeline Exception Management  
**Version:** 1.0  
**Status:** Proposed design  
**Scope:** Research data-processing workflows (WGS, WES, RNA-seq, and single-cell RNA-seq)

## 1. Problem statement and objectives

Computational biology pipelines process large volumes of sequencing data through ingestion, quality control, read alignment, variant calling, and expression analysis. Failures or suspicious results can interrupt processing and compromise downstream analysis.

Examples include corrupted FASTQ files, checksum mismatches, low sequencing quality, sample metadata inconsistencies, unexpected contamination signals, reference genome mismatches, and pipeline execution failures.

The proposed system automatically detects, classifies, investigates, and resolves operational exceptions using three specialized agents: Triage, Investigator, and Resolver.

**Objectives**
- Reduce manual effort in identifying and investigating pipeline failures.
- Prioritize exceptions based on scientific and operational impact.
- Automate safe, repeatable recovery actions.
- Require human approval for actions that can affect sample identity, raw data integrity, or scientific validity.
- Maintain an auditable history of every decision and action.

The system supports research pipeline operations. It does not independently make clinical diagnoses or authorize scientific interpretation of patient results.

## 2. Proposed architecture and agents

### 2.1 Triage agent

**Responsibility:** Classify and prioritize newly detected exceptions.

Inputs:
- Exception type and description
- Project and sample identifiers
- Pipeline stage
- QC measurements
- Previous exception history

Actions:
- Assign severity: LOW, MEDIUM, HIGH, or CRITICAL.
- Identify the affected pipeline stage.
- Assign the appropriate investigation category.
- Route the exception to the Investigator.
- Escalate critical exceptions.

Example: A checksum mismatch is classified as CRITICAL and the affected file is quarantined from downstream processing pending investigation.

### 2.2 Investigator agent

**Responsibility:** Collect evidence and identify likely root causes.

Investigation examples:
- Compare FASTQ checksums with the original manifest.
- Compare sample identifiers between LIMS metadata and uploaded files.
- Inspect FastQC reports and sequencing metrics.
- Check alignment statistics and reference genome versions.
- Inspect pipeline logs and previous execution attempts.
- Review related exceptions from the same project or sequencing run.

Output:
- Suspected root cause.
- Supporting evidence and source references.
- Confidence level.
- Recommended recovery action.
- Whether human approval is required.

The Investigator is read-only. It must not modify source data or pipeline configuration.

### 2.3 Resolver agent

**Responsibility:** Execute approved recovery actions.

Permitted actions:
- Retry an idempotent pipeline stage.
- Request a verified re-upload of corrupted input.
- Quarantine an affected file or pipeline run.
- Request missing metadata.
- Create a replacement processing run using approved configuration.
- Escalate an exception that cannot be safely resolved.

The Resolver records the action, its parameters, execution result, and verification evidence.

It cannot silently change sample identity, reference genome configuration, QC thresholds, or raw sequencing data.

## 3. Exception state machine

The exception lifecycle is:

**DETECTED → TRIAGED → INVESTIGATING → AWAITING_APPROVAL (if required) → RESOLVING → VERIFYING → RESOLVED → CLOSED**

Alternative transitions:
- TRIAGED → ESCALATED when the issue is critical or outside the system's supported scope.
- INVESTIGATING → ESCALATED when evidence is insufficient or contradictory.
- VERIFYING → RETRYING when a safe retry is permitted.
- VERIFYING → ESCALATED when verification fails.
- Any active state → FAILED when an unrecoverable technical failure occurs.
- RESOLVED → REOPENED if subsequent validation detects recurrence.

A case is only RESOLVED after the recovery action has completed and its expected outcome has been verified. CLOSED means the operational record has been reviewed and finalized.

Every transition records the previous state, new state, actor, timestamp, and reason.

## 4. Tools and data sources

| Tool | Purpose | Access |
|---|---|---|
| Exception database | Read and update exception lifecycle | Read/write with restrictions |
| LIMS metadata lookup | Retrieve sample and project metadata | Read-only |
| File manifest checker | Verify filenames, sizes, and checksums | Read-only |
| FASTQ/QC analyzer | Inspect read quality and sequence metrics | Read-only |
| Alignment report reader | Inspect mapping rates and coverage | Read-only |
| Reference registry | Verify approved reference genome builds | Read-only |
| Pipeline log reader | Investigate stage failures | Read-only |
| Pipeline retry API | Retry an approved pipeline stage | Controlled write |
| Quarantine API | Prevent affected files/runs from further processing | Controlled write |
| Approval service | Capture human decisions | Controlled write |
| Audit logger | Record decisions and actions | Append-only |

All tools should enforce authentication, authorization, input validation, and audit logging.

## 5. Human approval rules

| Action | Approval |
|---|---|
| Read logs and QC reports | Not required |
| Calculate QC metrics | Not required |
| Retry an idempotent stage with unchanged inputs and configuration | Not required, within retry limits |
| Request a new upload | Not required |
| Quarantine a suspicious file or run | Automatic containment permitted; notify responsible operator |
| Change sample identifiers or sample metadata | Required |
| Replace or delete original sequencing data | Required |
| Change reference genome build | Required |
| Override QC thresholds or accept failed QC | Required |
| Release a quarantined sample/run | Required |
| Publish results affected by a critical exception | Required |

Critical exceptions must never be automatically marked as resolved merely because a retry succeeds. A responsible human must review the evidence before releasing affected data.

## 6. Failure modes and mitigations

| Failure mode | Mitigation |
|---|---|
| Incorrect exception classification | Rule-based critical checks and human escalation |
| Investigator produces unsupported root cause | Require evidence references; allow an unknown outcome |
| Resolver repeats an action | Idempotency keys and retry limits |
| Incorrect metadata modification | Approval workflow and immutable audit history |
| Pipeline retry fails repeatedly | Exponential backoff and escalation |
| Source file changes during investigation | Checksum verification before and after processing |
| Agents disagree | Stop automatic resolution and request human review |
| Database or tool unavailable | Preserve exception state and retry safely |
| Duplicate exception events | Deduplication using project, run, sample, stage, and event fingerprint |
| Unauthorized approval | Role-based access control and reviewer identity validation |

## 7. Success metrics

| Metric | Definition | Initial target |
|---|---|---|
| Mean time to triage | Average detection-to-triage time | Under 2 minutes |
| Mean time to resolution | Average detection-to-verified-resolution time | 30% reduction from baseline |
| First-attempt resolution rate | Exceptions resolved without another recovery attempt | Above 70% for eligible cases |
| Escalation rate | Exceptions requiring human intervention | Track by exception category |
| False-positive rate | Incorrectly flagged exceptions / reviewed exceptions | Below 5% |
| Reopen rate | Resolved exceptions reopened due to recurrence | Below 5% |
| Approval turnaround | Time from approval request to decision | Under 30 minutes during staffed hours |
| Data integrity violations | Unauthorized or undetected source-data changes | Zero |

Targets are initial design goals, not measured results. They should be calibrated using historical pipeline data and operational baselines.

## 8. Implementation approach

1. Create the PostgreSQL exception table and populate it with 200 synthetic exceptions.
2. Implement the state machine in LangGraph.
3. Implement Triage, Investigator, and Resolver as separate graph nodes or agents.
4. Connect read-only investigation tools first.
5. Add approval interrupts before sensitive resolver actions.
6. Add audit logging, retry limits, and idempotency controls.
7. Evaluate using synthetic exceptions before connecting real pipeline services.

**Recommended initial architecture:** A single LangGraph workflow with three specialized nodes, deterministic routing rules, and human approval for sensitive actions. Introduce independent LLM agents only when testing demonstrates a clear benefit.

**Design principle:** Preserve scientific data integrity and traceability over automatic resolution speed.