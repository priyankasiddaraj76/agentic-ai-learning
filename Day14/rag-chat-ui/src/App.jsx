import { useState } from "react";
import "./App.css";

const API_URL = "http://127.0.0.1:8004";

function App() {
  const [question, setQuestion] = useState("");
  const [messages, setMessages] = useState([]);
  const [conversationId, setConversationId] = useState(null);
  const [loading, setLoading] = useState(false);

  async function sendMessage(event) {
    event.preventDefault();

    const currentQuestion = question.trim();

    if (!currentQuestion || loading) return;

    setQuestion("");
    setLoading(true);

    const assistantMessage = {
      role: "assistant",
      content: "",
      citations: [],
      streaming: true,
    };

    setMessages((previous) => [
      ...previous,
      { role: "user", content: currentQuestion },
      assistantMessage,
    ]);

    try {
      const response = await fetch(`${API_URL}/chat/stream`, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
        },
        body: JSON.stringify({
          question: currentQuestion,
          conversation_id: conversationId,
        }),
      });

      if (!response.ok) {
        throw new Error(`HTTP error: ${response.status}`);
      }

      if (!response.body) {
        throw new Error("Streaming response is not supported");
      }

      const reader = response.body.getReader();
      const decoder = new TextDecoder();

      let buffer = "";
      let streamFinished = false;

      while (!streamFinished) {
        const { value, done } = await reader.read();

        if (done) break;

        buffer += decoder.decode(value, { stream: true });

        const events = buffer.split("\n\n");

        buffer = events.pop() ?? "";

        for (const rawEvent of events) {
          const lines = rawEvent.split("\n");

          const eventName = lines
            .find((line) => line.startsWith("event:"))
            ?.slice(6)
            .trim();

          const dataLine = lines.find((line) =>
            line.startsWith("data:")
          );

          if (!eventName || !dataLine) continue;

          const payload = JSON.parse(dataLine.slice(5).trim());

          if (eventName === "token") {
            setMessages((previous) => {
              const updated = [...previous];
              const last = updated[updated.length - 1];

              updated[updated.length - 1] = {
                ...last,
                content: last.content + payload.text,
              };

              return updated;
            });
          }

          if (eventName === "citations") {
            setMessages((previous) => {
              const updated = [...previous];
              const last = updated[updated.length - 1];

              updated[updated.length - 1] = {
                ...last,
                citations: payload.citations,
              };

              return updated;
            });
          }

          if (eventName === "done") {
            setConversationId(payload.conversation_id);
            streamFinished = true;
          }

          if (eventName === "error") {
            throw new Error(payload.message);
          }
        }
      }

      // Flush any decoder state after the stream ends.
      buffer += decoder.decode();

      setMessages((previous) => {
        const updated = [...previous];
        const last = updated[updated.length - 1];

        if (last?.role === "assistant") {
          updated[updated.length - 1] = {
            ...last,
            streaming: false,
          };
        }

        return updated;
      });

    } catch (error) {
      console.error(error);

      setMessages((previous) => {
        const updated = [...previous];
        const last = updated[updated.length - 1];

        if (last?.role === "assistant") {
          updated[updated.length - 1] = {
            ...last,
            content: last.content || `Error: ${error.message}`,
            streaming: false,
          };
        }

        return updated;
      });

    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="app">
      <header className="header">
        <h1>Regulatory RAG Assistant</h1>
        <p>Ask questions about your ingested regulatory documents.</p>
      </header>

      <main className="chat">
        {messages.length === 0 && (
          <div className="welcome">
            <h2>How can I help?</h2>
            <p>
              Ask about GDPR, RBI directions, Basel guidelines,
              or other documents in your corpus.
            </p>
          </div>
        )}

        {messages.map((message, index) => (
          <div
            key={index}
            className={`message ${message.role}`}
          >
            <strong>
              {message.role === "user" ? "You" : "Assistant"}
            </strong>

            <p className="message-content">
              {message.content}
              {message.streaming && (
                <span className="cursor">▋</span>
              )}
            </p>

            {message.citations?.length > 0 && (
              <div className="citations">
                <strong>Sources</strong>

                {message.citations.map((citation) => (
                  <div key={citation.number}>
                    {citation.source_url ? (
                      <a
                        href={
                          citation.page_number
                            ? `${citation.source_url}#page=${citation.page_number}`
                            : citation.source_url
                        }
                        target="_blank"
                        rel="noopener noreferrer"
                      >
                        [{citation.number}] {citation.title}
                        {" — Page "}
                        {citation.page_number ?? "Unknown"}
                      </a>
                    ) : (
                      <span>
                        [{citation.number}] {citation.title}
                        {" — Page "}
                        {citation.page_number ?? "Unknown"}
                      </span>
                    )}
                  </div>
                ))}
              </div>
            )}
          </div>
        ))}
      </main>

      <form className="input-area" onSubmit={sendMessage}>
        <input
          value={question}
          onChange={(event) => setQuestion(event.target.value)}
          placeholder="Ask a question..."
          disabled={loading}
        />

        <button type="submit" disabled={loading || !question.trim()}>
          {loading ? "Generating..." : "Send"}
        </button>
      </form>

      <footer>
        Conversation ID: {conversationId || "New conversation"}
      </footer>
    </div>
  );
}

export default App;