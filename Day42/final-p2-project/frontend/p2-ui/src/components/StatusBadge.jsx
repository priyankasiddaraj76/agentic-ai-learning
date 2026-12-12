export default function StatusBadge({ status }) {
  const normalized = (status || "PENDING").toUpperCase();

  const className = normalized.toLowerCase().replaceAll("_", "-");

  return (
    <span className={`status-badge ${className}`}>
      {normalized.replaceAll("_", " ")}
    </span>
  );
}