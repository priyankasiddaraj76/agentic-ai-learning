
# Day 48 — Computational Biology Assistant (P1 + P2 + P3 + OpenTelemetry)

This is a **self-contained Day 48 integration starter**. It demonstrates:
- P3 Spring Boot gateway as the only browser-facing API.
- P1 FastAPI RAG service and P2 FastAPI agent-workflow service behind P3.
- One React frontend with Document Q&A (P1) and Exception Investigation (P2) modes.
- OpenTelemetry trace propagation from P3 to P2 and from P2 to P1.
- Jaeger as the trace viewer, with an OpenTelemetry Collector between services.

## Important scope and assumptions

This ZIP is a coherent starter project, **not a copy of your previous Day 10–47 source code**. Your exact earlier P1/P2 API signatures, LangGraph nodes, PostgreSQL repositories, JWT role converter, Redis quota implementation, Day 47 guardrails, and model-routing adapter were not present as source files in this request. Therefore:

1. `p1-rag` and `p2-agent` contain small demonstration APIs with the same integration boundaries, not your complete original RAG or LangGraph implementations.
2. The P2 sample calls P1 to demonstrate a single distributed trace across all three services. Replace the demonstration logic with your existing graph and retrieval functions.
3. P3 is an integration gateway starter. It includes JWT resource-server configuration, proxy endpoints and tracing, but does not recreate every Day 43–47 capability. Merge your existing quota, guardrail, audit, approval and model-routing services into it.
4. The sample uses a development security profile that permits requests for local smoke tests. Do not expose it publicly. Production must use your configured Keycloak/Entra issuer, audience validation, RBAC, and service-to-service authentication.
5. Endpoint paths and payloads are explicit contracts in this starter. Adapt them to your actual P1/P2 Pydantic models before merging.
6. The React sample expects an OIDC access-token provider at `frontend/src/auth.js`. A development stub is included only to make the integration point obvious; replace it with your actual Keycloak or Entra client.

## Architecture

```text
React frontend
  ├── POST /api/v1/work/rag/stream
  └── POST /api/v1/work/exceptions/stream
             |
             v
       P3 Spring Boot gateway
        |                 |
        v                 v
      P1 FastAPI        P2 FastAPI + LangGraph integration point
                            |
                            +------ HTTP call ------> P1 FastAPI

P3, P1 and P2 -- OTLP --> OpenTelemetry Collector --> Jaeger
```

## Project tree

```text
day48-computational-biology/
├── docker-compose.yml
├── .gitignore
├── README.md
├── observability/
│   └── otel-collector-config.yaml
├── p3-gateway/
│   ├── pom.xml
│   └── src/main/
│       ├── java/com/biology/gateway/
│       │   ├── P3GatewayApplication.java
│       │   ├── config/
│       │   │   ├── BackendProperties.java
│       │   │   └── WebClientConfig.java
│       │   ├── controller/UnifiedWorkController.java
│       │   └── service/BackendRoutingService.java
│       └── resources/application.yml
├── p1-rag/
│   ├── requirements.txt
│   └── src/
│       ├── __init__.py
│       ├── main.py
│       └── telemetry.py
├── p2-agent/
│   ├── requirements.txt
│   └── src/
│       ├── __init__.py
│       ├── main.py
│       ├── telemetry.py
│       └── telemetry_helpers.py
└── frontend/
    ├── package.json
    ├── index.html
    ├── .env.example
    └── src/
        ├── main.jsx
        ├── App.jsx
        ├── styles.css
        ├── auth.js
        ├── api/gatewayApi.js
        └── components/ModeSelector.jsx
```

## Logic of each project

### P3 — Spring Boot gateway

- `P3GatewayApplication.java`: starts the Spring Boot application and scans configuration properties.
- `BackendProperties.java`: maps P1 and P2 base URLs and endpoint paths from `application.yml`.
- `WebClientConfig.java`: creates dedicated P1/P2 WebClients using Spring's auto-configured `WebClient.Builder`. This is important when using Spring Boot/Micrometer tracing so trace context can be propagated.
- `UnifiedWorkController.java`: exposes the two browser-facing routes. The React app never calls P1/P2 directly.
- `BackendRoutingService.java`: forwards JSON requests to P1 or P2 and streams Server-Sent Events back to the browser.
- `application.yml`: defines ports, internal backend URLs, paths, and JWT issuer settings.

The sample uses Spring Boot 3.4.x / Java 21. The development profile permits unauthenticated requests for local integration tests. The default profile expects a JWT issuer. For production, add your Day 44 role converter, audience validation, approval endpoint, Day 45 Redis quotas, Day 47 guardrails, durable audit writes, and service credentials.

### P1 — FastAPI RAG integration boundary

- `main.py`: sample `/ask/stream` endpoint. It emits a small SSE response so the P3-to-P1 route can be smoke-tested. Replace the demonstration answer with your actual retrieval, reranking, evidence check, citation validation and generation pipeline.
- `telemetry.py`: configures an OpenTelemetry SDK, FastAPI server instrumentation, HTTPX client instrumentation, and OTLP export.

### P2 — FastAPI agent integration boundary

- `main.py`: sample `/stream-analysis` endpoint. It calls P1 over HTTPX and emits progress/result events. Replace the demonstration flow with your existing LangGraph supervisor/triage/investigator/resolver workflow, persistent checkpointer, audit events and human approval interrupt.
- `telemetry.py`: configures OpenTelemetry and instruments FastAPI/HTTPX.
- `telemetry_helpers.py`: provides a helper for custom spans around individual agent nodes. Use it inside your real LangGraph node functions.

### React frontend

- `main.jsx`: mounts the React application.
- `App.jsx`: owns mode selection, prompt entry, streaming state, errors and event display.
- `ModeSelector.jsx`: switches between P1 Document Q&A and P2 Exception Investigation.
- `gatewayApi.js`: calls only P3, sends the OIDC access token, reads POST-based SSE using `fetch()` and a stream reader.
- `auth.js`: placeholder authentication adapter. Replace it with your existing OIDC client; never put client secrets or API keys in browser code.
- `styles.css`: basic layout.

### Observability

- `otel-collector-config.yaml`: receives OTLP over HTTP and gRPC, batches spans, and exports them to Jaeger.
- `docker-compose.yml`: starts the Collector and Jaeger UI.
- Jaeger UI: http://localhost:16686
- Collector OTLP HTTP: http://localhost:4318
- Collector OTLP gRPC: localhost:4317

## Prerequisites

- Java 21
- Maven 3.9+
- Python 3.11 or 3.12 recommended
- Node.js 20+
- Docker Desktop with Docker Compose
- Your existing Keycloak/Entra setup for authenticated use (optional for local development profile)

## Run locally (PowerShell)

Open four or more terminals from the extracted project folder.

### 1. Start observability

```powershell
docker compose up -d
docker compose ps
```

Open Jaeger at http://localhost:16686.

### 2. Start P1

```powershell
cd p1-rag
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
$env:OTEL_SERVICE_NAME = "p1-rag"
$env:OTEL_EXPORTER_OTLP_TRACES_ENDPOINT = "http://localhost:4318/v1/traces"
$env:OTEL_EXPORTER_OTLP_PROTOCOL = "http/protobuf"
uvicorn src.main:app --host 0.0.0.0 --port 8001
```

### 3. Start P2

```powershell
cd p2-agent
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
$env:OTEL_SERVICE_NAME = "p2-agent"
$env:OTEL_EXPORTER_OTLP_TRACES_ENDPOINT = "http://localhost:4318/v1/traces"
$env:OTEL_EXPORTER_OTLP_PROTOCOL = "http/protobuf"
uvicorn src.main:app --host 0.0.0.0 --port 8000
```

### 4. Start P3 (development profile)

```powershell
cd p3-gateway
$env:SPRING_PROFILES_ACTIVE = "dev"
$env:P1_BASE_URL = "http://localhost:8001"
$env:P2_BASE_URL = "http://localhost:8000"
mvn spring-boot:run
```

The `dev` profile is deliberately permissive and is only for local testing. The Java project uses Spring Boot's tracing support; set an OTLP endpoint in the environment or add the relevant management tracing properties when you merge it into your existing Day 43–47 P3 project. Do not run a production profile without configuring a real issuer and role policy.

### 5. Start React

```powershell
cd frontend
npm install
Copy-Item .env.example .env
npm run dev
```

Open http://localhost:5173.

The included `auth.js` returns a placeholder development token. It is accepted only by the P3 `dev` profile. Replace it with your OIDC integration before using real authentication.

## Smoke tests

P1 directly:

```powershell
Invoke-WebRequest -Uri "http://localhost:8001/ask/stream" `
  -Method POST -ContentType "application/json" `
  -Body '{"prompt":"Explain FASTQ read quality."}'
```

P2 directly:

```powershell
Invoke-WebRequest -Uri "http://localhost:8000/stream-analysis" `
  -Method POST -ContentType "application/json" `
  -Body '{"prompt":"Investigate low read quality for sample S-102."}'
```

P1 through P3 (development profile):

```powershell
Invoke-WebRequest -Uri "http://localhost:8081/api/v1/work/rag/stream" `
  -Method POST -ContentType "application/json" `
  -Body '{"prompt":"Explain FASTQ read quality."}'
```

P2 through P3:

```powershell
Invoke-WebRequest -Uri "http://localhost:8081/api/v1/work/exceptions/stream" `
  -Method POST -ContentType "application/json" `
  -Body '{"prompt":"Investigate low read quality for sample S-102."}'
```

In Jaeger, search for service `p3-gateway`, open the request trace, and verify child spans for P1 or P2. For a P2 request, the P2 sample calls P1, so the same trace should include all three services.

## Trace propagation notes

- P3 uses Spring's auto-configured WebClient builder. Do not replace it with `WebClient.builder()` if relying on Spring Boot's automatic propagation.
- P1 and P2 use FastAPI and HTTPX OpenTelemetry instrumentation.
- W3C Trace Context (`traceparent`) carries trace context between services.
- If all services run on the host, use `http://localhost:4318`. If they run inside the same Compose network, use `http://otel-collector:4318`.
- A trace ID is observability metadata, not authentication.
- Long-running workflows resumed after a human approval or process restart need explicit trace linking. A trace context does not automatically survive a persisted LangGraph checkpoint.

## Production hardening checklist

- Replace the development authentication adapter/profile with real OIDC authentication, issuer and audience validation, and RBAC.
- Protect P1/P2 internal endpoints with service-to-service authentication and network controls.
- Merge the actual Day 45 Redis quotas, Day 47 PII/injection/output guardrails, audit logging, model routing and approval endpoints into P3.
- Ensure P2 independently enforces approval against the exact workflow, exception and proposed action.
- Replace the P1/P2 demonstration APIs with the existing RAG and LangGraph projects.
- Align request schemas, SSE event names and usage events with your actual backend contracts.
- Configure CORS for the exact frontend origin.
- Do not record raw prompts, PII, access tokens, FASTQ contents, secrets or unrestricted tool outputs in traces.
- Pin container image versions instead of `latest` for reproducible deployments.
- Use TLS, authentication and network restrictions for Collector and Jaeger endpoints.
- Configure sampling, retention, access controls and monitoring for the telemetry backend.
- Flush the Python tracer provider during application shutdown in production.
- Add tests for P1/P2 proxy routing, JWT authorization, SSE cancellation, trace propagation and human approval.

## Expected trace shape

```text
p3-gateway: POST /api/v1/work/exceptions/stream
  └── p2-agent: POST /stream-analysis
       ├── p2.agent.supervisor
       ├── p2.agent.triage
       ├── p2.agent.investigator
       │    └── p1-rag: POST /ask/stream
       │         ├── p1.embedding
       │         ├── p1.hybrid_retrieval
       │         └── p1.answer_generation
       └── p2.agent.resolver
```

The P1/P2 custom agent/retrieval spans shown above are integration points to add around your real functions. The sample project includes a P2 HTTP call to P1 to demonstrate distributed trace propagation.
