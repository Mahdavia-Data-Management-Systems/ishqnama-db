-- 007-seed-manzils.sql
-- Seed data for Manzils

BEGIN;

INSERT INTO "Manzils" ("ManzilNumber", "ArabicName", "TransliteratedName") VALUES
  (1, 'المنزل الأول', 'al-Manzil al-Awwal'),
  (2, 'المنزل الثاني', 'al-Manzil ath-Thānī'),
  (3, 'المنزل الثالث', 'al-Manzil ath-Thālith'),
  (4, 'المنزل الرابع', 'al-Manzil ar-Rābiʿ'),
  (5, 'المنزل الخامس', 'al-Manzil al-Khāmis'),
  (6, 'المنزل السادس', 'al-Manzil as-Sādis'),
  (7, 'المنزل السابع', 'al-Manzil as-Sābiʿ');

COMMIT;
