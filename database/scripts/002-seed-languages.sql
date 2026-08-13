-- 002-seed-languages.sql
-- Seed data for Languages

BEGIN;

INSERT INTO "Languages" ("LanguageCode", "Name", "NativeName", "IsRTL") VALUES
  ('en', 'English', NULL, FALSE),
  ('ur', 'Urdu', 'اردو', TRUE),
  ('hi', 'Hindi', 'हिन्दी', FALSE),
  ('ar', 'Arabic', 'العربية', TRUE);

COMMIT;
