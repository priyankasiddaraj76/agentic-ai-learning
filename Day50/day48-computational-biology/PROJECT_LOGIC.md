# Day 48 — Project Logic and Class-by-Class Guide

This document explains the responsibilities of every source file in the Day 48 starter, how the services work together, and where your existing Day 10–47 implementation should be connected.

## 1. The whole system in one sentence

The React application sends every request to P3; P3 selects P1 or P2; P2 may call P1 during investigation; OpenTelemetry propagates one distributed trace through those HTTP calls; Jaeger displays the resulting spans.

## 2. Request flows

### Flow A — Document Q&A

1. The user selects **Document Q&A (P1)** in React.
2. `App.jsx` calls `streamWork()` in `gatewayApi.js`.
3. `gatewayApi.js` sends a POST request to P3's `/api/v1/work/rag/stream` endpoint.
4. `UnifiedWorkController.rag()` receives the request.
5. `BackendRoutingService.askP1()` forwards it to P1's `/ask/stream` endpoint.
6. P1's FastAPI route runs the RAG work and returns SSE events.
7. P3 relays those events to the browser.
8. `gatewayApi.js` parses the SSE frames and `App.jsx` renders them.
9. OpenTelemetry creates spans for the P3 inbound request and P3-to-P1 outbound request, plus P1's inbound request and custom spans.

### Flow B — Exception Investigation

1. The user selects **Exception Investigation (P2)**.
2. React sends a POST request to P3's `/api/v1/work/exceptions/stream`.
3. `UnifiedWorkController.exceptions()` calls `BackendRoutingService.investigateP2()`.
4. P3 forwards the request to P2's `/stream-analysis` endpoint.
5. P2 runs the sample supervisor, triage, investigator and resolver spans.
6. The sample investigator calls P1 through an instrumented HTTPX client.
7. P1 receives the propagated W3C trace context and creates child spans under the same trace.
8. P2 emits progress/result SSE events; P3 relays them; React displays them.
9. Jaeger can show P3, P2 and P1 spans under the same trace ID.

## 3. P3 class-by-class explanation

### `P3GatewayApplication.java`

**Purpose:** Application entry point.

- Starts Spring Boot.
- `@SpringBootApplication` enables component scanning and auto-configuration.
- `@ConfigurationPropertiesScan` discovers configuration records such as `BackendProperties`.

### `config/BackendProperties.java`

**Purpose:** Strongly typed access to backend connection settings.

- Reads `p3.backends.p1` and `p3.backends.p2` from `application.yml`.
- Holds each backend's base URL and streaming path.
- Keeps service addresses out of controller code.

### `config/WebClientConfig.java`

**Purpose:** Creates outbound HTTP clients.

- Creates one WebClient for P1 and one for P2.
- Uses Spring's auto-configured `WebClient.Builder`.
- This is important for Spring-managed observability context propagation.
- Do not replace it with an unrelated raw builder when relying on Spring Boot tracing.

### `config/SecurityConfig.java`

**Purpose:** Separates local smoke-test security from the default JWT-protected profile.

- `dev` profile permits requests to make local testing easy.
- The default profile uses Spring OAuth2 Resource Server JWT validation.
- Configure a real issuer URI for Keycloak or Entra before using the default profile.
- Add the Day 44 role converter, audience validation and endpoint-specific RBAC from your existing project.
- Never deploy with `dev` active.

### `controller/UnifiedWorkController.java`

**Purpose:** Defines the public P3 routes used by the browser.

- `/api/v1/work/rag/stream` routes to P1.
- `/api/v1/work/exceptions/stream` routes to P2.
- The controller does not know internal backend URLs or perform retrieval/agent work.
- Keep request DTOs aligned with the actual P1/P2 contracts rather than accepting arbitrary maps in a hardened production API.

### `service/BackendRoutingService.java`

**Purpose:** Performs backend proxy calls.

- `askP1()` selects the P1 WebClient and P1 streaming path.
- `investigateP2()` selects the P2 WebClient and P2 streaming path.
- `forward()` sends JSON, requests `text/event-stream`, decodes SSE events and relays their event name, ID, retry value and data.
- It does not buffer the entire response.
- Add explicit connect/response timeouts, service credentials, error mapping and cancellation policy for production.
- If your Day 43 `SseProxyService` already has these capabilities, reuse it instead of maintaining two proxy implementations.

### `resources/application.yml`

**Purpose:** Central configuration.

- `server.port`: P3's local port.
- `spring.security.oauth2.resourceserver.jwt.issuer-uri`: issuer used by JWT validation in the non-dev profile.
- `p3.backends`: P1/P2 URLs and paths.
- `management.tracing.sampling.probability`: local trace sampling configuration.
- Environment variables allow URLs to differ between local and container environments.

## 4. P1 class-by-class explanation

### `src/main.py`

**Purpose:** FastAPI application and demonstration RAG endpoint.

- Defines `AskRequest` with a prompt field.
- Defines `/ask/stream`, which returns an SSE response.
- Creates a demonstration answer only to test the gateway and trace flow.
- Replace `event_stream()` with your existing Day 10–20 RAG pipeline: embedding, hybrid retrieval, RRF, reranking, evidence sufficiency, generation and citation validation.
- Keep the actual request/response contract synchronized with P3.

### `src/telemetry.py`

**Purpose:** Configures OpenTelemetry for P1.

- Creates a `TracerProvider` with a `service.name` resource attribute.
- Exports spans to the Collector using OTLP HTTP.
- Instruments incoming FastAPI requests.
- Instruments outgoing HTTPX requests.
- Returns a tracer for custom spans.
- In production, flush/shut down the provider during application shutdown and avoid multiple provider initializations.

## 5. P2 class-by-class explanation

### `src/main.py`

**Purpose:** FastAPI endpoint representing the agent workflow.

- Defines the investigation request schema.
- Exposes `/stream-analysis`.
- Creates spans for the sample workflow.
- Calls P1 using HTTPX to demonstrate cross-service propagation.
- Emits progress and result events as SSE.
- Replace the sample logic with your existing Day 34–42 LangGraph workflow, including checkpointing, audit trail, approvals, retries and escalation.
- The sample HTTP call consumes P1's streaming response before continuing. Your real investigator should parse and use the returned evidence rather than only recording the HTTP status.

### `src/telemetry.py`

**Purpose:** Configures OpenTelemetry for P2.

- Sets `service.name=p2-agent`.
- Instruments FastAPI server requests.
- Instruments HTTPX client requests.
- Exports spans to the Collector.
- HTTPX instrumentation injects trace context into the P2-to-P1 call.

### `src/telemetry_helpers.py`

**Purpose:** Adds custom spans around individual agents.

- `agent_span("triage")` creates a span named `p2.agent.triage`.
- Adds a low-risk `agent.name` attribute.
- Records exceptions and marks the span as failed.
- Wrap each real LangGraph node's existing logic with this helper.
- Do not attach raw prompts, sequence data, PII, tokens or secrets to span attributes.

## 6. React file-by-file explanation

### `src/main.jsx`

Mounts the React application into the `root` element.

### `src/App.jsx`

Owns the UI state:

- selected mode (`rag` or `exceptions`);
- prompt text;
- list of streamed events;
- loading state;
- errors;
- stream cancellation.

It calls the gateway API abstraction rather than calling P1 or P2 itself.

### `src/components/ModeSelector.jsx`

Displays the two modes and tells the parent component when the user switches modes.

### `src/api/gatewayApi.js`

- Builds the P3 URL.
- Gets an access token from the authentication adapter.
- Chooses one of the two P3 paths.
- Sends a POST request.
- Reads the response body as a stream.
- Parses SSE event/data lines and calls `onEvent`.
- Uses `AbortController` signal to stop reading when requested.
- For robust production SSE, add complete handling for `id`, `retry`, comments, multiline data, reconnect/replay and the final partial frame.

### `src/auth.js`

A placeholder adapter for the OIDC client.

- It is not a production authentication implementation.
- Replace `getAccessToken()` with the access-token method from your existing Keycloak or Entra client.
- Never embed client secrets or provider API keys in React.

### `src/styles.css`

Contains presentation styles only; it does not affect routing or backend behavior.

## 7. Observability files

### `observability/otel-collector-config.yaml`

- Receives OTLP over gRPC on port 4317 and HTTP on 4318 inside the Compose network.
- Batches spans.
- Exports traces to Jaeger's OTLP receiver.
- Emits basic diagnostic output to the Collector logs.

### `docker-compose.yml`

Starts Jaeger and the Collector.

- Jaeger UI: `http://localhost:16686`
- Host OTLP gRPC port: `4317`
- Host OTLP HTTP port: `4318`
- The Compose file uses Jaeger and Collector versions pinned for this starter. Review and update them deliberately rather than using `latest`.

## 8. What is intentionally not reimplemented

This starter does not recreate the entire codebase from Days 10–47. Merge the following existing capabilities into P3/P1/P2:

| Existing capability | Where it belongs |
|---|---|
| P1 retrieval, reranking, evidence and citations | P1 |
| P2 supervisor, triage, investigator, resolver | P2 |
| P2 Postgres checkpointing and HITL approvals | P2 |
| P2 audit events and reliability | P2 |
| JWT role conversion and audience checks | P3 |
| Redis user/team quotas | P3 |
| Model routing and fallback | P3 or centralized model service |
| PII masking and injection filtering | P3, with checks at other trust boundaries |
| Output schema validation | P3 and task-specific backend boundaries |
| Durable append-only audit | P3 |
| Langfuse traces and LLM cost tracking | P1/P2/P3 as appropriate |
| OpenTelemetry distributed traces | P3, P1 and P2 |

## 9. Trace interpretation

A P2 request that calls P1 should have one trace ID across these spans:

```text
p3-gateway: inbound POST /api/v1/work/exceptions/stream
  └── p3-gateway: outbound POST to P2
       └── p2-agent: inbound POST /stream-analysis
            └── p2-agent: p2.workflow
                 ├── p2.agent.supervisor
                 ├── p2.agent.triage
                 ├── p2.agent.investigator
                 │    └── p2-agent: outbound HTTPX POST to P1
                 │         └── p1-rag: inbound POST /ask/stream
                 │              └── p1-rag: p1.answer_generation
                 └── p2.agent.resolver
```

The trace ID is shared; each span has its own span ID. A resumed workflow after a human approval or process restart may need a new trace linked to the original trace through a span link.

## 10. Final integration checklist

- Confirm the P1 and P2 request schemas and SSE event names.
- Replace sample P1/P2 logic with your actual existing services.
- Replace the auth placeholder with your OIDC client.
- Disable the P3 dev profile outside local development.
- Add service-to-service authentication for P3 → P1/P2.
- Merge Day 43–47 P3 controls and preserve P2 approval enforcement.
- Verify `traceparent` is propagated on P3 → P2 and P2 → P1.
- Confirm Jaeger displays the same trace ID across all three services.
- Ensure telemetry excludes secrets, tokens, raw prompts containing PII and sensitive biological data.
