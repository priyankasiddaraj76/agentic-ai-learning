# Day 44: P3 Gateway RBAC

Day 44 extends the P3 reactive Spring Boot gateway with JWT authentication and
role-based authorization for P2 approval decisions. The gateway proxies
Server-Sent Event (SSE) streams from P1 and P2, applies request guardrails and
per-user quotas, and records request outcomes in PostgreSQL.

## Features

- Proxies P1 question and P2 exception-analysis requests as SSE.
- Adds a generated `X-Request-ID` to requests forwarded to the backends.
- Applies input validation and a configurable per-user request quota.
- Persists gateway request outcomes in PostgreSQL.
- Requires a valid JWT for gateway endpoints, except the public health check.
- Restricts the P2 approval endpoint to the `ops-approver` role.
- Forwards an approval decision to P2 using the subject from the authenticated
  JWT as the reviewer identity.

## Architecture

```text
Client with JWT
     |
     v
P3 Gateway (Spring WebFlux, port 8081)
  |-- authentication and authorization
  |-- guardrails, quota, and PostgreSQL audit
  |-- SSE proxy -----------------> P1 backend
  |-- SSE proxy -----------------> P2 backend
  `-- approver-only decision ----> P2 resume endpoint
```

| Path | Responsibility |
| --- | --- |
| `src/main/java/com/computationalbiology/p3/controller/GatewayController.java` | P1/P2 streaming routes and request lifecycle |
| `src/main/java/com/computationalbiology/p3/controller/ApprovalController.java` | Authenticated P2 approval endpoint |
| `src/main/java/com/computationalbiology/p3/security/SecurityConfig.java` | JWT resource-server and URL authorization rules |
| `src/main/java/com/computationalbiology/p3/config/JwtRoleConverter.java` | Intended JWT role-to-authority conversion |
| `src/main/java/com/computationalbiology/p3/service/GuardrailService.java` | Request validation |
| `src/main/java/com/computationalbiology/p3/service/QuotaService.java` | In-memory, per-user quota |
| `src/main/java/com/computationalbiology/p3/service/AuditService.java` | PostgreSQL request audit |
| `src/main/java/com/computationalbiology/p3/service/SseProxyService.java` | SSE forwarding to P1/P2 |
| `src/main/java/com/computationalbiology/p3/service/ApprovalService.java` | Forwards authorized approval decisions to P2 |
| `sql/schema.sql` | Audit table and indexes |

## Important: RBAC implementation is incomplete

`JwtRoleConverter.java` is currently an empty file, but `SecurityConfig` uses
`new JwtRoleConverter()`. The project therefore cannot compile as checked in
until that class is implemented. The approval authorization tests use mocked
JWT authorities and do not verify conversion of real JWT role claims.

The security rules expect the approver authority `ROLE_ops-approver` (Spring
role `ops-approver`). Before running or deploying the gateway, implement and
test conversion from the role claim used by your identity provider, then run
the test suite. Do not assume the provider's claim format from the examples
below.

## Requirements

- Java 21
- PostgreSQL
- P1 and P2 backend services reachable by the gateway
- An OAuth 2.0 / OpenID Connect issuer that issues JWTs with the configured
  audience and role claim
- Maven, or the included Maven Wrapper (`mvnw.cmd` on Windows)

## Configuration

Configuration is read from environment variables and
`src/main/resources/application.yml`. Spring Boot does not load a `.env` file
automatically.

| Variable | Default | Description |
| --- | --- | --- |
| `JWT_ISSUER_URI` | Required | JWT issuer URI |
| `JWT_AUDIENCE` | Required | Expected JWT audience |
| `P3_DATABASE_URL` | `jdbc:postgresql://localhost:5433/vectordb` | PostgreSQL JDBC URL |
| `P3_DATABASE_USERNAME` | `appuser` | Database user |
| `P3_DATABASE_PASSWORD` | `appsecret` | Database password |
| `P1_BASE_URL` | `http://localhost:8001` | P1 backend base URL |
| `P1_ASK_PATH` | `/ask/stream` | P1 SSE endpoint path |
| `P2_BASE_URL` | `http://localhost:8000` | P2 backend base URL |
| `P2_STREAM_PATH` | `/stream-analysis` | P2 SSE endpoint path |
| `P2_APPROVAL_PATH` | `/api/p2/runs/{threadId}/resume` | P2 approval/resume endpoint path |
| `P3_QUOTA_REQUESTS_PER_MINUTE` | `20` | Requests per minute per user |
| `P3_GUARDRAILS_MAX_INPUT_LENGTH` | `20000` | Maximum length for `question` and `observations` |

Example PowerShell configuration (replace placeholders with values from your
own services):

```powershell
$env:JWT_ISSUER_URI = "https://identity.example.com/issuer"
$env:JWT_AUDIENCE = "p3-gateway"
$env:P3_DATABASE_URL = "jdbc:postgresql://localhost:5433/vectordb"
$env:P3_DATABASE_USERNAME = "appuser"
$env:P3_DATABASE_PASSWORD = "replace-with-your-local-password"
$env:P1_BASE_URL = "http://localhost:8001"
$env:P2_BASE_URL = "http://localhost:8000"
```

Keep actual credentials and tokens out of source control and logs.

## Database setup

The gateway writes request audit records to `public.p3_audit_events`. Create
the database and user as needed, then from the `p3-gateway` directory apply
the schema:

```powershell
psql -h localhost -p 5433 -U appuser -d vectordb -v ON_ERROR_STOP=1 -f ".\sql\schema.sql"
```

Adjust the connection values to match `P3_DATABASE_URL`. This command
requires PostgreSQL's `psql` client. The SQL creates the audit table and
indexes if they do not already exist.

## Build, test, and run

Run commands from the `p3-gateway` project directory. After implementing the
JWT role converter:

```powershell
.\mvnw.cmd test
.\mvnw.cmd clean package
.\mvnw.cmd spring-boot:run
```

The server listens on port `8081` by default. Configure the database, identity
provider, and backend URLs before starting it. The health endpoint is public:

```text
http://localhost:8081/actuator/health
```

## API endpoints

| Method | Endpoint | Access |
| --- | --- | --- |
| `GET` | `/actuator/health` | Public |
| `POST` | `/api/v1/p1/ask/stream` | Authenticated JWT |
| `POST` | `/api/v1/p2/exceptions/stream` | Authenticated JWT |
| `POST` | `/api/v1/p2/approvals` | JWT with `ops-approver` role |

### Stream a P1 question

The gateway forwards the JSON request to P1 and streams P1's SSE response.
Include a valid access token:

```powershell
curl.exe -N -X POST "http://localhost:8081/api/v1/p1/ask/stream" `
  -H "Authorization: Bearer <access-token>" `
  -H "Content-Type: application/json" `
  -H "Accept: text/event-stream" `
  -d '{"question":"What could cause low read quality in a sequencing run?"}'
```

Example request body:

```json
{
  "question": "What could cause low read quality in a sequencing run?"
}
```

### Stream a P2 exception analysis

```json
{
  "exception_id": "105",
  "exception_type": "LOW_READ_QUALITY",
  "observations": "Read quality score is below the configured threshold."
}
```

Send this body with `POST /api/v1/p2/exceptions/stream`, using the same
`Authorization` and `Accept: text/event-stream` headers.

### Submit an approval decision

Only a token authorized as `ROLE_ops-approver` may submit an approval or
rejection. Reviewer identity is taken from the validated JWT subject, not
from the request body.

```powershell
curl.exe -X POST "http://localhost:8081/api/v1/p2/approvals" `
  -H "Authorization: Bearer <approver-access-token>" `
  -H "Content-Type: application/json" `
  -d '{"threadId":"biology-run-105","decision":"approve","comment":"QC evidence reviewed"}'
```

The request requires a non-blank `threadId` and a decision of `approve` or
`reject`; `comment` is optional.

## Example output

The approval authorization test verifies that unauthenticated callers receive
`401`, authenticated users without the approver role receive `403`, and an
approver reaches the handler. With the test's mocked P2 response, a successful
approval returns:

```http
HTTP/1.1 200 OK
Content-Type: application/json
```

```json
{
  "status": "APPROVAL_RECEIVED"
}
```

That JSON body is the mocked service response from the authorization test.
At runtime, the gateway returns the JSON response provided by the configured
P2 approval endpoint.

## Guardrails, quota, and audit

- The request body must be a non-empty JSON object.
- Top-level `api_key`, `password`, `database_url`,
  `writer_database_url`, and `authorization` fields are rejected.
- `question` and `observations`, when present, must be strings without null
  characters and must not exceed the configured length.
- The default quota is 20 requests per minute per user; exceeding it returns
  HTTP `429`.
- A generated UUID is forwarded to the backend as `X-Request-ID` and saved
  with audit outcomes.
- The quota is in memory, so it resets on restart and is not shared across
  multiple gateway instances.

Example audit query:

```sql
SELECT request_id, user_id, route, outcome, created_at
FROM public.p3_audit_events
ORDER BY created_at DESC
LIMIT 20;
```

## Security notes

- The gateway is an OAuth2 JWT resource server; configure issuer and audience
  validation for your identity provider.
- Approval authorization is enforced at both the HTTP route and service
  method.
- Complete and test JWT role-claim conversion before treating RBAC as
  operational.
- Configure exact trusted backend URLs and restrict database permissions
  before deployment.