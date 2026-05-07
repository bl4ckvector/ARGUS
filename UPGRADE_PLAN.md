# ARGUS Upgrade Plan

Generated from knowledge-graph analysis (graphify) on 2026-05-05.

---

## Phase 1 — Security Hardening *(must-fix)*

The biggest real vulnerability: **role enforcement is frontend-only**. Any HTTP client can `PATCH /api/users/anyone/role` right now.

### 1.1 Server-side auth dependency
- Add `X-Argus-User` header sent on every request from the frontend.
- Write `require_td()` FastAPI dependency: calls `db.get_user()`, raises `403` if `role != "td"`.
- Apply to: `change_role`, `delete_ticket`, `import_tickets`, `create_backup`.
- Write `require_user()` dependency for all other mutating endpoints.
- Explicitly block self-promotion in `change_role`.

### 1.2 CORS middleware
- Add `CORSMiddleware` with an explicit studio subnet allowlist (not `"*"`).
- Allow `X-Argus-User` in `allow_headers`.

### 1.3 Rate limiting
- Add `slowapi` to `requirements.txt`.
- Cap mutations at 30/min, backup/import at 5/min.
- Prevents a runaway Maya shelf button from hammering the server.

### 1.4 Input validation
- Add `max_length` to all Pydantic string fields (title: 200, description: 10_000, comment: 5_000, shot: 64, username: 64).
- Validate `type`, `priority`, `status`, `department`, `dcc` against `Literal[...]` enums.

### 1.5 .gitignore + remove DB from git
- Create `.gitignore` excluding `data/`, `backups/`, `__pycache__/`, `*.pyc`.
- Remove `data/argus.db` from git index — it is currently staged for commit.

### 1.6 Replace `print()` with `logging`
- Switch all `print()` calls in `database.py` and `run_server.py` to `logging.getLogger("argus")`.

---

## Phase 2 — Reliability & Performance

### 2.1 Pagination on `GET /api/tickets`
- Add `?limit=100&offset=0&status=&department=&assignee=` query params.
- Return envelope: `{"items": [...], "total": N, "limit": L, "offset": O}`.
- Drop comments from list response — return `comment_count` only, load comments on ticket open.
- Fix the N+1 query: replace per-ticket `SELECT comments` loop with one aggregated query.

### 2.2 Eliminate the 3-round-trip `update_ticket()`
- Currently: `get_ticket()` (existence check) → `UPDATE` → `get_ticket()` (return result).
- Change to: dynamic `UPDATE SET ... WHERE id=?` → check `rowcount == 0` for 404 → single `get_ticket()` at end.

### 2.3 SQLite retry / busy handling
- Add a retry decorator for `sqlite3.OperationalError("database is locked")`.
- Apply to all mutating DB functions.
- Do NOT add connection pooling — per-request connections are correct for SQLite + WAL.

### 2.4 Scheduled backups
- Add `apscheduler`. Daily backup at 02:00, 14-day rolling window.
- Replace `shutil.copy2()` in `backup_db()` with SQLite online backup API (`source.backup(target)`) — `shutil.copy2` on a live WAL DB is racy.

### 2.5 Atomic ticket ID generation
- `next_ticket_id()` currently does `SELECT MAX` + `INSERT` in two separate connections — race window.
- Wrap both in a single `get_db()` transaction, or use a `counters` table with `UPDATE ... RETURNING v`.

---

## Phase 3 — Architecture Cleanup

### 3.1 Split `database.py` by responsibility
```
argus/db/
  connection.py   # get_connection, get_db, init_db, retry decorator
  tickets.py      # ticket CRUD
  users.py        # user CRUD
  comments.py     # comment operations
  backup.py       # backup_db, scheduled job
  mapping.py      # row_to_ticket, row_to_comment, FIELD_MAP
```

### 3.2 Declarative camelCase / snake_case mapping
- Replace manual `steps_to_reproduce → stepsToReproduce` mapping in `row_to_ticket()`.
- Use a single `TICKET_DB_TO_API` dict — adding a field requires one entry, not two functions.

### 3.3 Split `api.py` into routers
```
argus/api/
  __init__.py   # FastAPI app, middleware, mount static
  deps.py       # require_user, require_td
  auth.py       # /api/auth/*
  users.py      # /api/users/*
  tickets.py    # /api/tickets/*
  admin.py      # /api/backup, /api/import, /api/export
  config.py     # /api/config
```

---

## Phase 4 — Testing

Test chokepoints first (`get_db`, `get_ticket` have the most connections in the graph).

```
tests/
  conftest.py              # tmp DB, init_db(), TestClient fixture
  test_db_connection.py    # WAL mode, foreign keys, retry decorator
  test_tickets_repo.py     # CRUD roundtrips, update returns None on missing ID
  test_users_repo.py       # register is idempotent, role validation
  test_field_mapping.py    # every DB column survives row_to_ticket() — catches camelCase drift
  test_auth_dependency.py  # no header → 401; artist on TD endpoint → 403; self-promote → 403
  test_input_validation.py # oversized fields rejected; bad enum values rejected
  test_pagination.py       # limit/offset/filter combos; total is correct
  test_concurrent_writes.py # 50 simultaneous creates → all unique IDs
  test_smoke.py            # login → create → comment → update → export → re-import
```

- Add `pytest`, `pytest-cov`, `httpx` to `requirements-dev.txt`.
- Target 80% coverage. Run with `pytest --cov=. --cov-report=term-missing`.

---

## Phase 5 — Frontend

Keep `static/index.html` as a single file. Do not introduce a full build pipeline.

- **Pre-compile JSX once** with `npx esbuild static/app.jsx --bundle --outfile=static/app.js`. Removes the 1MB+ runtime Babel download. Re-run after edits.
- **Centralize `fetch()` in one `api.js` module.** One place to set `X-Argus-User` header, handle errors, and apply pagination.
- **Add a cache buster** (`?v=<git-sha>`) on script tags so artists don't get a stale UI after redeploy.
- Skip: Next.js, Vite, TypeScript, component libraries — over-engineered for a 30-user studio tool.

---

## Execution Order

| Week | Work |
|---|---|
| 1 | Phase 1.1 (auth dep) + 1.2 (CORS) + 1.5 (`.gitignore`, remove DB from git) |
| 2 | Phase 1.3, 1.4, 1.6 + test infrastructure + Tier 1 DB tests |
| 3 | Phase 2.1 (pagination) + 2.2 (update_ticket) + Tier 2 security tests |
| 4 | Phase 2.3 (retry) + 2.4 (scheduled backup) + Tier 3 concurrency tests |
| 5+ | Phase 3 — one module at a time, tests in place to catch regressions |
| After | Phase 5 — frontend, only once backend is stable |

---

## Key Files

| File | Phase | Change |
|---|---|---|
| `api.py` | 1, 3 | Auth deps, CORS, rate limiting, validators, router split |
| `database.py` | 2, 3 | Retry decorator, online backup, atomic IDs, repo split, field map |
| `config.py` | 1 | Add `STUDIO_LAN_CIDR` for CORS allowlist |
| `run_server.py` | 1, 2 | Replace `print()` with logging; register backup scheduler |
| `requirements.txt` | 1, 2 | Add `slowapi`, `apscheduler` |
| `requirements-dev.txt` | 4 | Create with `pytest`, `pytest-cov`, `httpx`, `black`, `ruff`, `bandit` |
| `static/index.html` | 5 | Centralize fetch, pre-build JSX, add cache buster |
| `.gitignore` | 1 | Create — currently missing |
| `data/argus.db` | 1 | Remove from git index immediately |
