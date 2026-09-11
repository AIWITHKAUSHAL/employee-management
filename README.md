# Employee Management REST API

A production-style REST API built with **FastAPI**, demonstrating layered architecture,
**JWT authentication with role-based access**, dependency injection, Pydantic
validation, auto-generated Swagger docs, structured logging and containerisation.

**59 tests passing** · [Authentication deep-dive](docs/AUTHENTICATION.md) · [Architecture](docs/ARCHITECTURE.md) · [Roadmap](docs/ROADMAP.md)

---

## Contents

- [Features](#features)
- [Technology stack](#technology-stack)
- [Quick start](#quick-start)
- [Configuration](#configuration)
- [API design](#1-api-design)
- [Authentication and authorisation](#2-authentication--authorisation)
- [Routes](#3-routes)
- [Request validation](#4-request-validation)
- [Swagger documentation](#5-swagger-documentation)
- [Folder structure](#6-folder-structure)
- [Dependency injection](#7-dependency-injection)
- [Logging](#8-logging)
- [Docker](#9-docker)
- [Common commands](#common-commands)
- [Troubleshooting](#troubleshooting)
- [Curl examples](#curl-cheat-sheet)

## Features

- Employee create, read, replace, update, and delete operations
- Case-insensitive search with department, status, designation, salary, and date filters
- Whitelisted sorting and paginated list responses
- Department head-count and average-salary statistics
- User registration and administrator-managed accounts
- OAuth2 password flow with signed JWT access and refresh tokens
- Refresh-token rotation, replay detection, logout, and logout-all support
- `admin` and `user` role-based permissions
- Pydantic validation and a consistent JSON error format
- Interactive Swagger UI, ReDoc, and OpenAPI documentation
- SQLite by default, with a documented PostgreSQL path
- Structured JSON logs, request correlation IDs, and response timing headers
- Docker image, Docker Compose setup, health checks, linting, and automated tests

## Technology stack

| Area | Technology |
|---|---|
| API | Python 3.12, FastAPI 0.115, Uvicorn |
| Validation and settings | Pydantic 2, pydantic-settings |
| Database | SQLAlchemy 2, SQLite by default |
| Authentication | OAuth2 password flow, PyJWT, bcrypt |
| Testing and quality | pytest, HTTPX, Ruff |
| Deployment | Multi-stage Docker build and Docker Compose |

## Prerequisites

For a local installation, install **Python 3.12 or newer** and `pip`. Docker and
Docker Compose are only required for the container workflow. `curl` and `jq` are
optional and are used by the command-line examples later in this document.

## Quick start

### Local

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements-dev.txt
cp .env.example .env
uvicorn app.main:app --reload
```

On Windows PowerShell, activate the environment with:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements-dev.txt
Copy-Item .env.example .env
uvicorn app.main:app --reload
```

Open **http://localhost:8000/docs**. On first start the app seeds 25 demo employees
and a bootstrap admin: **`admin@example.com` / `Admin@12345`**.

Click **Authorize** in Swagger, log in with those credentials, and every "Try it out"
call below carries your token. (Change that password immediately outside of local dev —
and set a real `SECRET_KEY`; the app refuses to start in production without one.)

### Docker

```bash
docker compose up --build
```

The API is available at **http://localhost:8000**. Employee and user data is stored
in the named `employee_data` Docker volume and survives container recreation. Stop
the service with `docker compose down`. Add `-v` only when you intentionally want to
delete the stored database as well.

### Tests

```bash
pytest -v
ruff check app tests
```

The 59 tests cover CRUD, validation, search, filters, sorting, pagination, error
responses, authentication, permissions, refresh-token rotation, and token replay.

## Configuration

Configuration is read from environment variables and from a local `.env` file. Copy
`.env.example` for development and never commit the resulting `.env` file. Values in
the process environment take precedence over values in `.env`.

| Variable | Default | Purpose |
|---|---|---|
| `PROJECT_NAME` | `Employee Management API` | Name displayed in API documentation |
| `VERSION` | `1.0.0` | Application and OpenAPI version |
| `DESCRIPTION` | Production-style API description | OpenAPI description |
| `ENVIRONMENT` | `development` | Runtime mode; `production` enables security checks |
| `DEBUG` | `false` | Application debug flag |
| `API_V1_PREFIX` | `/api/v1` | Prefix applied to all version 1 routes |
| `DOCS_URL` | `/docs` | Swagger UI location |
| `REDOC_URL` | `/redoc` | ReDoc location |
| `OPENAPI_URL` | `/openapi.json` | Raw OpenAPI schema location |
| `CORS_ORIGINS` | `*` | Comma-separated allowed browser origins |
| `DATABASE_URL` | `sqlite:///./employees.db` | SQLAlchemy database connection URL |
| `SQL_ECHO` | `false` | Log generated SQL when enabled |
| `SEED_ON_STARTUP` | `true` | Create the initial admin and demo employees |
| `DEFAULT_PAGE_SIZE` | `10` | Default number of employees per page |
| `MAX_PAGE_SIZE` | `100` | Maximum accepted page size |
| `SECRET_KEY` | Development-only placeholder | Key used to sign JWTs |
| `JWT_ALGORITHM` | `HS256` | JWT signing algorithm |
| `JWT_ISSUER` | `employee-management-api` | Required JWT issuer claim |
| `JWT_AUDIENCE` | `employee-management-clients` | Required JWT audience claim |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | `15` | Access-token lifetime |
| `REFRESH_TOKEN_EXPIRE_DAYS` | `7` | Refresh-token lifetime |
| `BCRYPT_ROUNDS` | `12` | Password-hash work factor |
| `FIRST_ADMIN_EMAIL` | `admin@example.com` | Bootstrap administrator email |
| `FIRST_ADMIN_PASSWORD` | `Admin@12345` | Bootstrap administrator password |
| `LOG_LEVEL` | `INFO` | Python logging level |
| `LOG_JSON` | `true` | Emit structured JSON logs when true |

For production, set `ENVIRONMENT=production`, generate a strong `SECRET_KEY`, provide
specific trusted origins in `CORS_ORIGINS`, use a production database, and change the
bootstrap password before deployment. The application refuses to start in production
with the default signing key or wildcard CORS.

Generate a signing key with:

```bash
python3 -c "import secrets; print(secrets.token_urlsafe(64))"
```

SQLite tables and seed data are created automatically on startup. `SEED_ON_STARTUP`
is safe to leave enabled because seed rows are only inserted when their tables are
empty. This project currently uses `create_all()` rather than schema migrations; add
Alembic before making production schema changes.

---

## 1. API design

The API is **resource-oriented**: one noun (`employees`), HTTP verbs for the actions,
and status codes that carry meaning.

| Decision | Choice | Why |
|---|---|---|
| Versioning | URL prefix `/api/v1` | Explicit, cache-friendly, easy to run v1 and v2 side by side |
| Collection vs item | `/employees` and `/employees/{id}` | Standard REST shape; no verbs in URLs |
| Search / filter / sort / paginate | **Query parameters on the collection**, not new endpoints | They compose — one endpoint answers thousands of questions |
| Partial vs full update | `PATCH` and `PUT` are both supported | `PUT` replaces, `PATCH` merges — this is what the verbs actually mean |
| Delete | `204 No Content` | Nothing meaningful to return |
| Errors | One envelope, always | Clients write one error handler, not twenty |

### Layered architecture

![Employee Management API application flow](docs/app%20flow.png)

The diagram above shows how a request moves from the client through middleware,
authentication, routing, validation, business logic, and database access before the
API returns a response.

```
HTTP request
     │
     ▼
┌─────────────┐  parses & validates input, returns response_model
│   Router    │  app/api/v1/endpoints/employees.py
└─────┬───────┘
      │ depends on
      ▼
┌─────────────┐  business rules: uniqueness, sort whitelist, logging
│   Service   │  app/services/employee_service.py
└─────┬───────┘  raises domain exceptions (never HTTP)
      │ depends on
      ▼
┌─────────────┐  owns database queries and persistence operations
│ Repository  │  app/repositories/employee_repository.py
└─────┬───────┘
      ▼
   Database
```

The payoff: the router has no `try/except` and no SQL. The service has no HTTP.
The repository has no business rules. Each layer is independently testable, and
switching from SQLite to PostgreSQL requires a connection URL and database driver,
not changes to the API or business-logic layers.

### The error envelope

Every failure — validation, not-found, conflict, database, unhandled crash —
comes back in the same shape:

```json
{
  "success": false,
  "error": {
    "code": "employee_not_found",
    "message": "Employee with id '9999' was not found.",
    "details": null
  },
  "request_id": "772335a9-10ea-4cb8-b259-ba959a7d1a2d",
  "path": "/api/v1/employees/9999"
}
```

`request_id` also comes back as an `X-Request-ID` header and appears in every log
line for that request — so a user can report an id and you can find the exact trace.

---

## 2. Authentication & authorisation

Full write-up in **[docs/AUTHENTICATION.md](docs/AUTHENTICATION.md)**. The short version:

| Piece | Choice |
|---|---|
| Scheme | OAuth2 **password flow**, JWT bearer tokens |
| Hashing | **bcrypt**, cost 12, per-password salt, transparent rehash on policy change |
| Access token | 15 minutes, stateless, carries `sub` / `role` / `type` |
| Refresh token | 7 days, **rotating**, stored as a SHA-256 digest, **reuse ⇒ revoke all sessions** |
| Roles | `admin` (full access) and `user` (read-only on employees) |
| Enforcement | A `RoleChecker` callable dependency — never `if` statements in handlers |

```
POST /auth/register  →  bcrypt hash stored, role = "user"
POST /auth/login     →  access_token (15 min) + refresh_token (7 days)
     Authorization: Bearer <access_token>  →  get_current_user  →  RoleChecker
POST /auth/refresh   →  old token burned, new pair issued
                        replay a burned token ⇒ every session revoked
```

**Access matrix**

| Role | Read employees | Write employees | `/users` admin routes |
|---|---|---|---|
| `user` | ✅ | ❌ 403 | ❌ 403 |
| `admin` | ✅ | ✅ | ✅ |

**The details that matter**, each with a test asserting it:

* An unknown email and a wrong password return **byte-identical** responses, and take
  the same time (`fake_verify()` burns matching CPU) — no account enumeration.
* Every token carries a `type` claim, so a refresh token cannot be replayed as an
  access token — without it, a 15-minute session is secretly a 7-day one.
* Refresh tokens rotate on every use; a replayed token is treated as a breach and
  revokes the user's whole token family (OAuth 2.0 BCP's recommended strategy).
* Role changes, deactivation and password changes all revoke existing sessions —
  otherwise a demoted admin keeps admin rights until their access token expires.
* `401` (who are you?) and `403` (I know, and no) are kept distinct, so clients know
  whether refreshing will help.
* The app **refuses to boot** in production with the default `SECRET_KEY` or with
  `CORS_ORIGINS="*"`.
* Passwords over 72 bytes are rejected rather than silently truncated by bcrypt.

```bash
TOKEN=$(curl -s -X POST http://localhost:8000/api/v1/auth/login \
  -d "username=admin@example.com&password=Admin@12345" | jq -r .access_token)

curl http://localhost:8000/api/v1/employees -H "Authorization: Bearer $TOKEN"
```

---

## 3. Routes

| Method | Path | Description | Success | Errors |
|---|---|---|---|---|
| `POST` | `/api/v1/employees` | Create an employee **(admin)** | `201` | `401`, `403`, `409`, `422` |
| `GET` | `/api/v1/employees` | List — search + filter + sort + paginate | `200` | `400` bad sort field |
| `GET` | `/api/v1/employees/search` | Search alias (same params) | `200` | `400` |
| `GET` | `/api/v1/employees/stats` | Head-count & average salary per department | `200` | — |
| `GET` | `/api/v1/employees/{id}` | Fetch one | `200` | `404` |
| `PUT` | `/api/v1/employees/{id}` | Full replace **(admin)** | `200` | `401`, `403`, `404`, `409` |
| `PATCH` | `/api/v1/employees/{id}` | Partial update **(admin)** | `200` | `401`, `403`, `404`, `409` |
| `DELETE` | `/api/v1/employees/{id}` | Delete **(admin)** | `204` | `401`, `403`, `404` |
| `POST` | `/api/v1/auth/register` | Sign up (role `user`) | `201` | `409`, `422` |
| `POST` | `/api/v1/auth/login` | OAuth2 password flow | `200` | `401` |
| `POST` | `/api/v1/auth/login/json` | JSON login for browser/mobile clients | `200` | `401` |
| `POST` | `/api/v1/auth/refresh` | Rotate the token pair | `200` | `401` |
| `POST` | `/api/v1/auth/logout` | Revoke this session | `200` | — |
| `POST` | `/api/v1/auth/logout-all` | Revoke every session | `200` | `401` |
| `GET` | `/api/v1/auth/me` | Current account | `200` | `401` |
| `POST` | `/api/v1/auth/change-password` | Change password, revoke sessions | `200` | `401` |
| `GET`/`POST` | `/api/v1/users` | List / create accounts **(admin)** | `200`/`201` | `401`, `403` |
| `PATCH` | `/api/v1/users/{id}/role` | Promote / demote **(admin)** | `200` | `401`, `403`, `404` |
| `PATCH` | `/api/v1/users/{id}/status` | Activate / deactivate **(admin)** | `200` | `401`, `403`, `404` |
| `GET` | `/api/v1/health` | Liveness probe | `200` | — |
| `GET` | `/api/v1/health/ready` | Readiness probe (pings the DB) | `200` | — |

> **Route order matters.** `/employees/search` and `/employees/stats` are declared
> *before* `/employees/{employee_id}`. FastAPI matches top-down, so if `{employee_id}`
> came first it would swallow `/search` and try to parse `"search"` as an int.

### Query parameters on the list endpoint

| Group | Parameters |
|---|---|
| **Search** | `q` — partial, case-insensitive, across name / email / designation / code |
| **Filter** | `department`, `status`, `designation`, `min_salary`, `max_salary`, `joined_after`, `joined_before` |
| **Sort** | `sort_by` (whitelisted), `sort_order` (`asc` \| `desc`) |
| **Paginate** | `page` (≥1), `size` (1–100) |

They combine with AND:

```
GET /api/v1/employees?q=engineer&department=Engineering&min_salary=900000&sort_by=salary&sort_order=desc&page=1&size=3
```

```json
{
  "items": [ { "id": 21, "full_name": "Karan Malhotra", "salary": 1400000, "...": "..." } ],
  "meta": { "page": 1, "size": 3, "total": 4, "total_pages": 2, "has_next": true, "has_prev": false }
}
```

Pagination returns a `meta` block rather than a bare list, so the client can render
"Page 1 of 2" without a second request.

**`sort_by` is whitelisted, not passed through.** `SORTABLE_FIELDS` in the repository
maps allowed names to ORM columns; anything else raises `InvalidSortFieldError` → `400`
with the allowed list in `details`. Interpolating a user string into `ORDER BY` is an
injection hole — this closes it.

Allowed sort fields are `id`, `employee_code`, `full_name`, `email`, `department`,
`designation`, `salary`, `status`, `date_of_joining`, and `created_at`.

### Employee fields and valid values

| Field | Required on create | Rules |
|---|---|---|
| `employee_code` | Yes | Unique; format `EMP-` followed by 4–6 digits |
| `full_name` | Yes | 2–120 characters; letters, spaces, apostrophes, periods, and hyphens |
| `email` | Yes | Valid and unique email; stored in lowercase |
| `phone` | No | 7–15 digits; may contain spaces/hyphens and start with `+` |
| `department` | Yes | `Engineering`, `HR`, `Sales`, `Finance`, `Marketing`, `Operations`, or `Support` |
| `designation` | Yes | 2–100 characters |
| `salary` | Yes | Greater than 0 and no more than 100,000,000 |
| `status` | No | `Active`, `Probation`, `On Leave`, or `Resigned`; defaults to `Active` |
| `date_of_joining` | Yes | Date from 1970 through today |
| `manager_id` | No | Positive employee identifier or `null` |

`employee_code` cannot be changed after creation. `PUT` requires the core editable
fields (`full_name`, `email`, `department`, `designation`, `salary`, and
`date_of_joining`); optional fields keep their documented defaults. `PATCH` accepts
only the fields being changed and rejects an empty request body.

---

## 4. Request validation

Validation happens in **three tiers**, each catching what the tier below cannot.

**Tier 1 — types and constraints (Pydantic).** Declared once, enforced everywhere,
and published to Swagger automatically:

```python
Salary = Annotated[float, Field(gt=0, le=100_000_000)]

class EmployeeBase(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, use_enum_values=True)

    full_name: FullName            # 2–120 chars
    email: EmailStr                # RFC-compliant, lower-cased
    department: Department         # Enum → Swagger renders a dropdown
    salary: Salary                 # must be > 0
    date_of_joining: date
```

**Tier 2 — field validators (business rules on a single field).**

```python
@field_validator("date_of_joining")
@classmethod
def validate_joining_date(cls, value: date) -> date:
    if value > date.today():
        raise ValueError("date_of_joining cannot be in the future")
    return value
```

Also: `employee_code` must match `EMP-\d{4,6}`, `full_name` may not contain digits
(and is title-cased), `phone` must be 7–15 digits, `email` is normalised to lowercase.

**Tier 3 — model validators (rules spanning fields).** `EmployeeUpdate` rejects an
empty `PATCH` body:

```python
@model_validator(mode="after")
def at_least_one_field(self) -> "EmployeeUpdate":
    if not self.model_dump(exclude_unset=True):
        raise ValueError("provide at least one field to update")
    return self
```

**Three schemas for one resource** — because the shapes genuinely differ:

| Schema | Used for | Shape |
|---|---|---|
| `EmployeeCreate` | `POST` | core fields required, includes `employee_code`; optional phone, status, and manager |
| `EmployeeReplace` | `PUT` | core fields required, `employee_code` immutable; optional phone, status, and manager |
| `EmployeeUpdate` | `PATCH` | every field optional, ≥1 required |
| `EmployeeRead` | responses | adds `id`, timestamps; `from_attributes=True` reads straight off the ORM row |

A single `Employee` schema would force you to mark everything optional, and then the
API would happily accept a create request with no name.

A validation failure returns `422` with a flat, client-friendly list:

```json
{
  "success": false,
  "error": {
    "code": "validation_error",
    "message": "One or more fields failed validation.",
    "details": [
      { "field": "email",  "message": "value is not a valid email address", "type": "value_error" },
      { "field": "salary", "message": "Input should be greater than 0", "type": "greater_than" }
    ]
  },
  "request_id": "c403d960-..."
}
```

> Note `exclude_unset=True` in `PATCH`. Without it, "field not sent" and
> "field explicitly set to null" look identical, and a partial update silently
> wipes columns the client never mentioned.

---

## 5. Swagger documentation

The docs are **generated from the code**, so they cannot drift out of date.
FastAPI reads the type hints, the Pydantic models and the decorator metadata,
and produces an OpenAPI 3.1 schema.

| URL | What it is |
|---|---|
| `/docs` | Swagger UI — interactive, "Try it out" works |
| `/redoc` | ReDoc — cleaner for reading |
| `/openapi.json` | Raw schema — feed it to Postman, or generate a client SDK |

What makes the generated docs actually good rather than merely present:

1. **`response_model=`** on every route → the response schema is documented and the
   output is filtered to those fields (an accidental extra column never leaks).
2. **`responses={404: {"model": ErrorResponse}}`** → error shapes are documented too,
   not just the happy path.
3. **`summary=` and `description=`** (Markdown supported) → the collapsed route list
   is readable at a glance.
4. **`tags=`** plus `openapi_tags` metadata → routes grouped under headed sections.
5. **`examples=[...]`** on fields and `json_schema_extra` on `EmployeeCreate` →
   "Try it out" opens with a working payload already filled in.
6. **Enums** (`Department`, `EmploymentStatus`) → render as dropdowns instead of
   free-text boxes, so nobody guesses at valid values.
7. **`Query(..., description=...)`** on the DI dataclasses → every filter is documented
   with its bounds.
8. **`OAuth2PasswordBearer(tokenUrl=...)`** → Swagger renders an **Authorize** button.
   Log in once and every "Try it out" call carries the bearer token. It also publishes
   the security scheme into `components.securitySchemes`, so generated clients handle
   auth automatically.

```python
@router.post(
    "",
    response_model=EmployeeRead,
    status_code=status.HTTP_201_CREATED,
    summary="Create an employee",
    responses={409: {"model": ErrorResponse, "description": "Duplicate code or email"}},
)
def create_employee(payload: EmployeeCreate, service: EmployeeServiceDep) -> EmployeeRead:
    return service.create(payload)
```

That one decorator produces the route entry, the request schema, the `201` response
schema, the `409` schema and the `422` schema — all of it.

---

## 6. Folder structure

```
employee-management/
├── app/
│   ├── main.py                     # app factory: middleware, docs, lifespan, routers
│   │
│   ├── core/                       # cross-cutting concerns
│   │   ├── config.py               # pydantic-settings, env-driven + prod secret guard
│   │   ├── security.py             # bcrypt hashing, JWT encode/decode (pure functions)
│   │   ├── logging_config.py       # JSON formatter + request-id ContextVar
│   │   ├── exceptions.py           # domain exception hierarchy
│   │   └── handlers.py             # exception → HTTP envelope translation
│   │
│   ├── db/
│   │   ├── database.py             # engine, SessionLocal, Base
│   │   └── seed.py                 # 25 demo employees
│   │
│   ├── models/
│   │   ├── employee.py             # SQLAlchemy ORM + Department/Status enums
│   │   └── user.py                 # User + RefreshToken (revocation list) + Role enum
│   │
│   ├── schemas/                    # the API contract (Pydantic)
│   │   ├── common.py               # Page[T], PageMeta, ErrorResponse
│   │   ├── employee.py             # Create / Replace / Update / Read
│   │   └── auth.py                 # UserCreate, TokenPair, PasswordChange, ...
│   │
│   ├── repositories/               # SQLAlchemy queries and persistence operations
│   │   ├── employee_repository.py
│   │   └── user_repository.py
│   │
│   ├── services/                   # business rules
│   │   ├── employee_service.py
│   │   └── auth_service.py         # login, rotation, reuse detection, roles
│   │
│   ├── api/
│   │   ├── deps.py                 # DI: get_db, services, query params,
│   │   │                           #     get_current_user, RoleChecker
│   │   └── v1/
│   │       ├── router.py           # aggregates the v1 routers
│   │       └── endpoints/
│   │           ├── employees.py
│   │           ├── auth.py
│   │           ├── users.py        # admin-only, gated at the router level
│   │           └── health.py
│   │
│   └── middleware/request_context.py   # correlation id, access log, timing
│
├── tests/                          # 59 tests, DB swapped via dependency_overrides
│   ├── test_employees.py
│   └── test_auth.py
├── Dockerfile                      # multi-stage, non-root, healthcheck
├── docker-compose.yml
├── requirements.txt / requirements-dev.txt
├── .env.example
└── Makefile
```

**Why this shape:** files are grouped by *responsibility*, not by resource. Adding a
`Department` resource means one new file in each of `models/`, `schemas/`,
`repositories/`, `services/` and `endpoints/`, followed by registering its router.
The alternative (`employee.py` holding model + schema + routes + queries) is faster
for one resource and unmaintainable by the fifth.

---

## 7. Dependency injection

DI is what keeps the layers from wiring themselves together by hand:

```python
request → get_db → get_employee_repository → get_employee_service → route
```

```python
DbSession = Annotated[Session, Depends(get_db)]

def get_employee_repository(session: DbSession) -> EmployeeRepository:
    return EmployeeRepository(session)

def get_employee_service(
    repository: Annotated[EmployeeRepository, Depends(get_employee_repository)],
) -> EmployeeService:
    return EmployeeService(repository)

EmployeeServiceDep = Annotated[EmployeeService, Depends(get_employee_service)]
```

The route just asks for what it needs:

```python
def get_employee(service: EmployeeServiceDep, employee_id: int = EmployeeId): ...
```

Three things fall out of this for free:

* **Session lifecycle** — `get_db` yields, then closes in `finally` and rolls back on error. No leaked connections.
* **Testing** — one line swaps the whole database: `app.dependency_overrides[get_db] = override_get_db`.
* **Reusable query params** — `PaginationParams`, `SortParams` and `EmployeeFilterParams` are dataclasses injected with `Depends()`. Declared once, reused on every list endpoint, and documented in Swagger automatically.

---

## 8. Logging

* **JSON lines** (`LOG_JSON=true`) — ready for Docker logs, ELK, Loki or CloudWatch.
* **Correlation id** — a `ContextVar` set by the middleware, injected into every record by a logging filter, returned as `X-Request-ID`, and included in error bodies.
* **Access log with timing** — method, path, status, duration, client, on every request.
* **Structured extras** — `extra={"ctx_employee_id": 42}` becomes a real JSON field, so logs are queryable instead of grep-able.

```json
{"timestamp":"2026-08-08T04:49:02+0000","level":"INFO","logger":"app.access",
 "request_id":"a4a0408d-4481-4ed3-bb9e-9639720eedb2",
 "message":"GET /api/v1/employees -> 200 (15.75ms)",
 "method":"GET","path":"/api/v1/employees","status":200,"duration_ms":15.75}
```

---

## 9. Docker

The Dockerfile is **multi-stage**: stage one builds wheels, stage two installs only
those wheels — so no compiler or build cache ships in the final image.

* Non-root `appuser` (uid 1000)
* `HEALTHCHECK` hitting `/api/v1/health`
* `PYTHONUNBUFFERED=1` so logs stream instead of buffering
* Only `app/` is copied — tests, docs and the local `.db` are excluded via `.dockerignore`
* `docker-compose.yml` mounts a named volume for the SQLite file, with a commented-out
  Postgres service ready to switch on

To use PostgreSQL, uncomment the database service, update `DATABASE_URL`, and add a
PostgreSQL driver such as `psycopg[binary]` to `requirements.txt`. The driver is not
included in the current dependency set.

---

## Common commands

Run these commands from the directory containing `README.md`:

| Command | Purpose |
|---|---|
| `make install` | Install application and development dependencies |
| `make run` | Start the development server with auto-reload |
| `make test` | Run the complete test suite |
| `make lint` | Check `app/` and `tests/` with Ruff |
| `make docker-build` | Build the production-style image |
| `make docker-up` | Build and start the Compose service in the background |
| `make docker-down` | Stop the Compose service without deleting its data volume |
| `make clean` | Delete the local SQLite database and Python bytecode caches |

The equivalent commands can be run directly with `pip`, `uvicorn`, `pytest`, `ruff`,
and `docker compose` if `make` is not available.

## Troubleshooting

| Problem | Resolution |
|---|---|
| `ModuleNotFoundError: app` | Run Uvicorn or pytest from the project directory that contains `app/` |
| Port 8000 is already in use | Stop the existing process or run `uvicorn app.main:app --reload --port 8001` |
| Login returns `401` | Confirm the email/password and ensure the account is active; OAuth login uses form data with email in `username` |
| A request returns `403` | The account is authenticated but lacks the required role; employee writes and all `/users` routes require `admin` |
| A request returns `422` | Compare the request body with the field rules above or inspect `error.details` in the response |
| Production startup fails | Set a random `SECRET_KEY` of at least 32 characters and replace wildcard CORS with explicit origins |
| Demo data is missing | Set `SEED_ON_STARTUP=true` and restart with an empty database |
| Local data must be reset | Stop the API and run `make clean`; the next startup recreates and seeds the database |
| Docker data must be reset | Run `docker compose down -v`, then start the stack again; this intentionally deletes the named volume |

For request-specific failures, copy the `X-Request-ID` response header and search for
the same identifier in the application logs.

## Curl cheat-sheet

```bash
BASE=http://localhost:8000/api/v1

# Log in (OAuth2 password flow: form-encoded, field is called `username`)
LOGIN_RESPONSE=$(curl -sS -X POST "$BASE/auth/login" \
  -H "Content-Type: application/x-www-form-urlencoded" \
  -d "username=admin@example.com&password=Admin@12345")
TOKEN=$(printf '%s' "$LOGIN_RESPONSE" | jq -r .access_token)
REFRESH=$(printf '%s' "$LOGIN_RESPONSE" | jq -r .refresh_token)
AUTH="Authorization: Bearer $TOKEN"

# Create (admin)
curl -X POST $BASE/employees -H "$AUTH" -H "Content-Type: application/json" \
  -d '{"employee_code":"EMP-9001","full_name":"Aarav Sharma","email":"aarav@example.com",
       "department":"Engineering","designation":"Backend Engineer","salary":950000,
       "date_of_joining":"2023-04-01"}'

# Search + filter + sort + paginate
curl -H "$AUTH" "$BASE/employees?q=engineer&department=Engineering&min_salary=900000&sort_by=salary&sort_order=desc&page=1&size=5"

# Partial update (admin)
curl -X PATCH $BASE/employees/1 -H "$AUTH" -H "Content-Type: application/json" \
  -d '{"salary":1250000}'

# Delete (admin)
curl -X DELETE $BASE/employees/1 -H "$AUTH" -i

# Sign up a normal user, then watch a write get refused
curl -X POST $BASE/auth/register -H "Content-Type: application/json" \
  -d '{"email":"kaushal@example.com","full_name":"Kaushal Gupta","password":"Str0ng!Pass"}'

# Rotate the token pair
curl -X POST $BASE/auth/refresh -H "Content-Type: application/json" \
  -d "{\"refresh_token\":\"$REFRESH\"}"
```

## Additional documentation

- [Architecture notes](docs/ARCHITECTURE.md) explain the request lifecycle and layer boundaries.
- [Authentication and authorisation](docs/AUTHENTICATION.md) explains password storage, JWT claims, rotation, and replay detection.
- [Roadmap](docs/ROADMAP.md) covers migrations, rate limiting, caching, and asynchronous database access.
- [Video script](docs/VIDEO_SCRIPT.md) provides a guided project walkthrough.

## Where to take it next

Authentication is done. The remaining four — **Alembic migrations**, **rate limiting**,
**Redis caching** on the list endpoint, and **async SQLAlchemy** — are written up with
concrete implementation sketches and the traps in each, in
**[docs/ROADMAP.md](docs/ROADMAP.md)**.

Do Alembic first: it is the only one of the four that fixes a correctness problem
rather than an optimisation. `create_all()` creates missing tables but will never add
a column, so the first production schema change has no path forward without it.

## Main responsibility of each layer

| Layer | Main responsibility |
|---|---|
| Frontend or client | Sends HTTP requests and displays the returned data or errors |
| Middleware | Handles CORS and adds request IDs, response timing, and request logging |
| Router | Selects the endpoint, accepts HTTP input, and returns the HTTP response |
| Dependencies | Create database sessions, repositories, and services, and check authentication and roles |
| Pydantic schema | Validates request data and controls the structure of response data |
| Service | Applies application business rules and coordinates repository operations |
| Repository | Creates SQLAlchemy queries and reads or writes database records |
| Database | Stores employees, users, and refresh-token records |
| Exception handler | Converts validation, application, and database errors into a consistent JSON response |
