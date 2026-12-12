import { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";

import { getRunDetails } from "../api";
import RunTimeline from "../components/RunTimeline";

export default function RunDetailPage() {
  const { threadId } = useParams();

  const [events, setEvents] = useState([]);
  const [error, setError] = useState("");

  useEffect(() => {
    getRunDetails(threadId)
      .then((result) => setEvents(result.events || []))
      .catch((err) => setError(err.message));
  }, [threadId]);

  return (
    <div>
      <Link to="/history">← Back to history</Link>

      <header className="page-header">
        <div>
          <p className="eyebrow">P2 / RUN DETAILS</p>
          <h1>Workflow details</h1>
          <code>{threadId}</code>
        </div>
      </header>

      {error && <div className="error-banner">{error}</div>}

      <section className="panel">
        <h2>Execution audit timeline</h2>
        <RunTimeline events={events} />
      </section>
    </div>
  );
}