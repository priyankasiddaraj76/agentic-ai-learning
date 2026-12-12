
const API_BASE =
  import.meta.env.VITE_API_BASE_URL || "http://localhost:8000";

async function readSSE(response, onEvent) {
  if (!response.ok) {
    const body = await response.text();
    throw new Error(body || `HTTP ${response.status}`);
  }

  const reader = response.body.getReader();
  const decoder = new TextDecoder();

  let buffer = "";

  while (true) {
    const { value, done } = await reader.read();

    if (done) break;

    buffer += decoder.decode(value, { stream: true });

    const frames = buffer.split("\n\n");
    buffer = frames.pop() || "";

    for (const frame of frames) {
      if (!frame.trim()) continue;

      let eventType = "message";
      let data = "";

      for (const line of frame.split("\n")) {
        if (line.startsWith("event:")) {
          eventType = line.slice(6).trim();
        } else if (line.startsWith("data:")) {
          data += line.slice(5).trim();
        }
      }

      if (data) {
        try {
          onEvent({
            type: eventType,
            data: JSON.parse(data),
          });
        } catch {
          onEvent({
            type: "parse_error",
            data: { raw: data },
          });
        }
      }
    }
  }
}


export async function startRun(input, onEvent, signal) {
  const response = await fetch(`${API_BASE}/api/p2/runs`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
    },
    body: JSON.stringify(input),
    signal,
  });

  await readSSE(response, onEvent);
}


export async function submitDecision(
  threadId,
  decision,
  reviewerId,
  comment,
  editedAction,
  onEvent,
) {
  const response = await fetch(
    `${API_BASE}/api/p2/runs/${encodeURIComponent(threadId)}/decision`,
    {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
      },
      body: JSON.stringify({
        decision,
        reviewer_id: reviewerId,
        comment,
        edited_action: editedAction,
      }),
    }
  );

  await readSSE(response, onEvent);
}


export async function getRunHistory() {
  const response = await fetch(`${API_BASE}/api/p2/runs`);

  if (!response.ok) {
    throw new Error("Unable to load run history.");
  }

  return response.json();
}


export async function getRunDetails(threadId) {
  const response = await fetch(
    `${API_BASE}/api/p2/runs/${encodeURIComponent(threadId)}`
  );

  if (!response.ok) {
    throw new Error("Unable to load run details.");
  }

  return response.json();
}
