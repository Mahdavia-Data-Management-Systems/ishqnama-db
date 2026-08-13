-- 999-obfuscate-explanations.sql
-- Replaces all Explanation values with the Bismillah explanation
-- (Chapter 1, Verse 0, SegmentIndex 0) of the same translation.
-- Included only in the dev Docker build.

BEGIN;

UPDATE "TranslationSegments" ts
SET "Explanation" = source."Explanation"
FROM "TranslationSegments" source
WHERE source."TranslationId" = ts."TranslationId"
  AND source."ChapterNumber" = 1
  AND source."VerseNumber" = 0
  AND source."SegmentIndex" = 0
  AND ts."Explanation" IS NOT NULL;

COMMIT;
