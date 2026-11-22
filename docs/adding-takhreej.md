# Adding takhreej

Takhreej is the list of books that mention or support a passage of the tafseer. This guide covers adding it by hand: marking the passage, adding a book, and adding the citation rows.

All of it is done by editing three kinds of seed file in `database/scripts/seed/`. Do not use anything in `database/tools/takhreej/`: that script did the one-off move of the old inline lists into the tables and is kept only as a record. Running it with `--force` would overwrite hand edits.

## How the pieces fit

| Piece | File | What it holds |
|---|---|---|
| The marked passage | the segment's `Explanation` in an Urdu segment file (`*-ur.sql`) | `<mark>passage<ins data-takhreej="n"></ins></mark>` |
| The book | `101-seed-books.sql` | one row per book: title, author, death year, kind |
| The citation | `102-seed-translation-segment-citations.sql` | one row per book cited for one marked passage |

The number `n` in the text and the `BlockOrdinal` of the citation rows are what join a passage to its books.

On the site, a marked passage gets a light wash and a book icon at its end. Tapping the icon lists the passage's books in the order of their `SortOrder`.

## Step 1: mark the passage

Find the segment's row in its juz file (for example `016-seed-translation-segments-juz-02-ur.sql`). A row is:

```
(TranslationId, ChapterNumber, VerseNumber, SegmentIndex, 'TranslationText', 'Explanation')
```

In the `Explanation`, wrap the passage and put the empty anchor last inside it:

```html
…prose <mark>the passage the books are cited for<ins data-takhreej="1"></ins></mark> more prose…
```

Rules:

- `<mark>` wraps exactly the passage, has no attributes, and is never inside another `<mark>`.
- There is exactly one `<ins data-takhreej="n"></ins>` per `<mark>`. It is empty, it is the last thing inside the mark, and it never appears outside one.
- `n` numbers the marks of that one segment from 1, in the order they appear in the text. Every segment starts again at 1.
- A mark may hold only its anchor and no text, when the books belong to a point in the text and not to a passage (as at 4:23 and 38:34). The site then shows the icon alone.
- Never put takhreej markup in `TranslationText`.

**If the new mark comes before existing marks in the same segment**, renumber the anchors after it, and change the `BlockOrdinal` of their rows in file 102 to match.

Keep the file as it is otherwise: UTF-8, LF line endings, and a single quote inside the text written twice (`''`).

## Step 2: add the book, if it is new

Search `101-seed-books.sql` for the book first. If it is there, note its title and author exactly as written; you will copy them in step 3.

If it is not, add a row:

```sql
  ('الجامع لأحكام القرآن', 'القرطبي', 671, NULL),
```

| Column | What to write |
|---|---|
| `Title` | The book's formal title (`الجامع لأحكام القرآن`, not `تفسير القرطبي`). No edition or language tags. |
| `Author` | The author as readers know him (`القرطبي`). `NULL` for a book known by its title alone (`مسند أحمد`, `انصاف نامہ`). |
| `AuthorDeathYearHijri` | The death year as a plain number (`671`). The site prints it as `٦٧١ه`. `NULL` when unknown. |
| `Kind` | `'mahdavi'` for a Mahdavi source, otherwise `NULL`. |

Rules:

- One row per book. Two spellings of one book are one row.
- Author and year belong to the book, so they are written here once and never in a citation.
- A Mahdavi source has `Kind` `'mahdavi'`, no year, and its author with honorifics, for example `'حضرت بندگی میاں عبدالرشیدؓ'`.
- Title and author together must be unique.
- The last row of the list ends with `;` and every other row with `,`.

## Step 3: add the citation rows

In `102-seed-translation-segment-citations.sql`, add one row per book to the list of rows:

```sql
  (2, 2, 146, 0, 1, 1, 'معالم التنزيل', 'البغوي', '١/١٦٤', NULL, NULL),
```

The columns, in order:

| Column | What to write |
|---|---|
| `TranslationId` | The segment's translation. Urdu is `2`. |
| `ChapterNumber`, `VerseNumber`, `SegmentIndex` | Copied from the segment's row in step 1. |
| `BlockOrdinal` | The anchor's `n`. |
| `SortOrder` | The book's place in this passage's list, from 1. |
| `BookTitle`, `BookAuthor` | Exactly as in file 101, character for character. `NULL` for the author when the book has none. |
| `Reference` | Where in the book, as printed: `ج ٢ ص ٢٧٣`, `٤/١١٠`, `رقم ٦٩٣٠`, `نقل ١٩٦`. `NULL` when there is none. |
| `Note` | A remark or quoted passage that goes with the reference: a narrator, an edition (`ط. التركي`), a quotation. Written without outer brackets; several remarks are joined with `؛ `, the edition first. `NULL` when there is none. |
| `Url` | The address of this reference on the internet, when one exists. It must be a full address starting with `https://`; the site ignores anything else. `NULL` when there is none. |

Rules:

- A passage with three books has three rows with the same `BlockOrdinal` and `SortOrder` 1, 2, 3.
- Segment, `BlockOrdinal` and `SortOrder` together must be unique.
- No ids are written. The file finds the segment by its four numbers and the book by its title and author when it loads.
- Rows may go anywhere in the list. Keeping a verse's rows together, in verse order, makes them easier to find later.
- A single quote inside a value is written twice (`''`).
- No address, and no author or year, goes in `Reference` or `Note`.

When the reference has an address, the site shows the reference as a link that opens in a new tab. When there is an address but no reference, the book's title is the link.

## Step 4: check it loads

Build and start the database:

```bash
podman build -t ishqnama-db database/
podman run --rm --name ishqnama -e POSTGRES_PASSWORD=yourpassword -p 5432:5432 ishqnama-db
```

File 102 ends with checks that stop the load with a message when something does not line up:

| Message | Cause |
|---|---|
| `N citation rows seeded but M loaded` | A row names a segment that does not exist, or a book whose title or author is not spelled as in file 101, or a book that is in file 101 twice. |
| `N anchors have no citations, first at c:v block n` | A mark was added in the text without rows, or its `BlockOrdinal` is wrong. |
| `N citation blocks have no anchor in their explanation, first at c:v block n` | Rows were added without the mark, or the anchor's number is wrong. |

When the container reports that the database is ready to accept connections with no error above it, the data is consistent. To look at one verse's takhreej:

```sql
SELECT c."BlockOrdinal", c."SortOrder", b."Title", b."Author", c."Reference", c."Note", c."Url"
FROM "TranslationSegmentCitations" c
JOIN "Books" b USING ("BookId")
JOIN "TranslationSegments" ts USING ("TranslationSegmentId")
WHERE ts."ChapterNumber" = 2 AND ts."VerseNumber" = 146
ORDER BY ts."SegmentIndex", c."BlockOrdinal", c."SortOrder";
```

To see it on the site, run the web repo against this copy of the database (in `ishqnama-web/backend`):

```bash
docker compose -f docker-compose.yml -f docker-compose.local-db.yml up -d
```

Takhreej only shows for signed-in readers, like the tafseer itself.

## Other changes

- **Removing a citation:** delete its row from file 102 and close the gap in `SortOrder`. If it was the passage's only book, also remove the `<mark>` and its anchor from the text and renumber the anchors after it, with their rows.
- **Correcting a book's title or author:** change it in file 101 and in every row of file 102 that names it, since the rows find the book by those two values.
- **Moving a mark:** the anchor numbers follow text order, so renumber the segment's anchors and their rows if the order changes.

## Worked example

Adding one passage with two books to the first segment of 2:255, which has no takhreej yet.

1. In the segment's `Explanation`:

   ```html
   …<mark>the passage<ins data-takhreej="1"></ins></mark>…
   ```

2. Both books are already in file 101 as `('معالم التنزيل', 'البغوي', 516, NULL)` and `('صحيح مسلم', 'مسلم', 261, NULL)`, so nothing is added there.

3. In file 102:

   ```sql
     (2, 2, 255, 0, 1, 1, 'معالم التنزيل', 'البغوي', '١/٣١٠', NULL, NULL),
     (2, 2, 255, 0, 1, 2, 'صحيح مسلم', 'مسلم', 'رقم ٨١٠', 'عن أبي بن كعب', 'https://example.org/muslim/810'),
   ```

4. Build the image and confirm it loads without one of the three messages.

The references and the address in this example are made up to show the shape of a row.
