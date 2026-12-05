
import { useState } from "react";

import Header from "./components/Header";
import SequenceInput from "./components/SequenceInput";
import ProgressPanel from "./components/ProgressPanel";
import ResultPanel from "./components/ResultPanel";

import { streamAnalysis } from "./services/streamingApi";


function App() {

    const [sequence, setSequence] = useState("ATGCGATACG");

    const [events, setEvents] = useState([]);

    const [loading, setLoading] = useState(false);

    const [threadId, setThreadId] = useState(null);

    const [error, setError] = useState(null);

    const [connectionStatus, setConnectionStatus] =
        useState("disconnected");

    const [abortController, setAbortController] =
        useState(null);


    // ---------------------------------------
    // Start analysis
    // ---------------------------------------

    async function handleStart() {

        if (!sequence.trim()) {
            setError("Please enter a DNA sequence.");
            return;
        }

        setEvents([]);
        setThreadId(null);
        setError(null);

        setLoading(true);
        setConnectionStatus("connected");

        const controller = new AbortController();

        setAbortController(controller);

        try {

            await streamAnalysis(
                sequence,
                (event) => {

                    setEvents(previous => [
                        ...previous,
                        event
                    ]);

                    if (event.event === "started") {
                        setThreadId(event.data.thread_id);
                    }

                    if (
                        event.event === "done" ||
                        event.event === "error"
                    ) {
                        setLoading(false);
                        setAbortController(null);
                    }

                    if (event.event === "error") {
                        setError(event.data.message);
                        setConnectionStatus("disconnected");
                    }

                },
                controller.signal
            );

        } catch (err) {

            if (err.name !== "AbortError") {

                setError(err.message);

                setEvents(previous => [
                    ...previous,
                    {
                        event: "error",
                        data: {
                            message: err.message
                        },
                        timestamp: new Date().toISOString()
                    }
                ]);

            } else {

                setEvents(previous => [
                    ...previous,
                    {
                        event: "cancelled",
                        data: {
                            message: "Analysis cancelled by user."
                        },
                        timestamp: new Date().toISOString()
                    }
                ]);

            }

        } finally {

            setLoading(false);
            setAbortController(null);

            if (!controller.signal.aborted) {
                setConnectionStatus("disconnected");
            }

        }
    }


    // ---------------------------------------
    // Cancel analysis
    // ---------------------------------------

    function handleCancel() {

        abortController?.abort();

    }


    // ---------------------------------------
    // Reset application
    // ---------------------------------------

    function handleReset() {

        setSequence("ATGCGATACG");
        setEvents([]);
        setThreadId(null);
        setError(null);
        setConnectionStatus("disconnected");

    }


    return (

        <div className="app-container">

            <Header
                connectionStatus={connectionStatus}
            />

            <main className="main-content">

                <div className="page-intro">

                    <span className="eyebrow">
                        AGENTIC AI PROJECT
                    </span>

                    <h2>
                        Computational Biology
                        <span> AI Agent</span>
                    </h2>

                    <p>
                        Analyze biological sequences using an
                        AI-powered workflow with live execution
                        updates.
                    </p>

                </div>


                <SequenceInput
                    sequence={sequence}
                    setSequence={setSequence}
                    onStart={handleStart}
                    onReset={handleReset}
                    loading={loading}
                />


                {threadId && (

                    <div className="thread-info">

                        <span>Workflow ID</span>

                        <code>{threadId}</code>

                    </div>

                )}


                {error && (

                    <div className="error-banner">
                        {error}
                    </div>

                )}


                {loading && (

                    <div className="cancel-container">

                        <button
                            className="cancel-button"
                            onClick={handleCancel}
                        >
                            Cancel Analysis
                        </button>

                    </div>

                )}


                <div className="results-grid">

                    <ProgressPanel
                        events={events}
                        loading={loading}
                    />

                    <ResultPanel
                        events={events}
                    />

                </div>

            </main>


            <footer className="app-footer">

                <span>
                    Computational Biology RAG Project
                </span>

                <span>
                    LangGraph · FastAPI · React
                </span>

            </footer>

        </div>
    );
}

export default App;
