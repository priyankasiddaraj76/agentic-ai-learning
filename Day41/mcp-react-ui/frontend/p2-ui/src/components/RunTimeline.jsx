
import {
  Bot,
  Database,
  Search,
  ShieldCheck,
  Wrench,
  CheckCircle2,
  Clock,
  AlertTriangle,
} from "lucide-react";

const icons = {
  supervisor: Bot,
  triage: ShieldCheck,
  investigator: Search,
  resolver: Bot,
  tool: Wrench,
  mcp: Database,
  approval: ShieldCheck,
};

function getIcon(event) {
  const name = (
    event.node ||
    event.component ||
    event.name ||
    ""
  ).toLowerCase();

  if (name.includes("mcp") || name.includes("tool")) {
    return icons.tool;
  }

  for (const key of Object.keys(icons)) {
    if (name.includes(key)) return icons[key];
  }

  return Bot;
}

export default function RunTimeline({ events }) {
  if (!events.length) {
    return (
      <div className="empty-state">
        Workflow events will appear here.
      </div>
    );
  }

  return (
    <div className="timeline">
      {events.map((event, index) => {
        const Icon = getIcon(event);

        const failed =
          event.status === "failed" ||
          event.type === "run_error";

        return (
          <div className="timeline-item" key={event.id || index}>
            <div className={`timeline-icon ${failed ? "failed" : ""}`}>
              {failed ? (
                <AlertTriangle size={17} />
              ) : (
                <Icon size={17} />
              )}
            </div>

            <div className="timeline-content">
              <div className="timeline-heading">
                <strong>
                  {event.node ||
                    event.component ||
                    event.type ||
                    "Workflow event"}
                </strong>

                <span className="timeline-time">
                  {event.time || "Live"}
                </span>
              </div>

              <p>
                {event.summary ||
                  event.message ||
                  event.status ||
                  "Event received."}
              </p>

              {event.tool_name && (
                <code>{event.tool_name}</code>
              )}
            </div>

            <div className="timeline-result">
              {failed ? (
                <AlertTriangle size={16} />
              ) : (
                <CheckCircle2 size={16} />
              )}
            </div>
          </div>
        );
      })}
    </div>
  );
}
