-- 101-seed-sequences.sql
-- Reset SERIAL sequences after explicit ID inserts

SELECT setval(pg_get_serial_sequence('"Rukus"', 'RukuId'), 556);
SELECT setval(pg_get_serial_sequence('"Translations"', 'TranslationId'), 3);
SELECT setval(pg_get_serial_sequence('"TranslationSegments"', 'TranslationSegmentId'), 22257);
