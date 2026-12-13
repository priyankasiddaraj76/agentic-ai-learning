# Day 45: P3 Gateway Token Control

Day 45 builds on the P3 reactive Spring Boot gateway with JWT-protected
endpoints, role-gated P2 approvals, and code for reserving per-user and
per-team request/token budgets in Redis. The gateway also validates request
payloads, proxies P1/P2 Server-Sent Event (SSE) streams, and stores audit
events in PostgreSQL.

The streaming request path reserves the estimated input plus maximum output
budget in Redis before calling a backend, then reconciles the reservation
using an estimate of the streamed output. JWT roles are read from the
`roles` claim; a string or list of strings is supported. A non-blank `team_id`
claim is required for streaming requests so both user and team quotas can be
applied.

## Features and components

- **P1/P2 streaming proxy:** accepts JSON and forwards SSE from configured
  backend services.
- **JWT resource server:** validates issuer and audience for protected
  endpoints.
- **Approval RBAC:** limits the P2 approval endpoint to the
  `ops-approver` role and uses the JWT subject as the reviewer identity.
- **Request guardrails:** rejects empty bodies, selected sensitive top-level
  keys, malformed text values, and overlong `question` or `observations`.
- **PostgreSQL audit:** records request ID, user, route, outcome, and time.
- **Redis-backed quotas:** atomically reserves user/team request-per-minute
  and token-per-day budgets before proxying, and reconciles token estimates
  after completion, failure, or cancellation.

| Path | Responsibility |
| --- | --- |
| `src/main/java/com/computationalbiology/p3/controller/GatewayController.java` | P1/P2 streaming endpoints and request lifecycle |
| `src/main/java/com/computationalbiology/p3/controller/ApprovalController.java` | Approver-only decision endpoint |
| `src/main/java/com/computationalbiology/p3/security/SecurityConfig.java` | JWT authentication and URL authorization |
| `src/main/java/com/computationalbiology/p3/config/JwtRoleConverter.java` | Converts JWT `roles` claim values to Spring role authorities |
| `src/main/java/com/computationalbiology/p3/service/TokenEstimator.java` | Estimates input plus maximum output tokens |
| `src/main/java/com/computationalbiology/p3/service/RedisQuotaService.java` | Atomic Redis user/team request and token quotas |
| `src/main/java/com/computationalbiology/p3/service/GuardrailService.java` | Request payload validation |
| `src/main/java/com/computationalbiology/p3/service/AuditService.java` | PostgreSQL audit writes |
| `sql/schema.sql` | Audit table and indexes |

## Requirements

- Java 21
- Maven, or the included Maven Wrapper (`mvnw.cmd` on Windows)
- PostgreSQL for audit storage
- P1 and P2 backend services
- An OAuth 2.0/OIDC issuer that issues JWTs with the configured issuer,
  audience, and role claims
- Redis for request quotas and token-budget reservations

## Configuration

The gateway reads configuration from environment variables and
`src/main/resources/application.yml`. Spring Boot does not load a project
`.env` file automatically.

| Variable | Default | Description |
| --- | --- | --- |
| `JWT_ISSUER_URI` | Required | Expected JWT issuer |
| `JWT_AUDIENCE` | Required | Expected JWT audience |
| JWT `roles` claim | Required for approvals | Role name or list; `ops-approver` grants approval access |
| JWT `team_id` claim | Required for streaming | Stable team identifier used for team quotas |
| `P3_DATABASE_URL` | `jdbc:postgresql://localhost:5433/vectordb` | PostgreSQL JDBC URL |
| `P3_DATABASE_USERNAME` | `appuser` | Database user |
| `P3_DATABASE_PASSWORD` | `appsecret` | Database password |
| `REDIS_HOST` | `localhost` | Redis host |
| `REDIS_PORT` | `6379` | Redis port |
| `REDIS_PASSWORD` | Empty | Redis password, if configured |
| `P1_BASE_URL` | `http://localhost:8001` | P1 service base URL |
| `P1_ASK_PATH` | `/ask/stream` | P1 streaming path |
| `P2_BASE_URL` | `http://localhost:8000` | P2 service base URL |
| `P2_STREAM_PATH` | `/stream-analysis` | P2 streaming path |
| `P2_APPROVAL_PATH` | `/api/p2/runs/{threadId}/resume` | P2 approval/resume path |
| `P3_QUOTA_REQUESTS_PER_MINUTE_USER` | `20` | Per-user request limit |
| `P3_QUOTA_REQUESTS_PER_MINUTE_TEAM` | `200` | Per-team request limit |
| `P3_QUOTA_TOKENS_PER_DAY_USER` | `100000` | Per-user daily token limit |
| `P3_QUOTA_TOKENS_PER_DAY_TEAM` | `1000000` | Per-team daily token limit |
| `P3_QUOTA_MAX_OUTPUT_TOKENS` | `2000` | Maximum output-token allowance used by the estimator |
| `P3_QUOTA_ESTIMATED_INPUT_TOKENS_PER_CHARACTER` | `0.25` | Input token estimation factor |
| `P3_GUARDRAILS_MAX_INPUT_LENGTH` | `20000` | Maximum length for question/observations |

The request and token quota properties are enforced by the streaming endpoints.
Token usage is estimated from text length, not an exact provider-reported token
count.

Example PowerShell settings (replace example URLs and credentials):

```powershell
$env:JWT_ISSUER_URI = "https://identity.example.com/issuer"
$env:JWT_AUDIENCE = "p3-gateway"
$env:P3_DATABASE_URL = "jdbc:postgresql://localhost:5433/vectordb"
$env:P3_DATABASE_USERNAME = "appuser"
$env:P3_DATABASE_PASSWORD = "replace-with-your-local-password"
$env:REDIS_HOST = "localhost"
$env:REDIS_PORT = "6379"
$env:P1_BASE_URL = "http://localhost:8001"
$env:P2_BASE_URL = "http://localhost:8000"
```

JWTs used for streaming need a string `team_id` claim. To access approvals,
they also need `roles` containing `ops-approver` (either as a string or list).
The role converter retains standard `scope`/`scp` authorities. Never commit
actual credentials or bearer tokens.

## Database setup

The gateway audit service writes to `public.p3_audit_events`. From this
project directory, apply the schema to your configured database:

```powershell
psql -h localhost -p 5433 -U appuser -d vectordb -v ON_ERROR_STOP=1 -f ".\sql\schema.sql"
```

Adjust the connection arguments to match `P3_DATABASE_URL`. This requires
PostgreSQL's `psql` client. Although the application enables SQL init, the
provided schema is under `sql/schema.sql`; apply it explicitly unless you
configure Spring SQL initialization to load that file.

## Build, test, and run

Run commands from the `p3-gateway-token-control` directory:

```powershell
.\mvnw.cmd test
.\mvnw.cmd clean package
.\mvnw.cmd spring-boot:run
```

The default server port is `8081`. The P1/P2 services and PostgreSQL must be
reachable at their configured addresses. The health endpoint is:

```text
http://localhost:8081/actuator/health
```

The included `docker-compose.yml` starts PostgreSQL, Redis, a Python API, and
a frontend; it does **not** define or build this Java gateway. If using those
services, configure the gateway's database and Redis hosts to match the
Docker network and published ports.

## API endpoints

| Method | Endpoint | Access |
| --- | --- | --- |
| `GET` | `/actuator/health` | Public |
| `POST` | `/api/v1/p1/ask/stream` | Valid JWT |
| `POST` | `/api/v1/p2/exceptions/stream` | Valid JWT |
| `POST` | `/api/v1/p2/approvals` | Valid JWT with `ops-approver` role |

### P1 streaming request

```powershell
curl.exe -N -X POST "http://localhost:8081/api/v1/p1/ask/stream" `
  -H "Authorization: Bearer <access-token>" `
  -H "Content-Type: application/json" `
  -H "Accept: text/event-stream" `
  -d '{"question":"What could cause low read quality in a sequencing run?"}'
```

Example JSON body:

```json
{
  "question": "What could cause low read quality in a sequencing run?"
}
```

### P2 exception analysis

Send a JSON body to `POST /api/v1/p2/exceptions/stream`, with a valid bearer
token and `Accept: text/event-stream`:

```json
{
  "exception_id": "105",
  "exception_type": "LOW_READ_QUALITY",
  "observations": "Read quality score is below the configured threshold."
}
```

### P2 approval decision

The approval request accepts `approve` or `reject`; `threadId` is required,
and `comment` is optional. Reviewer identity is read from the validated JWT
subject:

```powershell
curl.exe -X POST "http://localhost:8081/api/v1/p2/approvals" `
  -H "Authorization: Bearer <approver-access-token>" `
  -H "Content-Type: application/json" `
  -d '{"threadId":"biology-run-105","decision":"approve","comment":"QC evidence reviewed"}'
```

## Example output

The approval authorization test uses a mocked P2 service response and verifies
these outcomes:

| Caller | Expected result |
| --- | --- |
| No JWT | `401 Unauthorized` |
| Authenticated without approver role | `403 Forbidden` |
| Authenticated with `ROLE_ops-approver` | `200 OK` |

For the mocked approver case, the response body is:

```json
{
  "status": "APPROVAL_RECEIVED"
}
```

At runtime, the successful approval body comes from the configured P2
approval/resume endpoint. P1/P2 SSE event names and payloads are passed through
from their respective backends.

## Quota and security behavior

- Each streaming request must include a valid JWT with a subject and a
  non-blank string `team_id` claim. Requests missing either identity value
  are rejected before reserving quota.
- The default Redis limits are 20 requests per user per minute, 200 requests
  per team per minute, 100,000 estimated tokens per user per UTC day, and
  1,000,000 estimated tokens per team per UTC day.
- The Redis reservation is atomic across the four counters. If any limit
  would be exceeded, the request is rejected with HTTP `429` and a JSON
  `QUOTA_EXCEEDED` response. The response includes a `Retry-After` header
  indicating the seconds until the next applicable request window or UTC day.
- The gateway reserves estimated input tokens plus the configured maximum
  output allowance before contacting P1/P2. At stream completion, error, or
  cancellation, it reconciles the reservation using input and streamed-output
  character estimates. These are approximate and may differ from the model
  provider's token usage.
- Approval authorization requires the `ops-approver` role. Supply that role
  in the JWT `roles` claim; the converter produces
  `ROLE_ops-approver`. Standard scope authorities are preserved.
- The quota exception handler and Redis configuration use the same
  `com.computationalbiology.p3` package root as the application and are
  discovered by Spring component scanning.
- Authorization tests exercise route access with mocked authorities, while
  converter tests validate the `roles` claim mapping. Configure and verify
  issuer, audience, claim names, and key rotation with your identity provider
  before deployment.
- The included Compose file starts PostgreSQL, Redis, a Python API, and a
  frontend; it does not build or run this Java gateway. Set Redis and database
  host values appropriately for your Docker network.
- Never expose an unconfigured gateway publicly. Use production-grade
  credentials, restricted network access, and least-privilege database and
  Redis accounts.