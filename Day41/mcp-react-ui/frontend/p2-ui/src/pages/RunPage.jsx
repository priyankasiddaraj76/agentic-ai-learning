
import { useState } from "react";
import { Play, Activity } from "lucide-react";

import { startRun, submitDecision } from "../api";
import RunTimeline from "../components/RunTimeline";
import ApprovalPanel from "../components/ApprovalPanel";
import StatusBadge from "../components/StatusBadge";

export default function RunPage() {
  const [exceptionId, setExceptionId] = useState("105");
  const [exceptionType, setExceptionType] =
    useState("LOW_READ_QUALITY");
  const [exceptionStatus, setExceptionStatus] =
    useState("INVESTIGATING");
  const [observations, setObservations] = useState(
    "Read quality score is below the configured threshold."
  );

  const [threadId, setThreadId] = useState(null);
  const [events, setEvents] = useState([]);
  const [proposal, setProposal] = useState(null);
  const [status, setStatus] = useState("IDLE");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  function handleEvent(event) {
    const item = {
      id: crypto.randomUUID(),
      type: event.type,
      time: new Date().toLocaleTimeString(),
      ...event.data,
    };

    setEvents((previous) => [...previous, item]);

    if (event.type === "run_started") {
      setThreadId(event.data.thread_id);
      setStatus("RUNNING");
    }

    if (event.type === "approval_required") {
      setStatus("AWAITING_APPROVAL");

      // Adapt this mapping to the actual interrupt payload
      // emitted by your Day34 approval node.
      const interrupt = event.data.interrupts?.[0] || {};

      setProposal(
        interrupt.proposal ||
        interrupt.resolution_proposal ||
        interrupt
      );
    }

    if (event.type === "run_finished") {
      setStatus(event.data.status || "COMPLETED");
      setProposal(null);
    }

    if (event.type === "run_error") {
      setStatus("FAILED");
      setError(event.data.message);
    }

    if (event.type === "step_update") {
      setStatus("RUNNING");
    }
  }

  async function handleStart(e) {
    e.preventDefault();

    setEvents([]);
    setProposal(null);
    setThreadId(null);
    setError("");
    setStatus("RUNNING");
    setBusy(true);

    try {
      await startRun(
        {
          exception_id: exceptionId,
          exception_type: exceptionType,
          exception_status: exceptionStatus,
          observations,
        },
        handleEvent,
      );
    } catch (err) {
      setError(err.message);
      setStatus("FAILED");
    } finally {
      setBusy(false);
    }
  }

  async function handleDecision({
    decision,
    comment,
    editedAction,
  }) {
    if (!threadId) return;

    setBusy(true);
    setError("");

    try {
      await submitDecision(
        threadId,
        decision,
        "demo-reviewer",
        comment,
        editedAction,
        handleEvent,
      );

      setProposal(null);
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  }

  return (
    <div>
      <header className="page-header">
        <div>
          <p className="eyebrow">P2 / OPERATIONS</p>
          <h1>Exception workflow</h1>
          <p>Run and monitor computational-biology exceptions.</p>
        </div>

        <StatusBadge status={status} />
      </header>

      <section className="panel">
        <h2>Start a workflow</h2>

        <form onSubmit={handleStart} className="run-form">
          <div className="form-grid">
            <div>
              <label>Exception ID</label>
              <input
                value={exceptionId}
                onChange={(e) => setExceptionId(e.target.value)}
                required
              />
            </div>

            <div>
              <label>Exception type</label>
              <select
                value={exceptionType}
                onChange={(e) => setExceptionType(e.target.value)}
              >
                <option>LOW_READ_QUALITY</option>
                <option>MISSING_METADATA</option>
                <option>LOW_COVERAGE</option>
                <option>REFERENCE_MISMATCH</option>
                <option>CONTAMINATION_FLAG</option>
                <option>FASTQ_CORRUPT</option>
              </select>
            </div>

            <div>
              <label>Current status</label>
              <select
                value={exceptionStatus}
                onChange={(e) => setExceptionStatus(e.target.value)}
              >
                <option>INVESTIGATING</option>
                <option>DETECTED</option>
                <option>TRIAGED</option>
                <option>RESOLVED</option>
              </select>
            </div>
          </div>

          <label>Observations</label>
          <textarea
            value={observations}
            onChange={(e) => setObservations(e.target.value)}
            required
          />

          <button
            className="btn-primary"
            type="submit"
            disabled={busy}
          >
            <Play size={16} />
            {busy ? "Workflow running..." : "Start workflow"}
          </button>
        </form>
      </section>

      {threadId && (
        <div className="run-meta">
          <span>Thread ID</span>
          <code>{threadId}</code>
        </div>
      )}

      {error && <div className="error-banner">{error}</div>}

      <div className="content-grid">
        <section className="panel">
          <div className="section-heading">
            <div>
              <h2>Run timeline</h2>
              <p>Live execution events</p>
            </div>
            <Activity size={20} />
          </div>

          <RunTimeline events={events} />
        </section>

        <div className="right-column">
          {proposal && (
            <ApprovalPanel
              proposal={proposal}
              onDecision={handleDecision}
              submitting={busy}
            />
          )}

          <section className="panel">
            <h2>Workflow information</h2>

            <div className="info-row">
              <span>Exception</span>
              <strong>{exceptionId || "—"}</strong>
            </div>

            <div className="info-row">
              <span>Type</span>
              <strong>{exceptionType}</strong>
            </div>

            <div className="info-row">
              <span>Execution events</span>
              <strong>{events.length}</strong>
            </div>

            <div className="info-row">
              <span>Workflow status</span>
              <StatusBadge status={status} />
            </div>
          </section>
        </div>
      </div>
    </div>
  );
}
