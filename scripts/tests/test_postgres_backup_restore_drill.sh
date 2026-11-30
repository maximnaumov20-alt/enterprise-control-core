#!/usr/bin/env bash
set -Eeuo pipefail
umask 077

# Real encrypted PostgreSQL backup/restore drill for the disposable CI Compose database.
# Never point this script at a production Compose project.
identity="${ECC_BACKUP_AGE_IDENTITY:-/tmp/ecc-ci-age-identity.txt}"
if [[ ! -r "$identity" ]]; then
  echo "A readable ECC_BACKUP_AGE_IDENTITY is required for the restore drill." >&2
  exit 2
fi
for command in docker age age-keygen; do
  command -v "$command" >/dev/null 2>&1 || {
    echo "$command is required for the restore drill." >&2
    exit 2
  }
done

suffix="${RANDOM}_$$"
source_db="ecc_restore_drill_source_$suffix"
target_db="ecc_restore_drill_target_$suffix"
work_dir="$(mktemp -d "${TMPDIR:-/tmp}/ecc-restore-drill.XXXXXX")"
plain="$work_dir/source.dump"
encrypted="$work_dir/source.dump.age"
cleanup() {
  docker compose exec -T db dropdb --if-exists -U ecc "$target_db" >/dev/null 2>&1 || true
  docker compose exec -T db dropdb --if-exists -U ecc "$source_db" >/dev/null 2>&1 || true
  rm -rf "$work_dir"
}
trap cleanup EXIT

recipient="$(age-keygen -y "$identity")"
docker compose exec -T db createdb -U ecc "$source_db"
docker compose exec -T db psql -v ON_ERROR_STOP=1 -U ecc -d "$source_db" \
  -c "CREATE TABLE restore_drill_evidence (id integer PRIMARY KEY, marker text NOT NULL);" \
  -c "INSERT INTO restore_drill_evidence (id, marker) VALUES (1, 'ecc-encrypted-restore-drill-ok');"

docker compose exec -T db pg_dump -Fc -U ecc -d "$source_db" > "$plain"
test -s "$plain"
age --encrypt --recipient "$recipient" --output "$encrypted" "$plain"
test -s "$encrypted"
rm -f "$plain"

# Verify the encrypted archive without persisting decrypted plaintext.
ECC_BACKUP_AGE_IDENTITY="$identity" \
  bash scripts/verify-backup-postgres.sh "$encrypted"

docker compose exec -T db createdb -U ecc "$target_db"
age --decrypt --identity "$identity" "$encrypted" | \
  docker compose exec -T db pg_restore --no-owner --no-acl --exit-on-error \
    --single-transaction -U ecc -d "$target_db"

restored="$(docker compose exec -T db psql -v ON_ERROR_STOP=1 -U ecc -d "$target_db" -Atqc \
  "SELECT marker FROM restore_drill_evidence WHERE id = 1")"
if [[ "$restored" != "ecc-encrypted-restore-drill-ok" ]]; then
  echo "Restored PostgreSQL evidence did not match the source database." >&2
  exit 1
fi

echo "Encrypted PostgreSQL backup/restore drill passed: isolated source and target databases verified."
