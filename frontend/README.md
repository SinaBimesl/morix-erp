# MorixERP staff frontend

The owner authorized frontend development on 2026-12-18. This application uses
React, TypeScript, Vite, Tailwind, locally owned shadcn-style Radix primitives,
TanStack Query/Router/Table, React Hook Form, Zod and a generated OpenAPI client.
The backend API and PostgreSQL 17 deployment requirements remain authoritative.

Use Node 22.12 or newer within a supported Node release. From the repository root,

```sh
npm ci --prefix frontend
npm run --prefix frontend assets:check
npm run --prefix frontend dev
```

Start the existing backend on loopback port 8000 with a development PostgreSQL 17
database. Vite proxies `/api` and `/health` to that server. Override
`MORIX_API_TARGET` for a different loopback backend. Browse `http://127.0.0.1:5173`.
Authentication requires a real internal staff account. There is no customer login.

The app keeps the opaque bearer token only in memory. Reloading requires sign-in.
A 401 clears the session and query cache. Effective grants refresh on focus,
every minute, after writes, and after 403 responses. Password-change restrictions
use the real API. Mutations never retry automatically. UI permissions guide users;
the server checks all actions and prevents escalation.

## Owner assets

Source `fonts/` and `logo/` belong to the owner. Never change, stage or replace them,
or change the owner's `.gitignore`. A fresh checkout/CI context must receive these
files from the owner's asset store before development or deployment. Git ignore
rules do not provision files in CI. The current allowlist uses the original
`logo/png/02 Main White.png`, regular Vazir and bold Vazir. Local Vazirmatn is
preferred when a supported file exists. No Vazirmatn was supplied at implementation.

`MORIX_ASSET_ROOT` may point to a separately provisioned directory containing
`fonts/` and `logo/`. `MORIX_LOGO_FILE` selects another original logo relative to
that directory. `npm run assets:check` fails clearly when required files are absent.
Vite serves only the allowlisted files, and production builds emit copies inside
`dist/brand`. Source bytes remain untouched. Include the build output in release
artifacts; deployment must never depend on an ignored source directory on the host.
The owner manages Git ignore entries for `frontend/node_modules/` and local tooling.

## Architecture and data semantics

`src/api/schema.d.ts`, `operations.ts` and `contract.json` derive from
`docs/openapi.v1.json`. Every operation wrapper is type-checked against the generated
paths. The shared form adapter has one explicit dynamic boundary and validates
bodies with Zod before calling those wrappers. Run `api:generate` after an approved
backend contract update; `api:check` detects type or metadata drift.

`features/modules.ts` maps business modules to Persian labels, reference selectors,
list columns and workflow controls. Shared workspace, detail, related-record and
line-entry forms use actual endpoint parameters and schemas. Module writes are
one HTTP transaction each. Repair stages, purchase receipt, stock movements,
production progress, sales, warranty and finance remain independent postings.
The frontend introduces no cross-context posting or backend policy.

Persian calendar entry uses Tehran time and sends timezone-aware UTC instants.
Decimal values stay strings, including financial amounts beyond Number precision.
Numbers and dates are localized for display. IRR, IRT and USD stay explicit; only
the API's conversion tool applies 1 IRT = 10 IRR. Different currencies are never
aggregated. Stock and payment request IDs stay stable for the same retry body;
a changed operation receives a new ID. Other uncertain writes require checking
current server state before retrying. PATCH submits changed fields and contract-required companion fields; explicit
nullable clears are separate controls.

Lists use server pagination and actual filters. Search is visibly page-scoped.
Reference selectors fetch real permitted records and preserve historical links.
Missing reference-read permission is explained rather than fabricating options.
All business text is rendered as React text. Unexpected server errors show a safe
message and request ID. Validation retains input, associates errors with fields,
and exposes an error summary. Mobile navigation and dialogs use Radix focus handling.

## Verification

```sh
npm run --prefix frontend api:check
npm run --prefix frontend typecheck
npm run --prefix frontend lint
npm run --prefix frontend format:check
npm run --prefix frontend test
npm run --prefix frontend build
```

Browser tests require the real API backed by a disposable PostgreSQL 17 database.
They create real records. Use a separate `*_test` database from backend pytest.
Set the existing `POSTGRES_HOST`, `POSTGRES_PORT`, `POSTGRES_USER`,
`POSTGRES_PASSWORD`, `POSTGRES_DB` environment values for that disposable database,
then run from the repository root,

```sh
(cd backend && .venv/bin/alembic upgrade head)
export MORIX_E2E_CREDENTIALS="$(mktemp -u /tmp/morix-e2e-credentials.XXXXXX)"
backend/.venv/bin/python frontend/scripts/provision-e2e.py
(cd frontend && npx playwright install chromium)
MORIX_E2E_START_BACKEND=1 npm run --prefix frontend test:e2e
```

The provisioner verifies PostgreSQL 17, requires a `*_test` name, seeds catalog,
organisation and editable templates, and writes a unique administrator credential
file with mode 0600. It never resets a schema or deletes existing records.
Playwright can start the backend using these environment values, and starts Vite.
A prestarted same-origin rehearsal can use `MORIX_WEB_URL` instead.
If the browser download is unavailable, set `PLAYWRIGHT_CHROMIUM_EXECUTABLE` to
an installed Chromium path. Browser version differences remain part of the evidence.
The tests exercise API-backed workflows, RTL/mobile and automated accessibility;
they do not substitute mocks. Keep temporary credentials and test artifacts private.

## Ubuntu deployment

Build the static artifact locally with `npm ci` and `npm run build`, or use Docker
BuildKit from the repository root after provisioning the owner assets,

```sh
docker build -f frontend/Dockerfile --target static \
  --output type=local,dest=/tmp/morix-web-release .
```

The Dockerfile-specific build ignore file excludes dependencies, Git and backend
secrets. It explicitly includes original font/logo build inputs. Export the release
to a versioned directory under `/var/www/morix-erp/releases/`, then atomically update
`/var/www/morix-erp/current` to point to it. Keep the prior directory for rollback.
Serve static files as read-only data. Node is needed only for building.

`deploy/ubuntu/nginx.frontend.conf` extends the existing Ubuntu TLS/API configuration
with the SPA fallback, static files and same-origin policy headers. Replace example
host/certificate paths, keep network restrictions and login limits, run `nginx -t`,
and reload only after the backend migration/release checks in `docs/UBUNTU_DEPLOYMENT.md`.
Browser routes must return index.html; missing JS/fonts must return 404. The real
backend retains API error statuses and X-Request-ID. The documentation locations preserve their existing CDN/inline bootstrap policy
inside the workshop network gate; the SPA keeps its stricter script policy.
No backend Compose services, persistent volumes or database contracts are changed.

Actual Ubuntu host, trusted TLS, access networks, backups/retention activation,
staff grants and the existing CVE disposition remain production acceptance gates.

The local production rehearsal can be repeated after building, using the same
isolated PostgreSQL 17 values and private test credential file,

```sh
MORIX_NGINX_BIN=/path/to/nginx-with-ssl \
  backend/.venv/bin/python frontend/scripts/rehearse-release.py
```

It uses private high ports, a temporary certificate and temporary Nginx configuration.
Python verifies the certificate chain and hostname. Browser tests explicitly allow
that temporary self-signed certificate using a Playwright-only setting; no frontend
production security setting or system trust store is changed. Both child servers
are stopped on completion. The normal Docker build still needs a working daemon.
