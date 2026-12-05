
import {
    CheckCircle2,
    AlertCircle,
    PlayCircle,
    Activity
} from "lucide-react";

function EventCard({ event, index }) {

    const eventType = event.event;

    const nodeName = event.data?.node;

    const graphName = event.data?.graph;

    const isError = eventType === "error";

    const isCompleted =
        eventType === "done" ||
        eventType === "progress";

    const formattedNodeName = nodeName
        ? nodeName.replaceAll("_", " ")
        : eventType;

    return (

        <div className={`event-card ${isError ? "event-error" : ""}`}>

            <div className="event-icon">

                {isError ? (
                    <AlertCircle size={19} />
                ) : isCompleted ? (
                    <CheckCircle2 size={19} />
                ) : (
                    <Activity size={19} />
                )}

            </div>

            <div className="event-content">

                <div className="event-title-row">

                    <strong>
                        {formattedNodeName}
                    </strong>

                    <span className="event-number">
                        #{index + 1}
                    </span>

                </div>

                {graphName && (
                    <span className="graph-label">
                        Graph: {graphName}
                    </span>
                )}

                {eventType === "started" && (
                    <p>Workflow started successfully.</p>
                )}

                {eventType === "progress" && (
                    <p>Node execution update received.</p>
                )}

                {eventType === "done" && (
                    <p>Workflow completed successfully.</p>
                )}

                {eventType === "error" && (
                    <p>{event.data?.message || "Unknown error"}</p>
                )}

                {event.data?.updated_fields &&
                    Object.keys(event.data.updated_fields).length > 0 && (

                    <pre className="event-data">
                        {JSON.stringify(
                            event.data.updated_fields,
                            null,
                            2
                        )}
                    </pre>

                )}

            </div>

        </div>
    );
}

export default EventCard;
