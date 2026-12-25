-- 010-seed-translations.sql
-- Seed data for Translations

BEGIN;

INSERT INTO "Translations" ("LanguageCode", "ScriptCode", "BookName", "Translator", "Description", "BookNameInScript", "TranslatorInScript", "DescriptionInScript") VALUES
  ('ur', 'Latn', 'Noor e Imaan', 'Syed Meeranji Abid Khundmiri', 'Urdu translation & explanation of Quran, exclusively for Mahdavia community', 'Noor e Imaan', 'Syed Meeranji Abid Khundmiri', 'Urdu tarjuma o tafseer'),
  ('ur', 'Arab', 'Noor e Imaan', 'Syed Meeranji Abid Khundmiri', 'Urdu translation & explanation of Quran, exclusively for Mahdavia community', 'نورِ ایمان', 'سید میرانجی عابد خوندمیری', 'اردو ترجمہ و تفسیر'),
  ('ur', 'Deva', 'Noor e Imaan', 'Syed Meeranji Abid Khundmiri', 'Urdu translation & explanation of Quran, exclusively for Mahdavia community', 'नूर-ए-ईमान', 'सैयद मीरंजि अबिद ख़ुदंमीरी', 'उर्दू तर्जुमा-ओ-तफ़सीर'),
  ('en', 'Latn', 'Noor e Imaan', 'Syed Meeranji Abid Khundmiri', 'English translation & explanation of Quran, exclusively for Mahdavia community. Rendered into English from the Urdu by Ishqnama Team', 'Noor e Imaan', 'Syed Meeranji Abid Khundmiri', 'English translation and explanation, rendered from the Urdu by Ishqnama Team');

COMMIT;
