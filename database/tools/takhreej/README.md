# Takhreej migration

**Not for new takhreej.** New passages, books and citations are added by hand, following `docs/adding-takhreej.md`. Do not run this script again: the seed files have been edited by hand since, and `--force` would overwrite those edits.

A one-off: it moved the takhreej (the books cited for a tafseer passage) out of the Urdu explanations and into the `Books` and `TranslationSegmentCitations` tables. It has been run; the folder is kept as the record of how the rows in `101-seed-books.sql` and `102-seed-translation-segment-citations.sql` were drafted. Nothing here is copied into the Docker images.

- `migrate_takhreej.py`: the script (Python 3.9+, standard library only).
- `books-merge-table.csv`: the owner's reviewed table mapping each of the 128 headings as written in the data to one of 65 books (UTF-8 with BOM). It is the only source of a book's title, author, death year and kind.

## Running it

```bash
python database/tools/takhreej/migrate_takhreej.py                   # check only: parses everything, prints the counts
python database/tools/takhreej/migrate_takhreej.py --write           # writes the 30 Urdu seed files, 101 and 102
python database/tools/takhreej/migrate_takhreej.py --draft-csv X.csv # also writes every drafted row, with its original line, for review
```

The script never reads its input from the working tree, because after it has run the inline lists are gone. It reads the Urdu seed files from the last commit that still had them (`SOURCE_REF` in the script, `38ab0e2`, through `git show`; `--source-ref` overrides it), so every run starts from the same text and gives the same result.

Before writing, each file in the working tree must be either the pre-migration text or exactly what the script would write. A file edited since (a corrected citation, a new anchor) stops the run and nothing is written, so hand work is never overwritten; `--force` overrides that. From now on, edit the seed files by hand (see `CLAUDE.md`, **Takhreej**), not through this script.

The run fails, writing nothing, on: a heading missing from the merge table, a book or heading in the table that no line uses, an unknown bracketed tag in a heading, a `<mark>` without exactly one `<ins>` as its last child, a block without lines, or a web address or the numbering remark surviving in a row.

## Rules

Each `<ins>` holds one citation per line, `heading — reference (note) (note)…`. Its block ordinal is the 1-based position of its `<mark>` within that one segment's `Explanation`.

1. The zero-width joiner ending each line is removed.
2. The line is split at the first ` — ` into heading and rest; later dashes belong to the rest. The one line without a dash (38:70, `مشكاة المصابيح، رقم ٦٧٥ …`) is listed whole in the merge table and its rest starts after the title's comma.
3. The heading is looked up, exactly as written, in the merge table. Author and year come from the table, never from the line.
4. Bracketed tags in the heading (`HEADING_TAGS` in the script): `مہدوی مصدر` is dropped (the book's `Kind` is `mahdavi`), as are `المنسوب`, `مصدر المشروع`, an author's name and a second title; a language tag (`فارسی`) and an edition tag (`ط. التركي`, `طيبة`, `ط التأصيل` …) go to the front of that citation's `Note`.
5. From the rest, a bracketed `(https://…)` address moves to the row's `Url` (94 rows, all `search.hadith-mcp.org`; a line with two addresses stops the run), and the remark `في ترقيم القاعدة المستعملة` is dropped in each of its forms (with guillemets, without, and once as `قاعدة الحديث`). The hadith number it followed stays where it was. `Url` is NULL for every other row.
6. `Reference` is the rest up to the first ` (`. `Note` is what follows: when that is nothing but bracketed remarks, their outer brackets are removed and the remarks joined with `؛ `; when there is text outside the brackets, it is kept exactly as written, brackets included, so nothing is garbled (22 rows, flagged in the draft CSV).
7. A reference of the form `سطر N من ملف النص` (a line of a working text file; انصاف نامہ) is dropped: `Reference` is NULL and the quoted saying stays in `Note`.
8. The line headed `صحيح مسلم / الأربعون النووية` (16:90) becomes two rows in the same block: `صحيح مسلم` with reference `ح٨`, then `الأربعون النووية` with the line's own reference and note.
9. The two lines headed `حاشیہ ٧٩٨` go under نقلیات through the merge table; their references (`نقل ١٩٦`, `نقل ٢٥٦`) are the line's own.
10. Quoted passages («…») stay in `Note` as they are. No text is re-normalised.

Outside the `<ins>` elements the seed files are unchanged byte for byte, and stay LF.
