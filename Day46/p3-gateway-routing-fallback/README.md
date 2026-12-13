# Day 46: Resilient Model Routing and Fallback

Day 46 extends the P3 gateway with task-based model selection and a
Resilience4j-backed primary/fallback flow. Classification-style work is routed
to a lower-cost model profile, while reasoning work uses a stronger profile.
If the primary model is unavailable, the gateway can retry it and then try the
configured fallback.

## Important implementation note

The application entry point is in `com.computationalbiology.p3`, but the
model-routing classes currently declare packages under `com.biology.gateway`.
Spring Boot's default component and configuration-properties scans start from
the application package, so the model controller and routing service are not
currently discovered by the running application. Align these packages before
expecting `POST /api/v1/models/generate` to be available. The routing behavior
below describes the implementation in source once it is registered.

The supplied `docker-compose.yml` also references a root `Dockerfile` and a
`frontend/p2-ui` directory that are not present in this folder. It does not
define a container for the Java gateway; use separately running PostgreSQL,
Redis, P1, and P2 services unless those Compose build contexts are supplied.

## Components

- **P3 gateway:** Spring Boot WebFlux service on port `8081`.
- **Model routing:** selects a primary/fallback pair based on task category.
- **Resilience:** applies per-model retries, timeouts, and circuit breakers.
- **P1/P2 proxy routes:** relays server-sent events from the configured
  backends.
- **Quota and audit support:** Redis stores request/token counters; PostgreSQL
  stores gateway audit events.
- **Security:** validates JWTs and maps the token's `roles` claim to Spring
  authorities.

## Model routing behavior

| Task | Profile | Default primary | Default fallback |
| --- | --- | --- | --- |
| `CLASSIFICATION` | Classification | `cheap-model` | `cheap-backup-model` |
| `EXTRACTION` | Classification | `cheap-model` | `cheap-backup-model` |
| `SUMMARIZATION` | Classification | `cheap-model` | `cheap-backup-model` |
| `REASONING` | Reasoning | `strong-model` | `strong-backup-model` |
| `RESOLUTION_PLANNING` | Reasoning | `strong-model` | `strong-backup-model` |

The routing service attempts the primary model first. It retries according to
the configured policy and attempts the fallback for availability failures
(connection errors, timeouts, HTTP `429` or `5xx`, or an open circuit breaker).
Other HTTP `4xx` responses are not treated as availability failures. If the
fallback also fails, that error is returned to the caller.

The default resilience settings in `application.yml` are:

- Request timeout: `20s`
- Maximum retry attempts: `3`, with `500ms` between retries
- Circuit breaker: a 10-call sliding window, at least 5 calls before evaluating
  the failure rate, a 50% failure threshold, and a 30-second open period

The configured model endpoint receives a JSON request containing `model` and
`prompt`; a bearer token is sent when an API key is configured. The endpoint
must return JSON with an `output` property.

## API

| Method | Path | Purpose |
| --- | --- | --- |
| `POST` | `/api/v1/models/generate` | Select a model by task and return generated output. Not currently registered until the package-scan mismatch above is fixed. |
| `POST` | `/api/v1/p1/ask/stream` | Proxy a P1 server-sent event stream. |
| `POST` | `/api/v1/p2/exceptions/stream` | Proxy a P2 server-sent event stream. |
| `POST` | `/api/v1/p2/approvals` | Forward an approval decision to P2; requires the `ops-approver` role. |
| `GET` | `/actuator/health` | Public health check. |

Other gateway routes require a valid JWT. The streaming routes also require a
JWT subject and a nonblank `team_id` claim to enforce quotas. Default limits
are 20 requests per user per minute, 200 per team per minute, 100,000 estimated
tokens per user per UTC day, and 1,000,000 per team per UTC day. Quota errors
return HTTP `429`, a `QUOTA_EXCEEDED` body, and a `Retry-After` header.
Token counts are character-based estimates rather than provider-reported usage.

### Model request and response

The model request fields are:

```json
{
  "task": "CLASSIFICATION",
  "prompt": "Classify this sample."
}
```

The model response shape is:

```json
{
  "output": "Example classification result",
  "selectedModel": "cheap-backup-model",
  "fallbackUsed": true
}
```

This example shows the response DTO after fallback. The route is not currently
available until the model classes are included in the application's component
scan.

### Streaming request example

Set `GATEWAY_TOKEN` to a JWT accepted by the configured issuer. The token must
contain a `team_id` claim for streaming requests.

```powershell
curl.exe -N -X POST "http://localhost:8081/api/v1/p1/ask/stream" `
  -H "Authorization: Bearer $env:GATEWAY_TOKEN" `
  -H "Content-Type: application/json" `
  -H "Accept: text/event-stream" `
  -d '{"question":"Summarize the evidence for this finding."}'
```

The gateway relays P1/P2 SSE events; the event names and data depend on the
backend. A typical SSE frame has this form:

```text
data: <event data returned by the backend>
```

## Configuration

Set the following environment variables before starting the application:

| Variable | Purpose | Default |
| --- | --- | --- |
| `JWT_ISSUER_URI` | JWT issuer used for token validation | Required |
| `JWT_AUDIENCE` | Expected JWT audience | Required |
| `P3_DATABASE_URL` | PostgreSQL JDBC URL | `jdbc:postgresql://localhost:5433/vectordb` |
| `P3_DATABASE_USERNAME` | PostgreSQL user | `appuser` |
| `P3_DATABASE_PASSWORD` | PostgreSQL password | `appsecret` |
| `REDIS_HOST` | Redis host | `localhost` |
| `REDIS_PORT` | Redis port | `6379` |
| `REDIS_PASSWORD` | Redis password | Empty |
| `P1_BASE_URL` | P1 base URL | `http://localhost:8001` |
| `P2_BASE_URL` | P2 base URL | `http://localhost:8000` |

Model endpoint variables configured in `application.yml`:

- `CHEAP_MODEL_URL`, `CHEAP_MODEL_NAME`, `CHEAP_MODEL_API_KEY`
- `CHEAP_BACKUP_MODEL_URL`, `CHEAP_BACKUP_MODEL_NAME`,
  `CHEAP_BACKUP_MODEL_API_KEY`
- `STRONG_MODEL_URL`, `STRONG_MODEL_NAME`, `STRONG_MODEL_API_KEY`
- `STRONG_BACKUP_MODEL_URL`, `STRONG_BACKUP_MODEL_NAME`,
  `STRONG_BACKUP_MODEL_API_KEY`

Use your model provider's compatible URL, model identifier, and secret key.
Do not commit real credentials.

## Local setup

Requirements: JDK 21, PostgreSQL, Redis, and PowerShell on Windows.

1. Start PostgreSQL on port `5433` and Redis on port `6379`, or update the
   corresponding environment variables.
2. Create the audit table using the SQL client installed on your machine:

   ```powershell
   psql -h localhost -p 5433 -U appuser -d vectordb `
     -v ON_ERROR_STOP=1 -f ".\sql\schema.sql"
   ```

3. Configure the required JWT issuer and audience and the database/Redis
   connection variables shown above. Configure the P1/P2 URLs if they are not
   running on their defaults.
4. Run the tests:

   ```powershell
   .\mvnw.cmd test
   ```

5. Start the gateway:

   ```powershell
   .\mvnw.cmd spring-boot:run
   ```

The gateway listens at `http://localhost:8081`. The P1 and P2 services must be
started separately for proxy routes to work.

## Project layout

```text
src/main/java/     Gateway, controllers, security, and model-routing source
src/main/resources/ Spring configuration
sql/schema.sql     PostgreSQL audit-event table and indexes
src/test/java/     Application, security, quota, and token-estimator tests
```

## Security and operations

- Approval requests require the `ops-approver` role, supplied in the JWT
  `roles` claim. Other role authorities are preserved.
- Keep model API keys, JWT configuration, and database/Redis credentials in
  environment variables or a secret manager.
- Restrict access to Redis and PostgreSQL and use TLS/production credentials
  for deployed services.
- The model router currently has no dedicated integration test in this
  project, and the package-scan mismatch prevents its endpoint from being
  registered until corrected.