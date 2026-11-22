-- 001-schema.sql
-- PostgreSQL schema for Ishqnama Quran database
-- Derived from EF Core entity configurations

BEGIN;

-- Languages
CREATE TABLE "Languages" (
    "LanguageCode"  TEXT NOT NULL,
    "Name"          TEXT NOT NULL,
    "NativeName"    TEXT,
    "IsRTL"         BOOLEAN NOT NULL DEFAULT FALSE,
    CONSTRAINT "PK_Languages" PRIMARY KEY ("LanguageCode")
);

-- Scripts
CREATE TABLE "Scripts" (
    "ScriptCode"    TEXT NOT NULL,
    "Name"          TEXT NOT NULL,
    "NativeName"    TEXT,
    "IsRTL"         BOOLEAN NOT NULL DEFAULT FALSE,
    CONSTRAINT "PK_Scripts" PRIMARY KEY ("ScriptCode")
);

-- Chapters
CREATE TABLE "Chapters" (
    "ChapterNumber"     INTEGER NOT NULL,
    "ArabicName"        TEXT NOT NULL,
    "TransliteratedName" TEXT NOT NULL,
    "RevelationType"    TEXT NOT NULL,
    "VerseCount"        INTEGER NOT NULL,
    "RevelationOrder"   INTEGER,
    CONSTRAINT "PK_Chapters" PRIMARY KEY ("ChapterNumber")
);

-- ChapterTranslations
CREATE TABLE "ChapterTranslations" (
    "ChapterNumber"  INTEGER NOT NULL,
    "LanguageCode"   TEXT NOT NULL,
    "TranslatedName" TEXT NOT NULL,
    CONSTRAINT "PK_ChapterTranslations" PRIMARY KEY ("ChapterNumber", "LanguageCode"),
    CONSTRAINT "FK_ChapterTranslations_Chapters" FOREIGN KEY ("ChapterNumber")
        REFERENCES "Chapters" ("ChapterNumber") ON DELETE CASCADE,
    CONSTRAINT "FK_ChapterTranslations_Languages" FOREIGN KEY ("LanguageCode")
        REFERENCES "Languages" ("LanguageCode") ON DELETE CASCADE
);

CREATE INDEX "IX_ChapterTranslations_Language" ON "ChapterTranslations" ("LanguageCode");

-- Juz
CREATE TABLE "Juz" (
    "JuzNumber"          INTEGER NOT NULL,
    "ArabicName"         TEXT NOT NULL,
    "TransliteratedName" TEXT NOT NULL,
    CONSTRAINT "PK_Juz" PRIMARY KEY ("JuzNumber")
);

-- Manzils
CREATE TABLE "Manzils" (
    "ManzilNumber"       INTEGER NOT NULL,
    "ArabicName"         TEXT NOT NULL,
    "TransliteratedName" TEXT NOT NULL,
    CONSTRAINT "PK_Manzils" PRIMARY KEY ("ManzilNumber")
);

-- Rukus
CREATE TABLE "Rukus" (
    "RukuId"         SERIAL NOT NULL,
    "ChapterNumber"  INTEGER NOT NULL,
    "JuzNumber"      INTEGER NOT NULL,
    "RankInChapter"  INTEGER NOT NULL,
    "RankInJuz"      INTEGER NOT NULL,
    "VerseCount"     INTEGER NOT NULL,
    CONSTRAINT "PK_Rukus" PRIMARY KEY ("RukuId"),
    CONSTRAINT "FK_Rukus_Chapters" FOREIGN KEY ("ChapterNumber")
        REFERENCES "Chapters" ("ChapterNumber") ON DELETE CASCADE,
    CONSTRAINT "FK_Rukus_Juz" FOREIGN KEY ("JuzNumber")
        REFERENCES "Juz" ("JuzNumber") ON DELETE CASCADE
);

CREATE UNIQUE INDEX "IX_Rukus_ChapterNumber_RankInChapter" ON "Rukus" ("ChapterNumber", "RankInChapter");
CREATE INDEX "IX_Rukus_ChapterNumber" ON "Rukus" ("ChapterNumber");
CREATE INDEX "IX_Rukus_JuzNumber" ON "Rukus" ("JuzNumber");

-- Verses
CREATE TABLE "Verses" (
    "ChapterNumber"  INTEGER NOT NULL,
    "VerseNumber"    INTEGER NOT NULL,
    "ArabicText"     TEXT NOT NULL,
    "JuzNumber"      INTEGER NOT NULL,
    "RukuId"         INTEGER NOT NULL,
    "ManzilNumber"   INTEGER NOT NULL,
    "HasSajdah"      BOOLEAN NOT NULL DEFAULT FALSE,
    CONSTRAINT "PK_Verses" PRIMARY KEY ("ChapterNumber", "VerseNumber"),
    CONSTRAINT "FK_Verses_Chapters" FOREIGN KEY ("ChapterNumber")
        REFERENCES "Chapters" ("ChapterNumber") ON DELETE CASCADE,
    CONSTRAINT "FK_Verses_Juz" FOREIGN KEY ("JuzNumber")
        REFERENCES "Juz" ("JuzNumber") ON DELETE CASCADE,
    CONSTRAINT "FK_Verses_Rukus" FOREIGN KEY ("RukuId")
        REFERENCES "Rukus" ("RukuId") ON DELETE CASCADE,
    CONSTRAINT "FK_Verses_Manzils" FOREIGN KEY ("ManzilNumber")
        REFERENCES "Manzils" ("ManzilNumber") ON DELETE CASCADE
);

CREATE INDEX "IX_Verses_JuzNumber" ON "Verses" ("JuzNumber");
CREATE INDEX "IX_Verses_RukuId" ON "Verses" ("RukuId");
CREATE INDEX "IX_Verses_ManzilNumber" ON "Verses" ("ManzilNumber");

-- Translations
CREATE TABLE "Translations" (
    "TranslationId"       SERIAL NOT NULL,
    "LanguageCode"        TEXT NOT NULL,
    "ScriptCode"          TEXT NOT NULL,
    "BookName"            TEXT NOT NULL,
    "Translator"          TEXT NOT NULL,
    "Description"         TEXT,
    "BookNameInScript"    TEXT,
    "TranslatorInScript"  TEXT,
    "DescriptionInScript" TEXT,
    CONSTRAINT "PK_Translations" PRIMARY KEY ("TranslationId"),
    CONSTRAINT "FK_Translations_Languages" FOREIGN KEY ("LanguageCode")
        REFERENCES "Languages" ("LanguageCode") ON DELETE CASCADE,
    CONSTRAINT "FK_Translations_Scripts" FOREIGN KEY ("ScriptCode")
        REFERENCES "Scripts" ("ScriptCode") ON DELETE CASCADE
);

CREATE UNIQUE INDEX "IX_Translations_Language_Script_Book"
    ON "Translations" ("LanguageCode", "ScriptCode", "BookName");

-- TranslationSegments
CREATE TABLE "TranslationSegments" (
    "TranslationSegmentId" SERIAL NOT NULL,
    "TranslationId"        INTEGER NOT NULL,
    "ChapterNumber"        INTEGER NOT NULL,
    "VerseNumber"          INTEGER NOT NULL,
    "SegmentIndex"         INTEGER NOT NULL DEFAULT 0,
    "TranslationText"      TEXT,
    "Explanation"          TEXT,
    CONSTRAINT "PK_TranslationSegments" PRIMARY KEY ("TranslationSegmentId"),
    CONSTRAINT "CK_TranslationSegments_HasContent"
        CHECK ("TranslationText" IS NOT NULL OR "Explanation" IS NOT NULL),
    CONSTRAINT "FK_TranslationSegments_Translations" FOREIGN KEY ("TranslationId")
        REFERENCES "Translations" ("TranslationId") ON DELETE CASCADE,
    CONSTRAINT "FK_TranslationSegments_Verses" FOREIGN KEY ("ChapterNumber", "VerseNumber")
        REFERENCES "Verses" ("ChapterNumber", "VerseNumber") ON DELETE CASCADE
);

CREATE UNIQUE INDEX "IX_TranslationSegments_Unique"
    ON "TranslationSegments" ("TranslationId", "ChapterNumber", "VerseNumber", "SegmentIndex");
CREATE INDEX "IX_TranslationSegments_Verse"
    ON "TranslationSegments" ("ChapterNumber", "VerseNumber");

-- Books (the books the tafseer's takhreej cites)
CREATE TABLE "Books" (
    "BookId"               SERIAL NOT NULL,
    "Title"                TEXT NOT NULL,
    "Author"               TEXT,       -- NULL when the book is known by its title alone
    "AuthorDeathYearHijri" SMALLINT,   -- 310; shown as ٣١٠ه
    "Kind"                 TEXT,       -- optional grouping, e.g. 'mahdavi'
    CONSTRAINT "PK_Books" PRIMARY KEY ("BookId"),
    CONSTRAINT "UQ_Books_Title_Author" UNIQUE ("Title", "Author")
);

-- TranslationSegmentCitations (takhreej: one row per book cited for a marked passage)
-- "BlockOrdinal" is the n of the <ins data-takhreej="n"></ins> anchor in the segment's Explanation
CREATE TABLE "TranslationSegmentCitations" (
    "CitationId"           SERIAL NOT NULL,
    "TranslationSegmentId" INTEGER NOT NULL,
    "BlockOrdinal"         SMALLINT NOT NULL,
    "SortOrder"            SMALLINT NOT NULL,   -- order within the block
    "BookId"               INTEGER NOT NULL,
    "Reference"            TEXT,       -- as printed: 'ج ٢ ص ٢٧٣', 'رقم ٦٩٣٠'
    "Note"                 TEXT,       -- the remark or quoted passage after the reference
    "Url"                  TEXT,       -- absolute https:// address of this reference, when one exists
    CONSTRAINT "PK_TranslationSegmentCitations" PRIMARY KEY ("CitationId"),
    CONSTRAINT "UQ_TranslationSegmentCitations_Segment_Block_Sort"
        UNIQUE ("TranslationSegmentId", "BlockOrdinal", "SortOrder"),
    CONSTRAINT "FK_TranslationSegmentCitations_TranslationSegments" FOREIGN KEY ("TranslationSegmentId")
        REFERENCES "TranslationSegments" ("TranslationSegmentId") ON DELETE CASCADE,
    CONSTRAINT "FK_TranslationSegmentCitations_Books" FOREIGN KEY ("BookId")
        REFERENCES "Books" ("BookId")
);

CREATE INDEX "IX_TranslationSegmentCitations_TranslationSegmentId"
    ON "TranslationSegmentCitations" ("TranslationSegmentId");
CREATE INDEX "IX_TranslationSegmentCitations_BookId"
    ON "TranslationSegmentCitations" ("BookId");

COMMIT;
