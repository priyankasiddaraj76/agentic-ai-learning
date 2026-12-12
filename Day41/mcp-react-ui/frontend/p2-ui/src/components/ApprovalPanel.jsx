
import { useState } from "react";
import { Check, X, Pencil, ShieldAlert } from "lucide-react";

export default function ApprovalPanel({
  proposal,
  onDecision,
  submitting,
}) {
  const [editing, setEditing] = useState(false);
  const [action, setAction] = useState(
    proposal?.action || "no_action"
  );
  const [reason, setReason] = useState(
    proposal?.reason || ""
  );
  const [comment, setComment] = useState("");

  if (!proposal) return null;

  function submit(decision) {
    const editedAction = editing
      ? {
          action,
          reason,
          requested_documents:
            proposal.requested_documents || [],
        }
      : null;

    onDecision({
      decision,
      comment,
      editedAction,
    });
  }

  return (
    <section className="approval-panel">
      <div className="approval-heading">
        <ShieldAlert size={22} />
        <div>
          <h3>Human approval required</h3>
          <p>Review the proposed action before execution.</p>
        </div>
      </div>

      <div className="proposal-card">
        <label>Proposed action</label>

        {editing ? (
          <select
            value={action}
            onChange={(e) => setAction(e.target.value)}
          >
            <option value="place_hold">Place hold</option>
            <option value="request_documents">
              Request documents
            </option>
            <option value="close_exception">
              Close exception
            </option>
            <option value="no_action">No action</option>
          </select>
        ) : (
          <strong>{proposal.action}</strong>
        )}

        <label>Reason</label>

        {editing ? (
          <textarea
            value={reason}
            onChange={(e) => setReason(e.target.value)}
          />
        ) : (
          <p>{proposal.reason}</p>
        )}

        {proposal.requested_documents?.length > 0 && (
          <>
            <label>Requested documents</label>
            <ul>
              {proposal.requested_documents.map((doc) => (
                <li key={doc}>{doc}</li>
              ))}
            </ul>
          </>
        )}
      </div>

      <label>Reviewer comment</label>
      <textarea
        value={comment}
        onChange={(e) => setComment(e.target.value)}
        placeholder="Add a reason or review comment..."
      />

      <div className="approval-actions">
        <button
          className="btn-danger"
          disabled={submitting}
          onClick={() => submit("reject")}
        >
          <X size={16} />
          Reject
        </button>

        {editing ? (
          <button
            className="btn-secondary"
            disabled={submitting}
            onClick={() => submit("request_changes")}
          >
            <Check size={16} />
            Submit edit
          </button>
        ) : (
          <button
            className="btn-secondary"
            disabled={submitting}
            onClick={() => setEditing(true)}
          >
            <Pencil size={16} />
            Edit
          </button>
        )}

        <button
          className="btn-primary"
          disabled={submitting || editing}
          onClick={() => submit("approve")}
        >
          <Check size={16} />
          Approve
        </button>
      </div>
    </section>
  );
}
