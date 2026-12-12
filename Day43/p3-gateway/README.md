# Day 43: P3 API Gateway

P3 is a reactive Spring Boot gateway for the computational-biology P1 and P2
services. It validates incoming requests, applies a per-user request quota,
forwards requests to the configured backend, streams Server-Sent Events (SSE)
back to the caller, and records request outcomes in PostgreSQL.

## Features

- Proxies P1 question requests and P2 exception-analysis requests.
- Streams backend SSE responses without buffering the complete response.
- Adds a generated `X-Request-ID` to each upstream request.
- Rejects empty requests, sensitive top-level fields, invalid text values, and
  inputs longer than the configured limit.
- Limits each user to 20 requests per minute by default.
- Records `STARTED`, `COMPLETED`, `FAILED`, and `CANCELLED` outcomes.
- Allows unauthenticated requests in the default `dev` profile and validates
  JWTs in non-development profiles.

## Architecture

```text
Client
  |
  | POST request
  v
P3 Gateway (Spring WebFlux, port 8081)
  |-- guardrails and quota
  |-- audit event in PostgreSQL
  |-- SSE proxy --> P1 service
  `-- SSE proxy --> P2 service
```

| Path | Purpose |
| --- | --- |
| `src/main/java/com/computationalbiology/p3/controller/GatewayController.java` | HTTP endpoints and request lifecycle |
| `src/main/java/com/computationalbiology/p3/service/SseProxyService.java` | Proxies upstream SSE streams |
| `src/main/java/com/computationalbiology/p3/service/GuardrailService.java` | Validates request fields and input length |
| `src/main/java/com/computationalbiology/p3/service/QuotaService.java` | Enforces the per-user in-memory quota |
| `src/main/java/com/computationalbiology/p3/service/AuditService.java` | Writes audit outcomes to PostgreSQL |
| `sql/schema.sql` | Audit table and indexes |

## Requirements

- Java 21
- PostgreSQL
- P1 and/or P2 backend services
- The included Maven Wrapper (`mvnw.cmd` on Windows)

## Configuration

The defaults are defined in `src/main/resources/application.yml`:

| Environment variable/property | Default | Description |
| --- | --- | --- |
| `SPRING_PROFILES_ACTIVE` | `dev` | `dev` permits requests without authentication; other profiles require JWT authentication |
| `P3_DATABASE_URL` | `jdbc:postgresql://localhost:5433/vectordb` | PostgreSQL JDBC URL |
| `P3_DATABASE_USERNAME` | `appuser` | Database user |
| `P3_DATABASE_PASSWORD` | `appsecret` | Database password |
| `P1_BASE_URL` | `http://localhost:8001` | P1 service base URL |
| `P1_ASK_PATH` | `/ask/stream` | P1 streaming path |
| `P2_BASE_URL` | `http://localhost:8000` | P2 service base URL |
| `P2_STREAM_PATH` | `/stream-analysis` | P2 streaming path |
| `P3_QUOTA_REQUESTS_PER_MINUTE` | `20` | Requests per minute per user |
| `P3_GUARDRAILS_MAX_INPUT_LENGTH` | `20000` | Maximum length of `question` and `observations` |

Set environment variables in the process or IDE launch configuration; Spring
Boot does not automatically load a project `.env` file.

For example, in PowerShell:

```powershell
$env:P3_DATABASE_URL = "jdbc:postgresql://localhost:5433/vectordb"
$env:P3_DATABASE_USERNAME = "appuser"
$env:P3_DATABASE_PASSWORD = "replace-with-your-local-password"
$env:P1_BASE_URL = "http://localhost:8001"
$env:P2_BASE_URL = "http://localhost:8000"
```

Do not commit real passwords or tokens. The values above are local examples;
use the connection details for your own PostgreSQL and backend services.

### Production authentication

Set `SPRING_PROFILES_ACTIVE=prod` and configure `JWT_ISSUER_URI`. Requests
must then include a valid bearer token:

```http
Authorization: Bearer <access-token>
```

Use an actual token from your identity provider; never put tokens in source
control or logs.

## Database setup

Create the database and user if they do not already exist. Then, from the
`p3-gateway` project directory, apply the audit schema:

```powershell
psql -h localhost -p 5433 -U appuser -d vectordb -v ON_ERROR_STOP=1 -f ".\sql\schema.sql"
```

Change the host, port, user, or database to match `P3_DATABASE_URL`. This
command requires the PostgreSQL client (`psql`) to be installed and available
on `PATH`. The gateway writes to `public.p3_audit_events`.

## Build, test, and run

Run these commands from the `p3-gateway` project directory.

Run the test suite:

```powershell
.\mvnw.cmd test
```

Build the application:

```powershell
.\mvnw.cmd clean package
```

Start the gateway:

```powershell
.\mvnw.cmd spring-boot:run
```

The default server port is `8081`. The P1 and P2 services and PostgreSQL must
be reachable at their configured addresses. The gateway exposes
<http://localhost:8081/actuator/health> for health checks.

## API endpoints

Both endpoints accept JSON and return `text/event-stream`.

| Method | Endpoint | Upstream |
| --- | --- | --- |
| `POST` | `/api/v1/p1/ask/stream` | P1 `POST /ask/stream` |
| `POST` | `/api/v1/p2/exceptions/stream` | P2 `POST /stream-analysis` |

Example P1 request:

```json
{
  "question": "What could cause low read quality in a sequencing run?"
}
```

Example P2 request:

```json
{
  "exception_id": "105",
  "exception_type": "LOW_READ_QUALITY",
  "observations": "Read quality score is below the configured threshold."
}
```

Example PowerShell request to P1:

```powershell
curl.exe -N -X POST "http://localhost:8081/api/v1/p1/ask/stream" `
  -H "Content-Type: application/json" `
  -H "Accept: text/event-stream" `
  -d '{"question":"What could cause low read quality in a sequencing run?"}'
```

The gateway forwards the request body and streams the upstream events. Event
names and payloads are defined by the P1/P2 backend, for example:

```text
event: message
data: {"content":"Low read quality may result from degraded samples or sequencing errors."}

event: complete
data: {"status":"completed"}
```

The event names above are illustrative; the gateway does not create or
normalize the backend's SSE event format.

## Request validation and limits

- The request body must be a non-empty JSON object.
- Top-level `api_key`, `password`, `database_url`,
  `writer_database_url`, and `authorization` fields are rejected.
- If present, `question` and `observations` must be strings with no null
  characters and no more than 20,000 characters by default.
- Requests over the per-user quota receive HTTP `429`.
- Invalid fields receive HTTP `400`; oversized text receives HTTP `413`.

## Audit records

Each request gets a UUID and the gateway sends it upstream in the
`X-Request-ID` header. The audit table stores the request ID, authenticated
user (or `local-dev-user` in development), route, outcome, and timestamp.

Example query:

```sql
SELECT request_id, user_id, route, outcome, created_at
FROM public.p3_audit_events
ORDER BY created_at DESC
LIMIT 20;
```

## Notes

- The development security profile permits all requests and should not be
  exposed publicly.
- The quota is held in application memory, so it resets on restart and is not
  shared across multiple gateway instances.
- Configure exact trusted backend URLs and a production JWT issuer before
  deployment.