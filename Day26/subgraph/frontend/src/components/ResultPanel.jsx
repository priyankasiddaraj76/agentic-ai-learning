
import {
    Dna,
    CheckCircle2,
    FlaskConical
} from "lucide-react";

function ResultPanel({ events }) {

    const progressEvents = events.filter(
        event => event.event === "progress"
    );

    const gcEvent = [...progressEvents]
        .reverse()
        .find(event =>
            event.data?.updated_fields?.gc_content !== undefined
        );

    const summaryEvent = [...progressEvents]
        .reverse()
        .find(event =>
            event.data?.updated_fields?.summary
        );

    const finalAnswerEvent = [...progressEvents]
        .reverse()
        .find(event =>
            event.data?.updated_fields?.final_answer
        );

    const gcContent =
        gcEvent?.data?.updated_fields?.gc_content;

    const summary =
        summaryEvent?.data?.updated_fields?.summary;

    const finalAnswer =
        finalAnswerEvent?.data?.updated_fields?.final_answer;

    const completed = events.some(
        event => event.event === "done"
    );

    if (!completed && gcContent === undefined && !summary && !finalAnswer) {
        return null;
    }

    return (

        <section className="panel result-panel">

            <div className="panel-heading">

                <div>
                    <h2>Analysis Results</h2>

                    <p>
                        Computational biology analysis output.
                    </p>
                </div>

                <CheckCircle2
                    className="result-success-icon"
                    size={23}
                />

            </div>

            {gcContent !== undefined && (

                <div className="result-metric">

                    <div className="metric-icon">
                        <Dna size={25} />
                    </div>

                    <div>
                        <span>GC Content</span>

                        <strong>
                            {Number(gcContent).toFixed(2)}%
                        </strong>
                    </div>

                </div>

            )}

            {summary && (

                <div className="summary-section">

                    <h3>
                        <FlaskConical size={18} />
                        Summary
                    </h3>

                    <p>{summary}</p>

                </div>

            )}

            {finalAnswer && (

                <div className="summary-section">

                    <h3>Final Answer</h3>

                    <p>{finalAnswer}</p>

                </div>

            )}

        </section>
    );
}

export default ResultPanel;
