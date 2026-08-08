# YouTube Explanation Script — Employee Management API

Target length: **18–22 minutes**. Structure below is beat-by-beat with what to show
on screen. Talking points are written to be spoken, not read aloud verbatim.

---

## 0:00 — Hook (45 sec)

*Screen: `/docs` already open, run one filtered query live.*

> "Most FastAPI tutorials stop at `@app.get('/items')`. That's a demo, not an API.
> Today we build the version you'd actually ship — layered architecture, dependency
> injection, real validation, a consistent error contract, structured logging, and
> a Docker image. By the end you'll have Swagger docs that a frontend team can build
> against without asking you a single question."

Run this on camera before explaining anything:
```
GET /api/v1/employees?q=engineer&department=Engineering&min_salary=900000&sort_by=salary&sort_order=desc
```
Show the `meta` block. *"One endpoint. Search, filter, sort, pagination. Let's build it."*

---

## 0:45 — API design (4 min)

*Screen: whiteboard / diagram, then the folder tree.*

Cover, in this order:

1. **Resource-oriented design.** One noun, HTTP verbs for actions. No `/getEmployee`,
   no `/deleteEmployeeById`. The verb is already in the request.
2. **Versioning in the URL.** `/api/v1` — you will break something eventually, and v2
   needs somewhere to live.
3. **The layer diagram.** Draw it: Router → Service → Repository → DB.
   - Router: parses and validates, returns a response model. No SQL, no `try/except`.
   - Service: business rules. Raises domain exceptions. Doesn't know HTTP exists.
   - Repository: the only place SQLAlchemy is imported.
   - *"Say the boss wants Postgres instead of SQLite. How many files change? One."*
4. **Status codes as contract.** 201 create, 204 delete, 400 bad sort field,
   404 missing, 409 duplicate, 422 validation.
5. **The error envelope.** Show a 404 body. Emphasise `request_id`.
   *"A user reports 'it broke'. They give you this id. You grep your logs and you
   have the exact trace. That's the difference between a demo and production."*

**Demo:** `GET /api/v1/employees/9999` → show the envelope.

---

## 5:00 — Folder structure (3 min)

*Screen: VS Code file explorer, expand each folder as you name it.*

Walk `app/` top to bottom: `core/`, `db/`, `models/`, `schemas/`, `repositories/`,
`services/`, `api/`, `middleware/`.

Key line to land:

> "Notice I grouped by *responsibility*, not by resource. If I add a Department
> resource tomorrow, I add one file to each folder and change nothing that already
> exists. The alternative — one `employee.py` with the model, the schemas, the routes
> and the queries all in it — is faster for the first resource and unmaintainable by
> the fifth."

Also explain **why `models/` and `schemas/` are separate**: the ORM model is your
database shape, the Pydantic schema is your API shape. They are not the same thing
and coupling them means every column rename becomes a breaking API change.

---

## 8:00 — Routes and APIRouter (3 min)

*Screen: `app/api/v1/endpoints/employees.py`, then `router.py`, then `main.py`.*

1. `APIRouter(prefix="/employees", tags=["Employees"])` — prefix and tags declared once.
2. `router.py` aggregates; `main.py` mounts with `prefix=settings.API_V1_PREFIX`.
   *"To ship v2, you copy the folder and mount it at /api/v2. The v1 clients never notice."*
3. **The route-ordering gotcha — this is the moment worth pausing on.**
   `/employees/search` is declared *before* `/employees/{employee_id}`. FastAPI matches
   top-down. Flip the order on camera, hit `/search`, show the 422 as it tries to parse
   `"search"` as an integer, then flip it back. People remember bugs they've seen.
4. Query params grouped: search, filter, sort, paginate — and why they belong on the
   collection endpoint rather than as separate routes. *"They compose. `/searchEmployees`
   and `/filterEmployees` don't."*
5. **Sort whitelisting.** Show `SORTABLE_FIELDS`. *"Never interpolate a user string into
   ORDER BY. This dict is the whitelist, and anything else gets a 400 that tells the
   client which fields are legal."*

**Demo:** `?sort_by=drop_table` → 400 with the allowed list in `details`.

---

## 11:00 — Request validation (4 min)

*Screen: `app/schemas/employee.py`.*

Three tiers, in order:

1. **Types and constraints.** `EmailStr`, `Field(gt=0)`, `Annotated` reusable types,
   `Enum` fields. *"Written once, enforced on every request, and it shows up in
   Swagger for free."*
2. **`@field_validator`** — one field, real rule. Use `date_of_joining` (no future dates).
3. **`@model_validator(mode="after")`** — across fields. Use the empty-PATCH rejection.

Then the part most tutorials skip — **why there are three schemas, not one**:

| Schema | Verb | Shape |
|---|---|---|
| `EmployeeCreate` | POST | everything required |
| `EmployeeReplace` | PUT | everything required, code immutable |
| `EmployeeUpdate` | PATCH | everything optional, ≥1 required |

> "If you use one schema for all three, you have to mark every field optional — and
> then your create endpoint happily accepts an employee with no name."

**The `exclude_unset=True` point** — worth 60 seconds on its own:

> "Without this, 'I didn't send the field' and 'I sent null' look identical, and your
> partial update silently wipes columns the client never mentioned. I have seen this
> destroy production data."

**Demo:** POST an invalid payload — bad email, negative salary, future date, malformed
code — and show all five field errors returned at once, not one at a time.

---

## 15:00 — Dependency injection (2.5 min)

*Screen: `app/api/deps.py`.*

1. Trace the chain: `get_db → get_employee_repository → get_employee_service → route`.
2. **Session lifecycle.** `yield`, `finally: close()`, `except: rollback()`.
   *"FastAPI runs the code after `yield` when the response is done. That's your cleanup,
   guaranteed."*
3. **Reusable query-param dataclasses.** `PaginationParams`, `SortParams`,
   `EmployeeFilterParams` injected with `Depends()`.
   *"Eight filter parameters, declared once, reused on every list endpoint, and Swagger
   documents all of them automatically."*
4. **The testing payoff.** Open `tests/conftest.py`:
   ```python
   app.dependency_overrides[get_db] = override_get_db
   ```
   *"One line, and the entire app runs against a throwaway database. That single line
   is the reason DI is worth learning."*

Run `pytest -v` on camera. 22 green.

---

## 17:30 — Swagger documentation (2.5 min)

*Screen: split — code on the left, `/docs` on the right, refreshing as you edit.*

Show the three URLs: `/docs`, `/redoc`, `/openapi.json`.

Then go through what makes them *good*, editing live so the docs update in front of
the viewer:

1. `response_model=` — documents the response **and** filters the output.
2. `responses={404: {"model": ErrorResponse}}` — error shapes documented too.
3. `summary=` / `description=` with Markdown.
4. `tags=` + `openapi_tags` — grouped sections.
5. `json_schema_extra` example — "Try it out" opens pre-filled. **Demo this.**
6. Enums → dropdowns. **Demo this too** — it always gets a reaction.

> "Everything you just saw came out of the type hints and one decorator. There is no
> separate docs file to forget to update — which is why these docs are still correct
> six months from now."

---

## 20:00 — Docker (2 min)

*Screen: `Dockerfile`, then a terminal.*

- **Multi-stage**: build wheels in stage one, install only wheels in stage two.
  *"No compiler, no build cache in your production image."*
- **Non-root user.** One line, and your container stops being a root shell.
- **`HEALTHCHECK`** hitting `/api/v1/health` — this is why the health endpoint exists.
- **`PYTHONUNBUFFERED=1`** — without it your logs sit in a buffer and you debug blind.
- `.dockerignore` — tests, docs and the local `.db` never enter the build context.

```bash
docker compose up --build
```

Show `docker ps` with the health status going `starting → healthy`, then hit `/docs`
on port 8000.

---

## 22:00 — Close (30 sec)

> "Repo's in the description. Clone it, run `docker compose up`, and open `/docs`.
> Next up: JWT auth using the same dependency-injection pattern — because once you've
> got `get_current_user` as a dependency, protecting a route is a one-line change."

---

## Recording checklist

- [ ] `make clean` first — delete `employees.db` so seeding runs on camera
- [ ] Font size ≥ 16pt in VS Code and the terminal (most viewers are on phones)
- [ ] Hide `.env` and any real credentials before screen share
- [ ] Have Swagger, VS Code and a terminal on three preset window layouts
- [ ] Record the "route ordering bug" demo twice — it's the most memorable moment
- [ ] Pin a comment with the timestamps below

## Pinned-comment timestamps

```
00:00  Intro & live demo
00:45  API design & layered architecture
05:00  Folder structure
08:00  Routes & APIRouter
11:00  Request validation with Pydantic
15:00  Dependency injection
17:30  Swagger documentation
20:00  Dockerizing the app
22:00  Wrap up
```

---
---

# Part 2 — Authentication (separate video, ~20 min)

Auth is too big to bolt onto the end of the first video. It is also the single most
searched FastAPI topic, so it deserves its own upload.

## 0:00 — Hook (40 sec)

*Screen: hit `GET /employees` with no token, get the 401. Then log in via Swagger's
Authorize button and hit it again.*

> "Last video we built the API. Anyone on the internet could delete every employee
> in it. Today we fix that — JWT, bcrypt, roles, and refresh tokens that detect
> when they've been stolen."

## 0:40 — Password hashing (3 min)

*Screen: `app/core/security.py`.*

- **Never store passwords.** Hash them. Show a real bcrypt digest and point out the
  `$2b$12$` prefix: algorithm, cost factor, then salt+hash.
- **The salt is inside the digest.** Hash the same password twice on camera, get two
  different strings. *"That's why rainbow tables don't work here."*
- **Why bcrypt over SHA-256.** SHA-256 is fast, and fast is the enemy. A GPU does
  billions of SHA-256 per second. Bcrypt at cost 12 does about four per second per core.
- **The 72-byte trap.** *"Bcrypt silently ignores everything past 72 bytes. If your
  user pastes a 100-character passphrase, the last 28 characters do nothing and
  nobody tells them. We reject instead."*
- **`fake_verify()` — the subtle one.** Show it. *"If a missing email returns instantly
  and a wrong password takes 250ms, I can enumerate your entire user list with a
  stopwatch. This burns the same CPU either way."* Run the timing test on camera.

## 3:40 — JWT structure (3 min)

*Screen: paste a real token into jwt.io, or decode it live in Python.*

- Three base64 parts: header, payload, signature. **Decode the payload on camera.**
  *"Anyone can read this. It is signed, not encrypted. Never put a secret in a JWT."*
- Walk the claims: `sub`, `role`, `type`, `exp`, `iat`, `jti`, `iss`, `aud`.
- **The `type` claim is the star of this section.** Demo it: grab a refresh token,
  send it as `Authorization: Bearer`, get a 401. *"Without that one claim, your
  seven-day refresh token works as an access token, and your fifteen-minute
  session is actually a seven-day session."*
- Show `SECRET_KEY` and the production startup guard. *"This is the whole security
  of the system. Commit it to Git and it is over."*

## 6:40 — OAuth2 password flow and `get_current_user` (4 min)

*Screen: `app/api/deps.py`, then Swagger.*

1. `OAuth2PasswordBearer(tokenUrl=...)` — *"this one line is what puts the Authorize
   button in Swagger."* **Demo it**: click Authorize, log in, then run three
   different endpoints without touching a header. This lands every time.
2. `OAuth2PasswordRequestForm` — explain why the field is called `username` even
   though we accept an email. *"That's the OAuth2 spec, not my choice."*
3. Trace `get_current_user`: decode → validate type → look up user → return.
   *"Every protected route in this app goes through this one function. One choke
   point, one place to audit."*
4. `auto_error=False` — why we raise our own 401 instead of FastAPI's default:
   consistent error envelope, and the `WWW-Authenticate` header.

## 10:40 — Role-based access (3 min)

*Screen: `RoleChecker` in deps.py, then `employees.py`.*

- Show `RoleChecker` as a **callable class dependency**. *"A class with `__call__`,
  configured once, reused everywhere."*
- Per-route: `dependencies=[AdminOnly]`. Per-router: `APIRouter(dependencies=[AdminOnly])`.
  *"Twelve admin routes, one line."*
- **Demo:** log in as a normal user, try `DELETE /employees/1`, get the 403 with
  `required_roles: ["admin"]` in the details.
- **401 vs 403 — spend a full minute here.** *"401 means I don't know who you are —
  go refresh your token. 403 means I know exactly who you are and the answer is no —
  refreshing will never help. Most tutorials return 401 for both, and then the
  frontend can't tell whether to retry or show an error."*

## 13:40 — Refresh tokens (5 min — the payoff section)

*Screen: whiteboard first, then `auth_service.refresh()`.*

1. **Why two tokens.** Draw the table: access = short + stateless, refresh = long +
   revocable. *"Stateless means fast. It also means you can't revoke it. So make it
   expire fast."*
2. **Why refresh tokens go in the database.** *"This table is what makes logout
   actually log you out."*
3. **Stored as SHA-256, not plaintext.** *"Database dump? Attacker gets nothing usable."*
   And why not bcrypt: the token already has 200+ bits of entropy, and you need an
   indexed lookup, not a 250ms comparison.
4. **Rotation + reuse detection** — the moment worth the whole video.
   Whiteboard it: token A → refresh → token B. Then A comes back.
   *"Only two explanations: someone stole A, or your client is broken. Either way,
   the safe move is to kill every session and make them log in again."*
   **Demo on camera:** refresh, replay the old token, watch the 401 — then show that
   the *new* token is dead too. Show the ERROR log line firing.
5. Mention the OAuth 2.0 security BCP recommends exactly this. Credibility matters
   on security topics.

## 18:40 — Test suite (1.5 min)

Run `pytest -v`. 59 green.

Scroll the auth test names and read three aloud:
`test_unknown_email_gives_same_error_as_wrong_password`,
`test_refresh_token_rejected_at_a_protected_route`,
`test_reuse_detection_revokes_the_whole_family`.

> "Security code you haven't tested is security theatre. Every claim I made in this
> video has a test asserting it."

## 20:10 — Close (30 sec)

> "Next: Alembic migrations — because `create_all()` cannot add a column, and the
> first time you rename a field in production you'll find that out the hard way."

## Part-2 timestamps

```
00:00  Intro & the 401 demo
00:40  Password hashing with bcrypt
03:40  JWT structure & claims
06:40  OAuth2 password flow & get_current_user
10:40  Role-based access control
13:40  Refresh tokens, rotation & reuse detection
18:40  Testing the security layer
20:10  Wrap up
```

## Recording notes

- **jwt.io pastes leave your token in a third-party page.** Use a throwaway token,
  or decode locally with `jwt.decode(..., options={"verify_signature": False})`.
- Blur or regenerate `SECRET_KEY` before publishing — viewers *will* pause and read it.
- The bcrypt timing demo needs `BCRYPT_ROUNDS=12`; the test suite uses 4 for speed,
  so don't demo timing from a pytest run.
- Best single moment for the thumbnail: the reuse-detection 401 with the red ERROR
  log line visible.
