#!/bin/bash
set -euo pipefail
umask 077
: "${RESTIC_REPOSITORY:?Set an off-host restic repository}"
: "${RESTIC_PASSWORD_FILE:?Set the encryption password file}"
: "${BACKUP_HOST:?Set a stable unique deployment identity}"
: "${RUNTIME_DIRECTORY:?Run with a private runtime directory on tmpfs}"
: "${COMPOSE_DIRECTORY:=/srv/morix-erp}"
case "$RESTIC_REPOSITORY" in
    sftp:*|s3:https://*|rest:https://*) ;;
    *) echo "Use an authenticated off-host SFTP, HTTPS S3 or HTTPS restic repository" >&2; exit 1 ;;
esac
test "$(stat -f -c %T "$RUNTIME_DIRECTORY")" = tmpfs
exec 9>"$RUNTIME_DIRECTORY/backup.lock"
flock -n 9
dump_file=$(mktemp "$RUNTIME_DIRECTORY/database.XXXXXX")
trap 'rm -f "$dump_file"' EXIT
script_directory=$(dirname "$(readlink -f "$0")")
cd "$COMPOSE_DIRECTORY"
docker compose exec -T db sh -ec 'pg_dump -U "$POSTGRES_USER" -Fc "$POSTGRES_DB"' > "$dump_file"
test "$(head -c 5 "$dump_file")" = PGDMP
restic backup --host "$BACKUP_HOST" --tag morix-daily --stdin --stdin-filename database.dump < "$dump_file"
restic check
# Select by wall-clock age. --keep-within is relative to the newest snapshot.
snapshot_file=$(mktemp "$RUNTIME_DIRECTORY/snapshots.XXXXXX")
trap 'rm -f "$dump_file" "$snapshot_file"' EXIT
restic snapshots --json --host "$BACKUP_HOST" --tag morix-daily > "$snapshot_file"
python3 "$script_directory/retention.py" "$snapshot_file" |
    while IFS= read -r snapshot_id; do
        restic forget "$snapshot_id"
    done
restic prune
restic check
echo "Daily encrypted backup and 30-day retention completed"
