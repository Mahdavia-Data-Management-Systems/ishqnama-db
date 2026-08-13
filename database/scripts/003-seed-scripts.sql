-- 003-seed-scripts.sql
-- Seed data for Scripts

BEGIN;

INSERT INTO "Scripts" ("ScriptCode", "Name", "NativeName", "IsRTL") VALUES
  ('Latn', 'Latin', NULL, FALSE),
  ('Arab', 'Arabic', 'العربية', TRUE),
  ('Deva', 'Devanagari', 'देवनागरी', FALSE);

COMMIT;
