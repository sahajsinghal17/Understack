#!/bin/sh
set -eu

# Run from any directory, without exposing the database password in host arguments.
cd "$(dirname "$0")/.."
compose() {
    docker compose --env-file infra/.env -f infra/compose.yaml "$@"
}

printf '\n--- PostgreSQL and pgvector ---\n'
compose exec -T postgres sh -ec '
    PGPASSWORD="$POSTGRES_PASSWORD" psql \
        -h 127.0.0.1 -U "$POSTGRES_USER" -d "$POSTGRES_DB" \
        -v ON_ERROR_STOP=1 -P pager=off
' <<'SQL'
SELECT current_database() AS database, current_user AS database_user, version();
SELECT extversion AS pgvector_version FROM pg_extension WHERE extname = 'vector';
DO $$
BEGIN
    IF ('[1,0,0]'::vector <=> '[1,0,0]'::vector) <> 0
        OR abs(('[1,0,0]'::vector <=> '[0,1,0]'::vector) - 1) > 0.000001 THEN
        RAISE EXCEPTION 'pgvector cosine distance smoke check failed';
    END IF;
END;
$$;
SELECT '[1,0,0]'::vector <=> '[0,1,0]'::vector AS orthogonal_cosine_distance;
SQL

printf '\n--- Redis ---\n'
# A unique short-lived key avoids overwriting existing queue data.
key="understack:infra-smoke:$(python3 -c 'import uuid; print(uuid.uuid4().hex)')"
redis() {
    compose exec -T redis redis-cli --raw "$@"
}
cleanup() {
    redis DEL "$key" >/dev/null 2>&1 || true
}
trap cleanup 0
test "$(redis PING)" = "PONG"
test "$(redis SET "$key" verified EX 60)" = "OK"
test "$(redis GET "$key")" = "verified"
test "$(redis CONFIG GET appendonly | tail -n 1)" = "yes"
test "$(redis CONFIG GET maxmemory-policy | tail -n 1)" = "noeviction"
redis INFO server | grep '^redis_version:'
printf 'Redis PING, SET/GET, AOF and no-eviction checks passed.\n'
printf '\nInfrastructure smoke checks passed.\n'
