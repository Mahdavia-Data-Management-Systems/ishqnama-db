-- 006-seed-juz.sql
-- Seed data for Juz

BEGIN;

INSERT INTO "Juz" ("JuzNumber", "ArabicName", "TransliteratedName") VALUES
  (1, 'آلم', 'Alīf-Lām-Mīm'),
  (2, 'سَيَقُولُ', 'Sayaqūlu'),
  (3, 'تِلْكَ ٱلْرُّسُلُ', 'Tilka ’r-Rusulu'),
  (4, 'لَنْ تَنَالُوْا', 'Lan Tanālu'),
  (5, 'وَٱلْمُحْصَنَاتُ', 'Wa’l-muḥṣanātu'),
  (6, 'لَا يُحِبُّ ٱللهُ', 'Lā yuḥibbu-’llāhu'),
  (7, 'وَإِذَا سَمِعُوا', 'Wa ’Idha Samiʿū'),
  (8, 'وَلَوْ أَنَّنَا', 'Wa-law annanā'),
  (9, 'قَالَ ٱلْمَلَأُ', 'Qāla ’l-mala’u'),
  (10, 'وَٱعْلَمُواْ', 'Wa-’aʿlamū'),
  (11, 'يَعْتَذِرُونَ', 'Yaʿtazerūn'),
  (12, 'وَمَا مِنْ دَآبَّةٍ', 'Wa mā min dābbatin'),
  (13, 'وَمَا أُبَرِّئُ', 'Wa mā ubarri’u'),
  (14, 'رُبَمَا', 'Alīf-Lām-Rā’/Rubamā'),
  (15, 'سُبْحَانَ ٱلَّذِى', 'Subḥāna ’lladhī'),
  (16, 'قَالَ أَلَمْ', 'Qāla ’alam'),
  (17, 'ٱقْتَرَبَ لِلْنَّاسِ', 'Iqtaraba li’n-nāsi'),
  (18, 'قَدْ أَفْلَحَ', 'Qad ’aflaḥa'),
  (19, 'وَقَالَ ٱلَّذِينَ', 'Wa-qāla ’lladhīna'),
  (20, 'أَمَّنْ خَلَقَ', '’A’man Khalaqa'),
  (21, 'وَلَا تُجَدِلُو', 'Wa la tujādilū'),
  (22, 'وَمَنْ يَّقْنُتْ', 'Wa-man yaqnut'),
  (23, 'وَمَآ لي', 'Wa-Mali'),
  (24, 'فَمَنْ أَظْلَمُ', 'Fa-man ’aẓlamu'),
  (25, 'إِلَيْهِ يُرَدُّ', 'Ilayhi yuraddu'),
  (26, 'حم', 'Ḥā’ Mīm'),
  (27, 'قَالَ فَمَا خَطْبُكُم', 'Qāla fa-mā khaṭbukum'),
  (28, 'قَدْ سَمِعَ ٱللهُ', 'Qad samiʿa ’llāhu'),
  (29, 'تَبَارَكَ ٱلَّذِى', 'Tabāraka ’lladhī'),
  (30, 'عَمَّ', '‘Amma');

COMMIT;
