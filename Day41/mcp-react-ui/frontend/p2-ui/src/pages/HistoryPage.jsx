
import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { RefreshCw } from "lucide-react";

import { getRunHistory } from "../api";
import StatusBadge from "../components/StatusBadge";

export default function HistoryPage() {
  const [runs, setRuns] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  async function loadHistory() {
    setLoading(true);
    setError("");

    try {
      const result = await getRunHistory();
      setRuns(Array.isArray(result) ? result : result.runs || []);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    loadHistory();
  }, []);

  return (
    <div>
      <header className="page-header">
        <div>
          <p className="eyebrow">P2 / AUDIT</p>
          <h1>Run history</h1>
          <p>Previous computational-biology exception workflows.</p>
        </div>

        <button
          className="btn-secondary"
          onClick={loadHistory}
          disabled={loading}
        >
          <RefreshCw size={16} />
          Refresh
        </button>
      </header>

      {error && <div className="error-banner">{error}</div>}

      <section className="panel">
        {loading ? (
          <p>Loading run history...</p>
        ) : runs.length === 0 ? (
          <p>No previous runs found.</p>
        ) : (
          <div className="table-wrap">
            <table>
              <thead>
                <tr>
                  <th>Exception ID</th>
                  <th>Thread ID</th>
                  <th>Last activity</th>
                  <th>Events</th>
                  <th>Status</th>
                  <th></th>
                </tr>
              </thead>

              <tbody>
                {runs.map((run) => (
                  <tr key={run.thread_id}>
                    <td>{run.exception_id}</td>
                    <td>
                      <code>{run.thread_id}</code>
                    </td>
                    <td>
                      {run.last_activity_at || "—"}
                    </td>
                    <td>{run.event_count ?? "—"}</td>
                    <td>
                      <StatusBadge
                        status={run.status || "UNKNOWN"}
                      />
                    </td>
                    <td>
                      <Link
                        to={`/history/${encodeURIComponent(run.thread_id)}`}
                      >
                        View
                      </Link>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </section>
    </div>
  );
}
