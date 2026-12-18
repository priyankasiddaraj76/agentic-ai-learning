
import http from "k6/http";
import { check, sleep } from "k6";

export const options = {
  stages: [
    { duration: "15s", target: 5 },
    { duration: "30s", target: 10 },
    { duration: "15s", target: 0 },
  ],
  thresholds: {
    http_req_failed: ["rate<0.01"],
    http_req_duration: ["p(95)<2000"],
  },
};

const BASE_URL = __ENV.BASE_URL || "http://localhost:8081";

export default function () {
  const payload = JSON.stringify({
    prompt: "Explain the role of reference genomes in variant calling."
  });

  const params = {
    headers: {
      "Content-Type": "application/json",
      "Accept": "text/event-stream",
    },
    timeout: "60s",
  };

  const response = http.post(
    `${BASE_URL}/api/v1/work/rag/stream`,
    payload,
    params
  );

  check(response, {
    "P1 returns HTTP 200": (r) => r.status === 200,
    "P1 returns streaming content": (r) =>
      r.headers["Content-Type"] &&
      r.headers["Content-Type"].includes("text/event-stream"),
  });

  sleep(1);
}
