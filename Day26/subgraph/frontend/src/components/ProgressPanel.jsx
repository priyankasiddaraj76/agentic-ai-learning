
import { Activity, Clock } from "lucide-react";

import EventCard from "./EventCard";

function ProgressPanel({ events, loading }) {

    return (

        <section className="panel">

            <div className="panel-heading">

                <div>
                    <h2>Live Agent Progress</h2>

                    <p>
                        Updates received from LangGraph.
                    </p>
                </div>

                {loading && (
                    <div className="running-indicator">
                        <Activity size={16} />
                        Running
                    </div>
                )}

            </div>

            {events.length === 0 ? (

                <div className="empty-state">

                    <Clock size={32} />

                    <p>No execution events yet.</p>

                    <span>
                        Start an analysis to see live progress.
                    </span>

                </div>

            ) : (

                <div className="event-list">

                    {events.map((event, index) => (

                        <EventCard
                            key={`${event.timestamp}-${index}`}
                            event={event}
                            index={index}
                        />

                    ))}

                </div>

            )}

        </section>
    );
}

export default ProgressPanel;
