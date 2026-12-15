# Operations

Running MorixERP after deployment: backups, restore, and scheduled
maintenance. Installation and the release procedure (back up → build →
review SQL → migrate → start) are in `README.md`.

Each section says what has been verified. Local PostgreSQL rehearsals have
used PostgreSQL 15 and 17 with the same client flags. Consult P1.7/P6.5 for
Compose verification.

## Backup

```sh
docker compose exec -T db sh -c 'pg_dump -U "$POSTGRES_USER" -Fc "$POSTGRES_DB"' > backup.dump
```

`-Fc` is PostgreSQL's custom format: compressed, and restored with
`pg_restore`. Keep backups off the database host. How often to back up and how
long to keep backups is the owner's decision.

Verified locally (2026-11-27): a migrated database with seeded departments and
catalog, a superuser and audit events was dumped with `pg_dump -Fc` and
restored into an empty database. After the restore:
- `alembic current` reported the head revision;
- the API, running against the restored database, logged the superuser in;
- the API served all departments, catalog rows and audit events.

Reverified on PostgreSQL 17.12 on 2026-12-14. A backup at revision `0002`
was restored in a disposable database and upgraded to `0011`. Alembic
reported no drift. A real uvicorn process read database readiness, signed
in the restored superuser, and served customer and reporting operations.
The 2026-12-15 readiness rehearsal repeated these checks through revision
`0012`, including offline upgrade SQL and the loopback Nginx check.

## Revision 0012 preflight

The quantity checks validate existing inventory and purchase data during
upgrade. Run the following read-only checks when reviewing a database that
has received imports or direct SQL writes:

```sql
SELECT count(*) FROM stock_items WHERE balance = 'NaN'::numeric;
SELECT count(*) FROM stock_movements
WHERE delta = 'NaN'::numeric OR balance_after = 'NaN'::numeric;
SELECT count(*) FROM purchase_request_lines WHERE quantity = 'NaN'::numeric;
```

Expect zero in each query. If a count is nonzero, reconcile the affected rows
with their source records before upgrading. Alembic rolls back the whole
revision if a check fails. PostgreSQL's comparison rules allow NaN to pass a
positive or nonnegative comparison, so the migration tests cover this case.
[PostgreSQL numeric types](https://www.postgresql.org/docs/17/datatype-numeric.html)

## Restore

Restoring replaces the database. Stop the backend first so nothing writes
during the restore.

```sh
docker compose stop backend
docker compose exec -T db sh -c \
  'dropdb -U "$POSTGRES_USER" --if-exists "$POSTGRES_DB" && createdb -U "$POSTGRES_USER" "$POSTGRES_DB"'
docker compose exec -T db sh -c \
  'pg_restore -U "$POSTGRES_USER" --no-owner --exit-on-error -d "$POSTGRES_DB"' < backup.dump
docker compose --profile migrate run --rm migrate alembic current   # expect "(head)"
docker compose up -d backend
```

If `alembic current` shows an older revision, the backup predates the current
release. Run the `migrate` service before starting the backend.

Verified locally: the `pg_restore --no-owner --exit-on-error` step, reading the
dump from a file. Not yet verified: the Docker form, including reading the
dump from standard input through `docker compose exec -T`.

## Scheduled maintenance

Run these from the host's scheduler (for example cron) in the project
directory. Each starts a one-off container and exits.

| Job | Command | Frequency |
|---|---|---|
| Delete old login sessions | `docker compose run --rm backend python -m app.modules.users.cli prune-sessions` | Daily. Removes sessions that expired or were revoked more than 30 days ago (`--older-than-days` to change). |
| Delete old audit events | `docker compose run --rm backend python -m app.modules.users.cli prune-audit --older-than-days N` | Not scheduled until the owner sets the retention period (Q18 in `docs/BUSINESS_REQUIREMENTS.md`). There is no default. |
| Backup | See [Backup](#backup) | Owner's decision. |

Example crontab line (adjust the path):

```cron
17 3 * * * cd /srv/merp && docker compose run --rm backend python -m app.modules.users.cli prune-sessions
```

Both prune commands are covered by tests (`tests/users/test_audit_and_cli.py`).
The cron form is not verified.

## Logs

The backend writes one JSON line per request to stderr (`docker compose logs
backend`): request id, method, path, status, duration, user id. Tokens,
passwords, request bodies and query strings are never logged. Every HTTP
response, including an unhandled 500, carries `X-Request-ID`; quote it when
reporting a problem. The same ID appears in the single request log. A stream
that fails after headers were sent retains its original response status; its
request log records the failure with that status and ID.

Exception messages and tracebacks can contain credentials or database values.
Request error logs retain only the exception type. The application also
sanitizes uvicorn's ASGI exception logs and hides SQL bound parameters on its
engine. Use the request ID, error type and audit history to investigate; do
not enable raw exception/body logging in production. Operator log access
still needs deployment controls; see [SECURITY_REVIEW.md](SECURITY_REVIEW.md).

## Client IPs behind a reverse proxy

Set `FORWARDED_ALLOW_IPS` in `.env` to the proxy's address as the backend
container sees it (see `.env.example`). Otherwise audit and session records
show the proxy's address instead of the client's.

## Login rate limit

[The Nginx example](nginx-login.conf) is a loopback-only reference configuration
for an Nginx instance directly receiving client connections. Include the file
in Nginx's `http` block, then run `nginx -t`. It proxies to the backend at
`127.0.0.1:8000` and listens on `127.0.0.1:8080`. It starts with ten login
requests per minute per peer IP and a burst of five excess requests. A rejected
request receives HTTP 429 with a JSON detail and an edge-generated
`X-Request-ID`. The backend still applies its account lockout.
See the [Nginx request limit module](https://nginx.org/en/docs/http/ngx_http_limit_req_module.html).

Verified with Nginx 1.30.9 and uvicorn on loopback. A burst produced 429 with
the expected JSON and request ID. A second peer could still log in, client
headers could not rotate the first peer's bucket, and liveness stayed
available. The second peer's IP was recorded in the login audit event.

The sample overwrites the forwarded IP header with the connection peer. Match
`FORWARDED_ALLOW_IPS` to the actual edge addresses seen by the backend. Before
production activation, verify trusted hops, TLS termination and burst settings
for shared workshop IPs. Keep the upstream accessible only through the intended
edge and trusted local operators. A proxy-generated 429 does not reach the
application and has no application audit event.
