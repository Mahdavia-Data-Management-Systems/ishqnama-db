#!/usr/bin/env bash
# Seeds a temporary database, obfuscates explanations, and dumps the result
# to /dump/ishqnama.sql. Runs at image build time (Dockerfile.dev) so the
# original explanation text never reaches the published dev image.
set -Eeo pipefail

# Reuse the official entrypoint's init functions (same steps as its _main).
source /usr/local/bin/docker-entrypoint.sh

docker_setup_env
docker_create_db_directories
docker_verify_minimum_env
docker_init_database_dir
pg_setup_hba_conf postgres
docker_temp_server_start postgres
docker_setup_db
docker_process_init_files /docker-entrypoint-initdb.d/*

pg_dump --username "$POSTGRES_USER" --dbname "$POSTGRES_DB" \
	--no-owner --no-privileges --file /dump/ishqnama.sql

docker_temp_server_stop
