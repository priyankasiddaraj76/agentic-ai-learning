
const API_BASE_URL =
    import.meta.env.VITE_API_BASE_URL || "http://localhost:8000";


/**
 * Reads Server-Sent Events from the FastAPI endpoint.
 *
 * @param {string} sequence DNA sequence
 * @param {Function} onEvent Callback for every SSE event
 * @param {AbortSignal} signal Optional cancellation signal
 */
export async function streamAnalysis(
    sequence,
    onEvent,
    signal
) {

    const response = await fetch(
        `${API_BASE_URL}/stream-analysis`,
        {
            method: "POST",

            headers: {
                "Content-Type": "application/json",
                "Accept": "text/event-stream"
            },

            body: JSON.stringify({
                sequence: sequence
            }),

            signal
        }
    );

    if (!response.ok) {

        const errorText = await response.text();

        throw new Error(
            `API request failed (${response.status}): ${errorText}`
        );
    }

    if (!response.body) {
        throw new Error("Streaming response body is unavailable.");
    }

    const reader = response.body.getReader();

    const decoder = new TextDecoder();

    let buffer = "";

    try {

        while (true) {

            const { value, done } = await reader.read();

            if (done) {
                break;
            }

            buffer += decoder.decode(value, {
                stream: true
            });

            const messages = buffer.split(/\r?\n\r?\n/);

            buffer = messages.pop() || "";

            for (const message of messages) {

                const parsedEvent = parseSSEMessage(message);

                if (parsedEvent) {
                    onEvent(parsedEvent);
                }
            }
        }

        // Process a final frame if the server closed the
        // connection without a trailing blank line.
        buffer += decoder.decode();

        if (buffer.trim()) {

            const parsedEvent = parseSSEMessage(buffer);

            if (parsedEvent) {
                onEvent(parsedEvent);
            }
        }

    } finally {

        reader.releaseLock();

    }
}


/**
 * Parses one SSE message.
 */
function parseSSEMessage(message) {

    let eventName = "message";
    const dataLines = [];

    for (const line of message.split(/\r?\n/)) {

        if (line.startsWith(":")) {
            continue;
        }

        if (line.startsWith("event:")) {
            eventName = line.slice(6).trim();
        }

        if (line.startsWith("data:")) {
            dataLines.push(line.slice(5).trimStart());
        }
    }

    if (dataLines.length === 0) {
        return null;
    }

    const rawData = dataLines.join("\n");

    let data;

    try {
        data = JSON.parse(rawData);
    } catch {
        data = rawData;
    }

    return {
        event: eventName,
        data: data,
        timestamp: new Date().toISOString()
    };
}
