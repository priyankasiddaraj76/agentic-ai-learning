export default function ModeSelector({ mode, onChange }) {
  return (
    <div className="mode-selector" role="group" aria-label="Assistant mode">
      <button type="button" className={mode === "rag" ? "selected" : ""}
        onClick={() => onChange("rag")}>
        Document Q&A <small>P1 · RAG</small>
      </button>
      <button type="button" className={mode === "exceptions" ? "selected" : ""}
        onClick={() => onChange("exceptions")}>
        Exception Investigation <small>P2 · Agents</small>
      </button>
    </div>
  );
}
