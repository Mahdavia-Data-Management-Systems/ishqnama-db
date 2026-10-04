# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

ishqnama-db is a PostgreSQL 17 database Docker image for the Mahdavia Data Management System — a Quran text database with multilingual support (English, Urdu, Hindi, Arabic) and multi-script support (Latin, Arabic, Devanagari).

Published to Docker Hub: `noormahdi/ishqnama-db`

## Container Runtime

Use **podman** (not docker) for all container CLI commands.

## Building and Running Locally

```bash
# Build the image
podman build -t ishqnama-db database/

# Run a container (seeds automatically on first start)
podman run --name ishqnama -e POSTGRES_PASSWORD=yourpassword -p 5432:5432 ishqnama-db

# Connect to the running database
psql -h localhost -U postgres -d ishqnama
```

The Dockerfile copies all SQL scripts from `database/scripts/seed/` into `/docker-entrypoint-initdb.d/`. PostgreSQL executes these alphabetically on first container startup, so the numeric prefixes (001-, 002-, etc.) control execution order.

## Repository Structure

- `database/Dockerfile` — PostgreSQL 17 image definition (DB name: `ishqnama`, user: `postgres`)
- `database/Dockerfile.dev` — Multi-stage dev image: seeds and obfuscates at build time, ships only the obfuscated `pg_dump` (no original seed files in any layer)
- `database/scripts/seed/` — 100 SQL files: schema (001), reference data (002-010), translation segments (011-100)
- `database/scripts/obfuscate/` — Dev-only obfuscation SQL plus `build-dev-dump.sh`, which `Dockerfile.dev` runs to seed, obfuscate and dump
- `.github/workflows/dev.yml` — Auto-builds `:dev` tag on every push to main
- `.github/workflows/main.yml` — Manual prod release with auto-incrementing semver patch

## Database Schema

Eight core tables with a hierarchical structure:

- **Languages** / **Scripts** — Reference tables for language codes and writing systems (with RTL flags)
- **Chapters** — 114 Quran chapters with Arabic names, transliteration, revelation type
- **ChapterTranslations** — Translated chapter names (composite PK: ChapterNumber + LanguageCode)
- **Juz** / **Manzils** / **Rukus** — Quran structural divisions
- **Verses** — Individual verses (composite PK: ChapterNumber + VerseNumber)
- **Translations** — Translation metadata (language, script, translator)
- **TranslationSegments** — Verse translations and explanations (check constraint: must have either translation or explanation)

Key design: composite primary keys, CASCADE deletes, extensive indexing on FK and query columns.

## Seed Data Conventions

- Schema must be in `001-schema.sql`
- Seed files follow the pattern: `NNN-seed-<table>-<qualifier>.sql`
- Translation segment files: `NNN-seed-translation-segments-juz-XX-{en|hi|ur}.sql`
- All seed scripts use explicit column lists in INSERT statements
- IDs are auto-generated (serial columns) — do not specify explicit IDs in seed data

## CI/CD

- **Dev build**: Automatic on push to main; builds `database/Dockerfile.dev` (explanations obfuscated at build time), tags as `:dev`. Never add the original seed files to the dev image's final stage — that would leak the real explanations.
- **Prod release**: Manual trigger from GitHub Actions; auto-increments patch version, tags as `:<version>` and `:latest`, creates git tag
- **Duplicate release guard**: Fails if HEAD already has a version tag
- **Major/minor bumps**: Manually push a git tag (e.g., `v0.2.0`), then next release increments from there

## Commit Rules

Do **not** include `Co-Authored-By: Claude` lines in commits. A pre-tool-use hook enforces this and will block the commit.
