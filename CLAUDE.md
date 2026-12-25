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
- `database/scripts/seed/` — 132 SQL files: schema (001), reference data (002-010), Urdu translation segments (011-100), takhreej books and citations (101-102), English translation segments (103-132)
- `database/scripts/obfuscate/` — Dev-only obfuscation SQL plus `build-dev-dump.sh`, which `Dockerfile.dev` runs to seed, obfuscate and dump
- `database/tools/takhreej/` — The one-off script, with its reviewed merge table, that drafted files 101 and 102 (already run; not part of any image)
- `.github/workflows/dev.yml` — Auto-builds `:dev` tag on every push to main
- `.github/workflows/main.yml` — Manual prod release with auto-incrementing semver patch

## Database Schema

Ten tables with a hierarchical structure:

- **Languages** / **Scripts** — Reference tables for language codes and writing systems (with RTL flags)
- **Chapters** — 114 Quran chapters with Arabic names, transliteration, revelation type
- **ChapterTranslations** — Translated chapter names (composite PK: ChapterNumber + LanguageCode)
- **Juz** / **Manzils** / **Rukus** — Quran structural divisions
- **Verses** — Individual verses (composite PK: ChapterNumber + VerseNumber)
- **Translations** — Translation metadata (language, script, translator)
- **TranslationSegments** — Verse translations and explanations (check constraint: must have either translation or explanation)
- **Books** — The books the tafseer cites: title, author, the author's death year (hijri, a number) and an optional kind (`mahdavi`); unique on title + author
- **TranslationSegmentCitations** — Takhreej: one row per book cited for a marked passage of an explanation (segment, block ordinal, sort order, book, reference, note, url)

Key design: composite primary keys, CASCADE deletes, extensive indexing on FK and query columns.

## Seed Data Conventions

- Schema must be in `001-schema.sql`
- Seed files follow the pattern: `NNN-seed-<table>-<qualifier>.sql`
- Translation segment files: `NNN-seed-translation-segments-juz-XX-{en|hi|ur}.sql` hold the Urdu book in Roman, Devanagari and Arabic script (translation ids 1, 3, 2); `-english.sql` files hold the English rendering (id 4)
- The English uses `<sup>SLM</sup>`, `<sup>AS</sup>`, `<sup>RZ</sup>` and `<sup>RA</sup>` for honorifics, in `TranslationText` as well as `Explanation`, and carries no takhreej
- All seed scripts use explicit column lists in INSERT statements
- IDs are auto-generated (serial columns) — do not specify explicit IDs in seed data
- Seed files are LF. Never re-normalise or reflow the Urdu, Arabic or Persian text

## Takhreej (citations in the tafseer)

Takhreej is the list of books that mention or support a passage of the Urdu tafseer. The passage is marked in the text; the books are rows in two tables.

**In `Explanation`** (Urdu segment files, `*-ur.sql`):

```html
…prose <mark>the passage the books are cited for<ins data-takhreej="1"></ins></mark> more prose…
```

- `<mark>` wraps exactly the passage. It has no attributes and is never nested in another `<mark>`.
- `<ins data-takhreej="n"></ins>` is empty and is the last thing inside its `<mark>`: exactly one per `<mark>`, and never outside one.
- `n` numbers the marks of that one segment's explanation from 1, in text order. Every segment starts again at 1.
- A `<mark>` may hold only its `<ins>` and no passage text (4:23, 38:34): the books then belong to the point in the text, not to a passage.
- No citation text goes inside the `<ins>`.

**In the tables:**

- `Books` (`101-seed-books.sql`): one row per book under its formal title (`الجامع لأحكام القرآن`, not `تفسير القرطبي`). Author and death year belong to the book, so they are written once here. `Author` is NULL for a book known by its title alone (`مسند أحمد`, `انصاف نامہ`); Mahdavi sources have `Kind` `mahdavi`, no year, and their author with honorifics.
- `TranslationSegmentCitations` (`102-seed-translation-segment-citations.sql`): one row per book cited in a block. `BlockOrdinal` is the anchor's `n`, `SortOrder` the order within the block (from 1). `Reference` is the locator as printed (`ج ٢ ص ٢٧٣`, `رقم ٦٩٣٠`), `Note` the remark or quoted passage after it (several remarks joined with `؛ `, an edition such as `ط. التركي` first), `Url` an absolute `https://` address of that reference (94 rows carry the `search.hadith-mcp.org` address their line had; NULL for the rest). Any of the three may be NULL.

**Order:** 001 creates both tables; 011–100 load the segments; 101 loads the books; 102 loads the citations, which need both. The `:dev` build runs `999-obfuscate-explanations.sql` after them: it replaces every explanation, so the anchors are gone from the `:dev` image while the citation rows remain. That is expected.

Because the ids are serial, 102 names each row's segment by `(TranslationId, ChapterNumber, VerseNumber, SegmentIndex)` and its book by `(Title, Author)`, spelled exactly as in 101, and resolves them when it loads. It ends with checks that stop the load (and so the image build's seeding) when a row finds no segment or book, when an anchor has no citations, or when a block of citations has no anchor.

**Adding a citation by hand** (the full guide is `docs/adding-takhreej.md`; takhreej is added by hand only, never with `database/tools/takhreej/`, which was the one-off migration)**:**

1. In the segment's `Explanation`, wrap the passage in `<mark>…</mark>` and put `<ins data-takhreej="n"></ins>` last inside it. If the new mark comes before others in the same segment, renumber the anchors after it and the `BlockOrdinal` of their rows in 102.
2. If the book is new, add a row to `101-seed-books.sql`.
3. Add a row per book to the `VALUES` list in `102-seed-translation-segment-citations.sql`, e.g. the third book of the first block of 33:37, segment 0, of the Urdu translation (id 2):

   ```sql
   (2, 33, 37, 0, 1, 3, 'جامع البيان', 'ابن جرير الطبري', '١٩/١١٦', 'ط التركي', NULL),
   ```

   Columns: translation, chapter, verse, segment, block ordinal, sort order, book title, book author (`NULL` when the book has none), reference, note, url.
4. To add a book to an existing block, add its row with the next `SortOrder`; nothing changes in the text.
5. Build the image and start a container: the checks at the end of 102 fail the seeding if the text and the rows disagree.

## CI/CD

- **Dev build**: Automatic on push to main; builds `database/Dockerfile.dev` (explanations obfuscated at build time), tags as `:dev`. Never add the original seed files to the dev image's final stage — that would leak the real explanations.
- **Prod release**: Manual trigger from GitHub Actions; auto-increments patch version, tags as `:<version>` and `:latest`, creates git tag
- **Duplicate release guard**: Fails if HEAD already has a version tag
- **Major/minor bumps**: Manually push a git tag (e.g., `v0.2.0`), then next release increments from there

## Commit Rules

Do **not** include `Co-Authored-By: Claude` lines in commits. A pre-tool-use hook enforces this and will block the commit.
