# Ubuntu backend deployment

**[Owner C20]** The release server uses Ubuntu Linux, Docker Compose, Nginx
and TLS. This runbook uses Ubuntu 24.04 LTS as a reversible operating default.
Supply the actual hostname, allowed workshop or VPN networks, SSH access,
support owner, backup endpoint and secrets for the release host.

## Host preparation

Install security updates and Docker Engine with Buildx and Compose using
Docker's Ubuntu repository instructions. Install Nginx, Certbot with its
Nginx plugin, restic, OpenSSH client, Python 3 and util-linux. Use root or a
reviewed deployment account for Docker operations.
[Docker Ubuntu instructions](https://docs.docker.com/engine/install/ubuntu/)

Place the reviewed release under /srv/morix-erp. Create .env from
.env.example, set production mode, generate database secrets, and retain
BACKEND_BIND_ADDRESS=127.0.0.1. Provision the restricted runtime database role
and set both runtime credential variables. Keep .env and backup credentials
root-readable only. Enable time synchronization before building or issuing
certificates. Confirm adequate free space for image builds and PostgreSQL.

Expose HTTPS only to approved staff networks. Allow SSH from the operator
network and HTTP for ACME validation when required. Keep PostgreSQL and port
8000 inaccessible to remote clients. Review Docker's firewall rules on the host.

## Build, initialize and upgrade

From /srv/morix-erp, follow README's production release commands. Stop the
API, back up existing data, refresh base images and package layers, review
SQL from the deployed revision, start the database, and run migrations.
Initial installation uses an empty database and the SQL review command
alembic upgrade head --sql.

Before revision 0018, check unsupported historical currencies.

    SELECT currency, count(*) FROM financial_records
    WHERE currency NOT IN ('IRR', 'IRT', 'USD') GROUP BY currency;

Resolve any result with Accounting. Migration aborts without relabeling or
converting financial data. Revision 0019 adds coverage records and an
optional claim reference. Downgrade refuses to discard configured terms.

Apply the runtime grants from OPERATIONS.md after migration. Bootstrap a
superuser using the interactive CLI password prompt. Run catalog seed,
seed-org and seed-roles via the migration profile. Assign roles explicitly.
Authorized managers can administer grants after receiving roles.manage
or users.assign_roles and can delegate only grants they hold.

    docker compose --profile migrate run --rm migrate python -m app.modules.users.cli seed-roles
    docker compose up -d backend
    curl --fail http://127.0.0.1:8000/health/db
    docker compose ps
    docker compose port backend 8000

Confirm the port reports 127.0.0.1:8000 and the database has no host port.

## Nginx, TLS and client identity

Replace erp.example.com in deploy/ubuntu/nginx.conf with the real hostname.
Obtain a certificate using the organization's ACME method. For an Internet
resolvable hostname, use a temporary HTTP virtual host with the ACME webroot
before installing the TLS virtual host. Private names require a trusted
internal CA or a supported DNS challenge. Install the supplied configuration
under /etc/nginx/conf.d, restrict staff networks, and remove conflicting
default sites. Test with nginx -t before reloading.

Set FORWARDED_ALLOW_IPS in .env to the precise peer address through which
host Nginx reaches the container. Measure that peer on the host. Verify
spoofed forwarded headers are replaced, actual staff IPs reach audit,
excessive logins return 429, and another staff peer can sign in. Test TLS
trust and hostname from a staff workstation.

Enable the certificate renewal timer for the selected Certbot installation,
run certbot renew --dry-run, and verify renewal reloads Nginx. Monitor expiry.
[Certbot Nginx instructions](https://certbot.eff.org/instructions?ws=nginx&os=pip)

## Daily encrypted backups and retention

**[Owner C19]** Backups run daily, encrypted off-host, with 30-day retention.
Use a dedicated remote SFTP repository under an approved backup account.
The example supports HTTPS object storage or a restic server as alternatives.
Provision and verify the SSH host key, a dedicated SSH key and remote
permissions before enabling the timer. Keep a recoverable copy of the
encryption secret outside the application server.

Install restic on the host. Create /etc/morix-backup.env from
deploy/ubuntu/backup.env.example, and create /etc/morix-backup.password with
a generated secret. Both files require mode 0600 and root ownership.
Load the environment, initialize the encrypted repository once, and verify
access without interactive prompts.

    set -a
    . /etc/morix-backup.env
    set +a
    restic init
    install -m 0644 deploy/ubuntu/morix-backup.service /etc/systemd/system/
    install -m 0644 deploy/ubuntu/morix-backup.timer /etc/systemd/system/
    systemd-analyze verify /etc/systemd/system/morix-backup.service /etc/systemd/system/morix-backup.timer
    systemctl daemon-reload
    systemctl start morix-backup.service
    systemctl enable --now morix-backup.timer
    systemctl list-timers morix-backup.timer
    journalctl -u morix-backup.service

The service dumps PostgreSQL to a private /run tmpfs directory, encrypts and
uploads with restic, checks repository integrity, removes this deployment's
tagged snapshots older than 30 elapsed UTC days, prunes unreferenced data,
then checks again. It serializes runs with flock and exits on dump, upload,
check or retention failure. It retains other hosts' and jobs' snapshots.
The timer runs at 02:15 UTC with up to 15 minutes of jitter and catches up
after downtime. Monitor failed services and snapshot age using the host's
alerting system. Daily scheduling permits roughly one day of data loss;
the owner must approve the actual recovery target.
[Restic encryption setup](https://restic.readthedocs.io/en/stable/030_preparing_a_new_repo.html),
[restic snapshot deletion](https://restic.readthedocs.io/en/stable/060_forget.html)

## Restore drill

On an isolated restore host, install the same release and restore credentials,
provision runtime roles, and load the backup environment. Select a snapshot
by its full ID and inspect its date and host.

    restic snapshots --host "$BACKUP_HOST" --tag morix-daily
    restic check
    install -d -m 0700 /run/morix-restore
    restic dump SNAPSHOT_ID database.dump > /run/morix-restore/database.dump

Stop the API and use the database recreation and pg_restore commands in
OPERATIONS.md with that dump as stdin. These replace the target database,
so confirm the isolated target before running them. Verify Alembic current,
upgrade if required, reapply runtime grants, start the API and verify login,
invoices and payment balances by currency, coverage records, and audit
history. Remove the plaintext dump from /run after the drill. Record elapsed
recovery time and validate it against the owner-approved target.

## Release acceptance

Local verification is recorded in BACKEND_ROADMAP.md. Before release, record
the actual Ubuntu version and image digests, restored snapshot ID and recovery
time, successful daily job and retention output, TLS and renewal evidence,
staff network and proxy tests, runtime grants and alert routing. Obtain
owner disposition of the residual libxml2 risk described in SECURITY_REVIEW.md.
Backend sign-off and frontend authorization are separate owner actions.

## Verification evidence and limits

The complete backend suite passed 464 tests on native PostgreSQL 17.12
and in the isolated Compose stack. Revisions 0018 and 0019 passed migration
and metadata drift tests. An isolated SFTP rehearsal executed the real daily
script, removed an expired snapshot, checked the encrypted repository and
restored a PostgreSQL dump. Separate probes verified retention selection and
that dump failure skips retention and removes its plaintext temporary file.

The service and timer passed systemd-analyze validation in an Ubuntu 24.04
container using a fixture Docker service. This checks unit syntax and the
UTC schedule. Actual timer activation requires the release host.

The additional latest-release and TLS proxy rehearsals encountered Btrfs
ENOSPC while Docker created or renamed OCI task files. Cleanup of task-owned
images and caches recovered a smoke container, but further attempts hit
ENOSPC again. The supplied TLS configuration still needs nginx -t and
end-to-end HTTPS verification on the release host. Earlier release evidence
through 0017 and the successful full Compose run are recorded separately.

## Development milestone update, 2026-12-18

The ENOSPC investigation observed a fully allocated Btrfs device with
separate data and metadata space. Docker's VFS driver performs deep copies,
increasing allocation pressure during repeated builds and container creation.
The historical peak reservation state was not captured. Directory rename
and rootfs-copy failures establish the affected filesystem operations.
[Btrfs space handling](https://btrfs.readthedocs.io/en/latest/trouble-index.html#enospc),
[Docker VFS storage](https://docs.docker.com/engine/storage/drivers/vfs-driver/)

Verification recovered using a separate overlay2 daemon with its store and
disposable PostgreSQL data on tmpfs. Cleanup removed only named obsolete
task images, and the original persistent volume inventory was preserved.
The working project and persistent database stores were retained.

The rebuilt current images passed an isolated release rehearsal through
0019, backup/restore and schema drift checks. The supplied Nginx configuration
passed nginx -t and certificate-validated HTTPS against the real API,
including login, authorized finance reads and request IDs. The certificate
was generated for local testing. Production trust, DNS, renewal, measured
client-IP forwarding and staff network access still require the release host.

On the Ubuntu host, inspect Docker storage and Btrfs data/metadata headroom
before builds. Use a storage driver supported by that host and keep disposable
verification data separate. Monitor free space and metadata allocation.
The local tmpfs setup is a verification environment choice.

Final development verification passed 465 tests on fresh PostgreSQL 17.12,
zero skipped, and migration CLI upgrade/current/check on another empty
disposable database reported 0019 (head) with no drift. Ruff and the uv
lockfile check passed. The original Btrfs-backed test attempt was discarded
after filesystem errors. Development completion and actual-host production
acceptance are separate roadmap gates.

## Authorized frontend integration, 2026-12-18

The owner approved the backend development milestone and frontend work.
Use the [frontend build and deployment procedure](../frontend/README.md)
and `deploy/ubuntu/nginx.frontend.conf` for the same-origin SPA. Original
ignored font/logo assets must be provisioned before build and copied only
into the static release artifact. The existing PostgreSQL, migration, TLS,
network, backup, CVE and actual-host acceptance gates remain in force.
