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
`pg_restore`. Keep backups off the database host. Backup frequency and how
long to keep backups are confirmed in C19. Run daily and retain 30 days.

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
The 2026-12-15 V1 native rehearsal repeated these checks through revision
`0017`, including offline upgrade SQL and the loopback Nginx check.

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

## V1 release and image preflight

Stop the backend before taking the release backup. Keep it stopped through
the upgrade to `0017`. The updated purchase line schema and repair workflow
take effect together with the application. Downgrades that would discard
purchase part lines, repair history, warranty claims, maintenance schedules
or financial records abort. Rehearse a restore or a forward fix with a
disposable copy of the database.

The database image layers Debian updates over PostgreSQL 17 on Debian
Trixie. Both Compose configurations use that target. The Python images
apply Debian updates as well and use uv during builds. A fresh release
build must refresh the base images and the APT layer. The routine build uses
the distribution's current repositories. If the build's environment needs
an earlier official Debian snapshot, set `--build-arg DEBIAN_SNAPSHOT=YYYYMMDDTHHMMSSZ`
on the build command. APT still validates signatures, freshness and package
hashes. Scan and approve the images selected for the actual release.

### Database runtime credentials

Set `POSTGRES_RUNTIME_USER` and `POSTGRES_RUNTIME_PASSWORD` together in the
release environment. Compose uses them for the running API and retains
`POSTGRES_USER` and `POSTGRES_PASSWORD` for the database and migration service.
For local development the API can fall back to the database credentials.

Provision a non-owner login role with a dedicated secret. Run the following in
the application database as its migration owner. Set the password using
`\password morix_runtime` in an interactive `psql` session.

```sql
CREATE ROLE morix_runtime LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOREPLICATION;
GRANT USAGE ON SCHEMA public TO morix_runtime;
GRANT SELECT, INSERT, UPDATE, DELETE ON ALL TABLES IN SCHEMA public TO morix_runtime;
REVOKE INSERT, UPDATE, DELETE ON TABLE public.alembic_version FROM morix_runtime;
REVOKE UPDATE, DELETE ON TABLE public.audit_events FROM morix_runtime;
```

Create the role once per PostgreSQL cluster. Review and reapply grants after
upgrading the schema or restoring an older backup. Verify that the runtime
role cannot create objects in the application schema. Pre-create the runtime
role when restoring a backup containing its grants into another cluster.
Use the migration profile for administrative tasks such as audit pruning.
[PostgreSQL object privileges](https://www.postgresql.org/docs/17/sql-grant.html)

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

The restore was verified both from a local dump file and from standard
input through `docker compose exec -T`. The updated PostgreSQL 17.12
Compose rehearsal restored a `0012` backup, migrated to `0017`, checked
model drift and verified authenticated API access.

## Scheduled maintenance

Run these from the host's scheduler (for example cron) in the project
directory. Each starts a one-off container and exits.

| Job | Command | Frequency |
|---|---|---|
| Delete old login sessions | `docker compose run --rm backend python -m app.modules.users.cli prune-sessions` | Daily. Removes sessions that expired or were revoked more than 30 days ago (`--older-than-days` to change). |
| Delete old audit events | `docker compose --profile migrate run --rm migrate python -m app.modules.users.cli prune-audit --older-than-days N` | Not scheduled until the owner sets the retention period (Q18 in `docs/BUSINESS_REQUIREMENTS.md`). There is no default. |
| Create editable staff roles | `docker compose run --rm backend python -m app.modules.users.cli seed-roles` | Bootstrap. Preserves existing role definitions. Assign staff separately after review. |
| Backup | deploy/ubuntu/morix-backup.timer and backup.sh | Daily, encrypted off-host, 30 days. See UBUNTU_DEPLOYMENT.md. |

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

## Approved Ubuntu release

Use [UBUNTU_DEPLOYMENT.md](UBUNTU_DEPLOYMENT.md) for Ubuntu, Nginx TLS, the
automated backup service and timer, 30-day retention and encrypted restore.
The daily schedule and backup retention are owner-confirmed. Audit retention
and recovery targets remain owner decisions.
