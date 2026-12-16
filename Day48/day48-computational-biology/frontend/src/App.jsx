import { useRef, useState } from "react";
import ModeSelector from "./components/ModeSelector";
import { streamWork } from "./api/gatewayApi";
import { getAccessToken } from "./auth";

export default function App() {
  const [mode, setMode] = useState("rag");
  const [prompt, setPrompt] = useState("");
  const [events, setEvents] = useState([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const controllerRef = useRef(null);

  async function submit(event) {
    event.preventDefault();
    if (!prompt.trim() || loading) return;
    setEvents([]);
    setError("");
    setLoading(true);
    const controller = new AbortController();
    controllerRef.current = controller;

    try {
      await streamWork({
        mode,
        prompt,
        getAccessToken,
        signal: controller.signal,
        onEvent: (item) => setEvents(previous => [...previous, item])
      });
    } catch (err) {
      if (err.name !== "AbortError") setError(err.message || "Request failed");
    } finally {
      setLoading(false);
      controllerRef.current = null;
    }
  }

  function cancel() {
    controllerRef.current?.abort();
  }

  return (
    <main className="shell">
      <header>
        <p className="eyebrow">P1 + P2 + P3</p>
        <h1>Computational Biology Assistant</h1>
        <p className="subtitle">One workspace for document-grounded research and pipeline exception investigation.</p>
      </header>

      <ModeSelector mode={mode} onChange={setMode} />

      <form className="composer" onSubmit={submit}>
        <label htmlFor="prompt">What would you like to work on?</label>
        <textarea id="prompt" rows="5" value={prompt}
          onChange={e => setPrompt(e.target.value)}
          placeholder={mode === "rag"
            ? "Ask about FASTQ, sequencing quality, alignment, variants..."
            : "Describe an exception, for example low read quality in sample S-102..."} />
        <div className="actions">
          <span className="route-label">
            Routed through P3 → {mode === "rag" ? "P1 RAG" : "P2 Agents"}
          </span>
          {loading && <button type="button" className="secondary" onClick={cancel}>Stop stream</button>}
          <button type="submit" disabled={loading || !prompt.trim()}>
            {loading ? "Working..." : "Submit"}
          </button>
        </div>
      </form>

      {error && <div className="error" role="alert">{error}</div>}

      <section className="results" aria-live="polite">
        <div className="results-heading">
          <h2>{mode === "rag" ? "Document Q&A response" : "Exception workflow"}</h2>
          <span>{events.length} events</span>
        </div>
        {events.length === 0
          ? <p className="empty">Your streamed response and workflow events will appear here.</p>
          : events.map((item, index) => (
              <article className="event" key={`${index}-${item.event}`}>
                <span className="event-name">{item.event}</span>
                <pre>{item.data}</pre>
              </article>
            ))}
      </section>
      <footer>Local Day 48 integration starter · Do not use the development auth profile in production.</footer>
    </main>
  );
}
