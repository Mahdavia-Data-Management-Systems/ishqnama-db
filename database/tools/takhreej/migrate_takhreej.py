#!/usr/bin/env python3
"""One-off migration of the takhreej (tafseer citations) from inline text to tables.

Before: every takhreej in the Urdu seed files is a list of citation lines inside
an <ins> at the end of a <mark> passage in "Explanation":

    <mark>passage <ins>
    heading - reference (note)
    ...
    </ins></mark>

After: the <ins> is the empty anchor <ins data-takhreej="n"></ins> (n is the
1-based position of its <mark> within that one segment's explanation) and the
lines are rows of "TranslationSegmentCitations" pointing at "Books":

    database/scripts/seed/*-ur.sql                                  rewritten
    database/scripts/seed/101-seed-books.sql                        written
    database/scripts/seed/102-seed-translation-segment-citations.sql written

Where the input comes from
    The inline lists are gone once this has run, so the script never reads its
    input from the working tree. It reads the Urdu seed files as they were in
    the last commit that still had the inline lists (SOURCE_REF below, through
    `git show`), which makes every run start from the same text.

    Before it writes a file, the file in the working tree must be either still
    the pre-migration text or already exactly what the script would write.
    Anything else means the file was edited after the migration, and the script
    stops instead of overwriting that work (--force overrides).

The merge table
    books-merge-table.csv, beside this script, is the reviewed list that maps
    each heading as written in the data to one book. It is the only source of
    a book's title, author, death year and kind. A heading that is not in the
    table fails the run; nothing is matched loosely.

Usage (standard library only, Python 3.9+; run from anywhere in the repo)
    python database/tools/takhreej/migrate_takhreej.py                  check only, prints the counts
    python database/tools/takhreej/migrate_takhreej.py --write          write the seed files
    python database/tools/takhreej/migrate_takhreej.py --draft-csv X    also write every row to X for review

The parsing rules are in README.md beside this script.
"""

from __future__ import annotations

import argparse
import csv
import re
import subprocess
import sys
from collections import Counter
from dataclasses import dataclass, field
from pathlib import Path

# The last commit whose Urdu seed files hold the inline citation lists.
SOURCE_REF = "38ab0e2eb6a47e2f0ad506c8f564794832914110"

TOOL_DIR = Path(__file__).resolve().parent
REPO = TOOL_DIR.parents[2]
SEED_DIR = "database/scripts/seed"
MERGE_TABLE = TOOL_DIR / "books-merge-table.csv"
BOOKS_FILE = "101-seed-books.sql"
CITATIONS_FILE = "102-seed-translation-segment-citations.sql"

ZWJ = "‍"
DASH = " — "  # " — ", between heading and reference
NOTE_JOIN = "؛ "  # "؛ "
# "In the numbering of the database used": a remark about the working tool,
# dropped wherever it stands, with or without its guillemets. One line words
# it "قاعدة الحديث".
PHRASE = "في ترقيم (?:القاعدة|قاعدة الحديث) المستعملة"

# Every bracketed tag a heading carries, and what becomes of it: None drops it
# (the book row already says it, or the owner dropped it), text moves to the
# citation's Note. A tag missing from this table fails the run.
HEADING_TAGS: dict[str, str | None] = {
    "مہدوی مصدر": None,  # Books."Kind" = 'mahdavi', from the merge table
    "بندگی میراں؏": None,  # the author, who comes from the merge table
    "المنسوب": None,
    "مصدر المشروع": None,
    "لباب التأويل": None,  # the book's other title
    "مدارك التنزيل": None,
    "فارسی": "فارسی",
    "فارسی متن": "فارسی متن",
    "ط. التركي": "ط. التركي",
    "ت التركي": "ت التركي",
    "طيبة": "طيبة",
    "ط التأصيل": "ط التأصيل",
    "ط. ابن الجوزي": "ط. ابن الجوزي",
    "ط دار التفسير": "ط دار التفسير",
    "ط المصرية": "ط المصرية",
    "ط. الرسالة": "ط. الرسالة",
}

# The one heading that names two books. Each part is (book title in the merge
# table, reference or None to take the line's own). The line's note stays on
# the part marked keeps_note.
SPLIT_HEADINGS = {
    "صحيح مسلم / الأربعون النووية": [
        {"title": "صحيح مسلم", "reference": "ح٨", "keeps_note": False},
        {"title": "الأربعون النووية", "reference": None, "keeps_note": True},
    ],
}

# References that point into a working text file, not the book: dropped.
WORKING_FILE_REFERENCE = re.compile(r"^سطر [٠-٩]+(?:–[٠-٩]+)? من ملف النص$")

ROW_HEAD = re.compile(r"  \((\d+), (\d+), (\d+), (\d+), ")
MARK = re.compile(r"<mark>(.*?)</mark>", re.S)
INS = re.compile(r"<ins>(.*?)</ins>", re.S)
URL = re.compile(r"\s*\((https://[^\s()]*)\)")
PHRASE_RE = re.compile(r"\s*(?:«" + PHRASE + "»|" + PHRASE + ")")


class MigrationError(Exception):
    pass


@dataclass(frozen=True)
class Book:
    title: str
    author: str | None
    year: int | None
    kind: str | None


@dataclass
class Citation:
    translation_id: int
    chapter: int
    verse: int
    segment: int
    ordinal: int
    sort_order: int
    book: Book
    reference: str | None
    note: str | None
    original: str
    flags: list[str] = field(default_factory=list)
    url: str | None = None


# --------------------------------------------------------------------------
# Merge table
# --------------------------------------------------------------------------

def load_merge_table(path: Path) -> tuple[dict[str, list[Book]], list[Book]]:
    """heading as written -> its book(s), and the books in table order."""
    by_heading: dict[str, list[Book]] = {}
    books: list[Book] = []
    with open(path, encoding="utf-8-sig", newline="") as handle:
        for row in csv.DictReader(handle):
            title = row["Book title"].strip()
            author = row["Author"].strip() or None
            year_text = row["Death year (hijri)"].strip()
            book = Book(title, author, int(year_text) if year_text else None, row["Kind"].strip() or None)
            if book not in books:
                same = [b for b in books if (b.title, b.author) == (book.title, book.author)]
                if same:
                    raise MigrationError(f"merge table gives {title!r} two different years or kinds")
                books.append(book)
            heading = normalise(row["Heading as written in the data"])
            if book in by_heading.setdefault(heading, []):
                raise MigrationError(f"merge table lists heading {heading!r} twice for one book")
            by_heading[heading].append(book)
    for heading, found in by_heading.items():
        if len(found) > 1 and heading not in SPLIT_HEADINGS:
            raise MigrationError(f"merge table maps heading {heading!r} to more than one book")
    return by_heading, books


# --------------------------------------------------------------------------
# Reading the seed files
# --------------------------------------------------------------------------

def normalise(line: str) -> str:
    """A citation line as compared with the merge table: no joiner, single spaces."""
    return re.sub(r"\s+", " ", line.replace(ZWJ, "")).strip()


def read_literal(text: str, pos: int) -> tuple[int, int, int]:
    """A SQL value at pos: ('...' or NULL). Returns (inner start, inner end, end)."""
    if text.startswith("NULL", pos):
        return pos, pos, pos + 4
    if text[pos] != "'":
        raise MigrationError(f"expected a string or NULL at offset {pos}")
    i = pos + 1
    while True:
        j = text.index("'", i)
        if text.startswith("''", j):
            i = j + 2
            continue
        return pos + 1, j, j + 1


def segment_rows(text: str, name: str):
    """Yield (translation id, chapter, verse, segment, translation span, explanation span)."""
    pos = 0
    while True:
        start = text.find("VALUES\n", pos)
        if start < 0:
            return
        pos = start + len("VALUES\n")
        while True:
            head = ROW_HEAD.match(text, pos)
            if not head:
                raise MigrationError(f"{name}: no segment row at offset {pos}")
            t_start, t_end, pos = read_literal(text, head.end())
            if not text.startswith(", ", pos):
                raise MigrationError(f"{name}: malformed row at offset {pos}")
            e_start, e_end, pos = read_literal(text, pos + 2)
            yield (*map(int, head.groups()), (t_start, t_end), (e_start, e_end))
            if text.startswith("),\n", pos):
                pos += 3
            elif text.startswith(");", pos):
                pos += 2
                break
            else:
                raise MigrationError(f"{name}: row does not end at offset {pos}")


# --------------------------------------------------------------------------
# Parsing one citation line
# --------------------------------------------------------------------------

def heading_notes(heading: str) -> list[str]:
    """The tags a heading carries in brackets that move to the citation's Note."""
    notes = []
    for group in re.findall(r"\(([^()]*)\)", heading):
        for tag in (part.strip() for part in group.split("،")):
            if tag not in HEADING_TAGS:
                raise MigrationError(f"unknown tag {tag!r} in heading {heading!r}")
            if HEADING_TAGS[tag]:
                notes.append(HEADING_TAGS[tag])
    return notes


def bracket_groups(tail: str) -> list[str] | None:
    """The contents of tail's outer brackets when tail is nothing but brackets, else None."""
    groups, depth, start = [], 0, 0
    for i, ch in enumerate(tail):
        if ch == "(":
            if depth == 0:
                start = i + 1
            depth += 1
        elif ch == ")":
            depth -= 1
            if depth < 0:
                return None
            if depth == 0:
                groups.append(tail[start:i].strip())
        elif depth == 0 and not ch.isspace():
            return None
    return groups if depth == 0 and groups else None


def split_rest(rest: str) -> tuple[str | None, list[str], list[str], str | None]:
    """What follows the heading -> (reference, note parts, flags, url)."""
    flags = []
    addresses = URL.findall(rest)
    if len(addresses) > 1:
        raise MigrationError(f"more than one address in {rest!r}")
    url = addresses[0] if addresses else None
    rest = URL.sub("", rest)
    rest = PHRASE_RE.sub("", rest).strip()
    if "http" in rest or "المستعملة" in rest:
        raise MigrationError(f"an address or the numbering remark survived in {rest!r}")
    cut = 0 if rest.startswith("(") else rest.find(" (")
    if cut < 0:
        reference, tail = rest, ""
    else:
        reference, tail = rest[:cut].strip().rstrip("،").rstrip(), rest[cut:].strip()
    notes: list[str] = []
    if tail:
        groups = bracket_groups(tail)
        if groups is None:
            # Text outside the brackets: unwrapping would garble it, so the
            # whole remainder is kept as written.
            notes = [tail]
            flags.append("note kept as written: text outside the brackets")
        else:
            notes = groups
    if WORKING_FILE_REFERENCE.match(reference):
        reference = ""
        flags.append("reference to the working text file dropped")
    if any("القاعدة" in part for part in [reference, *notes]):
        flags.append("still mentions the working database (القاعدة)")
    if "«" in reference and not tail:
        flags.append("no bracketed note: quotation stays in the reference")
    return reference or None, notes, flags, url


def parse_line(raw: str, by_heading: dict[str, list[Book]]) -> list[tuple[Book, str | None, str | None, list[str], str | None]]:
    """One citation line -> one (book, reference, note, flags, url) per book it names."""
    line = normalise(raw)
    if DASH in line:
        heading, rest = line.split(DASH, 1)
    else:
        # A line without the dash: the merge table lists it whole, and its
        # reference starts after the title's comma.
        heading = line
        if "،" not in line:
            raise MigrationError(f"line has neither a dash nor a comma: {line!r}")
        rest = line.split("،", 1)[1].strip()
    books = by_heading.get(heading)
    if not books:
        raise MigrationError(f"heading is not in the merge table: {heading!r}")
    tags = [] if DASH not in line else heading_notes(heading)
    reference, notes, flags, url = split_rest(rest)
    if DASH not in line:
        flags.append("line had no dash: reference taken after the title")

    def joined(parts: list[str]) -> str | None:
        return NOTE_JOIN.join(parts) or None

    if heading in SPLIT_HEADINGS:
        parts = SPLIT_HEADINGS[heading]
        by_title = {book.title: book for book in books}
        if sorted(by_title) != sorted(part["title"] for part in parts):
            raise MigrationError(f"merge table and SPLIT_HEADINGS disagree on {heading!r}")
        return [
            (
                by_title[part["title"]],
                part["reference"] or reference,
                joined(tags + notes) if part["keeps_note"] else joined(tags),
                flags + ["one line split into two citations"],
                url if part["keeps_note"] else None,
            )
            for part in parts
        ]
    return [(books[0], reference, joined(tags + notes), flags, url)]


# --------------------------------------------------------------------------
# Migrating one file
# --------------------------------------------------------------------------

def migrate_text(text: str, name: str, by_heading, stats: Counter) -> tuple[str, list[Citation]]:
    citations: list[Citation] = []
    out: list[str] = []
    done = 0
    for translation_id, chapter, verse, segment, (t0, t1), (e0, e1) in segment_rows(text, name):
        stats["segments"] += 1
        if re.search(r"<(?:mark|ins)\b", text[t0:t1]):
            raise MigrationError(f"{name} {chapter}:{verse}: takhreej markup in the translation text")
        explanation = text[e0:e1]
        if "<ins" not in explanation and "<mark" not in explanation:
            continue
        marks = list(MARK.finditer(explanation))
        if len(marks) != len(re.findall(r"<mark\b", explanation)) or len(marks) != len(re.findall(r"<ins\b", explanation)):
            raise MigrationError(f"{name} {chapter}:{verse}: marks and ins do not pair up")
        pieces, last = [], 0
        for ordinal, mark in enumerate(marks, 1):
            inner = mark.group(1)
            found = list(INS.finditer(inner))
            if len(found) != 1 or found[0].end() != len(inner) or "<mark" in inner:
                raise MigrationError(f"{name} {chapter}:{verse}: block {ordinal} is not one <ins> at the end of its <mark>")
            ins = found[0]
            stats["anchors"] += 1
            if not inner[: ins.start()].strip():
                stats["marks without passage text"] += 1
            sort_order = 0
            for raw in ins.group(1).replace("''", "'").split("\n"):
                if not raw.strip():
                    continue
                stats["lines"] += 1
                if raw.count(ZWJ) != (1 if raw.endswith(ZWJ) else 0):
                    raise MigrationError(f"{name} {chapter}:{verse}: a zero-width joiner inside a line: {raw!r}")
                for book, reference, note, flags, url in parse_line(raw, by_heading):
                    sort_order += 1
                    citations.append(Citation(translation_id, chapter, verse, segment, ordinal, sort_order,
                                              book, reference, note, normalise(raw), flags, url))
            if sort_order == 0:
                raise MigrationError(f"{name} {chapter}:{verse}: block {ordinal} has no citation lines")
            start = mark.start(1) + ins.start()
            pieces.append(explanation[last:start])
            pieces.append(f'<ins data-takhreej="{ordinal}"></ins>')
            last = mark.start(1) + ins.end()
        pieces.append(explanation[last:])
        out.append(text[done:e0])
        out.append("".join(pieces))
        done = e1
    out.append(text[done:])
    return "".join(out), citations


# --------------------------------------------------------------------------
# Writing SQL
# --------------------------------------------------------------------------

def sql(value) -> str:
    if value is None:
        return "NULL"
    if isinstance(value, int):
        return str(value)
    return "'" + value.replace("'", "''") + "'"


def books_sql(books: list[Book]) -> str:
    rows = ",\n".join(
        f"  ({sql(b.title)}, {sql(b.author)}, {sql(b.year)}, {sql(b.kind)})" for b in books
    )
    return (
        f"-- {BOOKS_FILE}\n"
        "-- Seed data for Books: the books the tafseer's takhreej cites\n"
        "-- First written by database/tools/takhreej/migrate_takhreej.py; edited by hand since\n"
        "\n"
        "BEGIN;\n"
        "\n"
        'INSERT INTO "Books" ("Title", "Author", "AuthorDeathYearHijri", "Kind") VALUES\n'
        f"{rows};\n"
        "\n"
        "COMMIT;\n"
    )


def citations_sql(citations: list[Citation]) -> str:
    rows = ",\n".join(
        "  ("
        + ", ".join(
            sql(v)
            for v in (c.translation_id, c.chapter, c.verse, c.segment, c.ordinal, c.sort_order,
                      c.book.title, c.book.author, c.reference, c.note, c.url)
        )
        + ")"
        for c in citations
    )
    return (
        f"-- {CITATIONS_FILE}\n"
        "-- Seed data for TranslationSegmentCitations: the takhreej of each marked tafseer passage\n"
        "-- First written by database/tools/takhreej/migrate_takhreej.py; edited by hand since\n"
        "--\n"
        "-- A row names its segment by (TranslationId, ChapterNumber, VerseNumber, SegmentIndex)\n"
        "-- and its book by (Title, Author) exactly as in 101-seed-books.sql, because both ids\n"
        "-- are serial. BlockOrdinal is the n of the <ins data-takhreej=\"n\"></ins> anchor in that\n"
        "-- segment's Explanation. The load fails if a row finds no segment or book, or if the\n"
        "-- anchors in the explanations and the blocks here do not match one to one.\n"
        "\n"
        "BEGIN;\n"
        "\n"
        'CREATE TEMPORARY TABLE "CitationSeed" (\n'
        '    "TranslationId" INTEGER NOT NULL,\n'
        '    "ChapterNumber" INTEGER NOT NULL,\n'
        '    "VerseNumber"   INTEGER NOT NULL,\n'
        '    "SegmentIndex"  INTEGER NOT NULL,\n'
        '    "BlockOrdinal"  SMALLINT NOT NULL,\n'
        '    "SortOrder"     SMALLINT NOT NULL,\n'
        '    "BookTitle"     TEXT NOT NULL,\n'
        '    "BookAuthor"    TEXT,\n'
        '    "Reference"     TEXT,\n'
        '    "Note"          TEXT,\n'
        '    "Url"           TEXT\n'
        ") ON COMMIT DROP;\n"
        "\n"
        'INSERT INTO "CitationSeed" ("TranslationId", "ChapterNumber", "VerseNumber", "SegmentIndex", '
        '"BlockOrdinal", "SortOrder", "BookTitle", "BookAuthor", "Reference", "Note", "Url") VALUES\n'
        f"{rows};\n"
        "\n"
        'INSERT INTO "TranslationSegmentCitations" ("TranslationSegmentId", "BlockOrdinal", "SortOrder", '
        '"BookId", "Reference", "Note", "Url")\n'
        'SELECT ts."TranslationSegmentId", s."BlockOrdinal", s."SortOrder", b."BookId", s."Reference", s."Note", s."Url"\n'
        'FROM "CitationSeed" s\n'
        'JOIN "TranslationSegments" ts\n'
        '    ON ts."TranslationId" = s."TranslationId" AND ts."ChapterNumber" = s."ChapterNumber"\n'
        '   AND ts."VerseNumber" = s."VerseNumber" AND ts."SegmentIndex" = s."SegmentIndex"\n'
        'JOIN "Books" b\n'
        '    ON b."Title" = s."BookTitle" AND b."Author" IS NOT DISTINCT FROM s."BookAuthor"\n'
        'ORDER BY s."ChapterNumber", s."VerseNumber", s."SegmentIndex", s."BlockOrdinal", s."SortOrder";\n'
        "\n"
        "DO $$\n"
        "DECLARE\n"
        "    seeded   INTEGER;\n"
        "    loaded   INTEGER;\n"
        "    anchors  INTEGER;\n"
        "    blocks   INTEGER;\n"
        "    stray    TEXT;\n"
        "BEGIN\n"
        '    SELECT count(*) INTO seeded FROM "CitationSeed";\n'
        '    SELECT count(*) INTO loaded FROM "TranslationSegmentCitations";\n'
        "    IF seeded <> loaded THEN\n"
        "        RAISE EXCEPTION 'takhreej: % citation rows seeded but % loaded; a row names a segment or a book "
        "that does not exist, or a book that exists twice', seeded, loaded;\n"
        "    END IF;\n"
        "\n"
        "    -- Every anchor in an explanation has its block of citations, and every block its anchor.\n"
        "    SELECT count(*), min(a.\"ChapterNumber\" || ':' || a.\"VerseNumber\" || ' block ' || a.n)\n"
        "    INTO anchors, stray\n"
        "    FROM (\n"
        '        SELECT ts."TranslationSegmentId", ts."ChapterNumber", ts."VerseNumber", (m.hit)[1]::INTEGER AS n\n'
        '        FROM "TranslationSegments" ts\n'
        "        CROSS JOIN LATERAL regexp_matches(ts.\"Explanation\", '<ins data-takhreej=\"(\\d+)\"></ins>', 'g') AS m(hit)\n"
        "    ) a\n"
        "    WHERE NOT EXISTS (\n"
        '        SELECT 1 FROM "TranslationSegmentCitations" c\n'
        '        WHERE c."TranslationSegmentId" = a."TranslationSegmentId" AND c."BlockOrdinal" = a.n\n'
        "    );\n"
        "    IF anchors > 0 THEN\n"
        "        RAISE EXCEPTION 'takhreej: % anchors have no citations, first at %', anchors, stray;\n"
        "    END IF;\n"
        "\n"
        "    SELECT count(*), min(ts.\"ChapterNumber\" || ':' || ts.\"VerseNumber\" || ' block ' || c.\"BlockOrdinal\")\n"
        "    INTO blocks, stray\n"
        '    FROM (SELECT DISTINCT "TranslationSegmentId", "BlockOrdinal" FROM "TranslationSegmentCitations") c\n'
        '    JOIN "TranslationSegments" ts ON ts."TranslationSegmentId" = c."TranslationSegmentId"\n'
        "    WHERE position('<ins data-takhreej=\"' || c.\"BlockOrdinal\" || '\"></ins>' IN coalesce(ts.\"Explanation\", '')) = 0;\n"
        "    IF blocks > 0 THEN\n"
        "        RAISE EXCEPTION 'takhreej: % citation blocks have no anchor in their explanation, first at %', blocks, stray;\n"
        "    END IF;\n"
        "END $$;\n"
        "\n"
        "COMMIT;\n"
    )


# --------------------------------------------------------------------------
# Main
# --------------------------------------------------------------------------

def git(*args: str) -> bytes:
    return subprocess.run(["git", "-C", str(REPO), *args], check=True, capture_output=True).stdout


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")  # the counts print Arabic and Urdu flags
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--write", action="store_true", help="write the seed files (default: check and count only)")
    parser.add_argument("--force", action="store_true", help="overwrite files edited since the migration")
    parser.add_argument("--source-ref", default=SOURCE_REF, help="commit holding the pre-migration seed files")
    parser.add_argument("--draft-csv", type=Path, help="write every drafted citation row here for review")
    args = parser.parse_args()

    by_heading, table_books = load_merge_table(MERGE_TABLE)
    names = sorted(
        Path(p).name
        for p in git("ls-tree", "--name-only", f"{args.source_ref}:{SEED_DIR}").decode().splitlines()
        if p.endswith("-ur.sql")
    )
    stats: Counter = Counter()
    outputs: dict[str, tuple[bytes, bytes]] = {}
    citations: list[Citation] = []
    for name in names:
        source = git("show", f"{args.source_ref}:{SEED_DIR}/{name}")
        if b"\r" in source:
            raise MigrationError(f"{name}: carriage returns in the source")
        if b"data-takhreej" in source:
            raise MigrationError(f"{name}: {args.source_ref} is already migrated; pass the commit before it")
        text = source.decode("utf-8")
        migrated, found = migrate_text(text, name, by_heading, stats)
        outputs[name] = (source, migrated.encode("utf-8"))
        citations += found
    stats["files"] = len(names)

    used = {c.book for c in citations}
    unused = [b.title for b in table_books if b not in used]
    if unused:
        raise MigrationError(f"merge table books no line cites: {unused}")
    seen = {c.original.split(DASH, 1)[0] for c in citations}
    idle = sorted(set(by_heading) - seen)
    if idle:
        raise MigrationError(f"merge table headings the data does not have: {idle}")
    keys = [(c.chapter, c.verse, c.segment, c.ordinal, c.sort_order) for c in citations]
    if len(set(keys)) != len(keys):
        raise MigrationError("two citations share a segment, block and sort order")
    for c in citations:
        for value in (c.reference, c.note):
            if value and (ZWJ in value or "http" in value or "المستعملة" in value or value != value.strip()):
                raise MigrationError(f"{c.chapter}:{c.verse}: unclean value {value!r}")

    outputs[BOOKS_FILE] = (b"", books_sql(table_books).encode("utf-8"))
    outputs[CITATIONS_FILE] = (b"", citations_sql(citations).encode("utf-8"))

    print(f"source                {args.source_ref}")
    print(f"urdu seed files       {stats['files']}")
    print(f"anchors (marks)       {stats['anchors']}  ({stats['marks without passage text']} without passage text)")
    print(f"citation lines        {stats['lines']}")
    print(f"citation rows         {len(citations)}")
    print(f"blocks with rows      {len({k[:4] for k in keys})}")
    print(f"books                 {len(table_books)}")
    print(f"headings matched      {len(seen)} of {len(by_heading)} in the merge table")
    print(f"rows with no reference {sum(1 for c in citations if c.reference is None)}")
    print(f"rows with a note      {sum(1 for c in citations if c.note)}")
    print(f"rows with an address  {sum(1 for c in citations if c.url)}")
    for flag, count in sorted(Counter(f for c in citations for f in c.flags).items()):
        print(f"flag: {flag}: {count}")

    if args.draft_csv:
        with open(args.draft_csv, "w", encoding="utf-8-sig", newline="") as handle:
            writer = csv.writer(handle)
            writer.writerow(["Chapter", "Verse", "Segment", "Block ordinal", "Sort order", "Book title", "Author",
                             "Death year (hijri)", "Reference", "Note", "Url", "Original line", "Review flag"])
            for c in citations:
                writer.writerow([c.chapter, c.verse, c.segment, c.ordinal, c.sort_order, c.book.title,
                                 c.book.author or "", c.book.year or "", c.reference or "", c.note or "", c.url or "",
                                 c.original, "; ".join(c.flags)])
        print(f"draft rows written to {args.draft_csv}")

    if not args.write:
        print("check only; pass --write to write the seed files")
        return 0

    seed = REPO / SEED_DIR
    blocked = []
    for name, (source, migrated) in outputs.items():
        path = seed / name
        current = path.read_bytes() if path.exists() else b""
        if current not in (source, migrated):
            blocked.append(name)
    if blocked and not args.force:
        raise MigrationError(
            "edited since the migration, not overwritten (--force to overwrite): " + ", ".join(blocked)
        )
    written = 0
    for name, (_, migrated) in outputs.items():
        path = seed / name
        if not path.exists() or path.read_bytes() != migrated:
            path.write_bytes(migrated)  # bytes, so line endings stay LF
            written += 1
    print(f"wrote {written} files, {len(outputs) - written} already up to date")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except MigrationError as error:
        print(f"migration stopped: {error}", file=sys.stderr)
        sys.exit(1)
