const GATEWAY_URL = import.meta.env.VITE_GATEWAY_URL || "http://localhost:8081";

export async function streamWork({ mode, prompt, getAccessToken, onEvent, signal }) {
  const path = mode === "rag"
    ? "/api/v1/work/rag/stream"
    : "/api/v1/work/exceptions/stream";

  const token = await getAccessToken();
  const headers = {
    "Content-Type": "application/json",
    "Accept": "text/event-stream"
  };
  if (token) headers.Authorization = `Bearer ${token}`;

  const response = await fetch(`${GATEWAY_URL}${path}`, {
    method: "POST",
    headers,
    body: JSON.stringify({ prompt }),
    signal
  });

  if (!response.ok) {
    throw new Error(`Gateway returned ${response.status}: ${await response.text()}`);
  }
  if (!response.body) throw new Error("Streaming response body is unavailable");

  const reader = response.body.getReader();
  const decoder = new TextDecoder();
  let buffer = "";

  try {
    while (true) {
      const { value, done } = await reader.read();
      if (done) break;
      buffer += decoder.decode(value, { stream: true });

      const frames = buffer.split(/\r?\n\r?\n/);
      buffer = frames.pop() ?? "";

      for (const frame of frames) {
        if (!frame.trim() || frame.startsWith(":")) continue;
        let event = "message";
        const data = [];
        for (const line of frame.split(/\r?\n/)) {
          if (line.startsWith("event:")) event = line.slice(6).trim();
          else if (line.startsWith("data:")) data.push(line.slice(5).trimStart());
        }
        if (data.length) onEvent({ event, data: data.join("\n") });
      }
    }
    buffer += decoder.decode();
    if (buffer.trim()) onEvent({ event: "message", data: buffer });
  } finally {
    reader.releaseLock();
  }
}
