-- Manuel Sorrentino · Bilocale a Roma · Annunci pubblici consultati il 13 dicembre 2026.
-- Esecuzione: sqlite3 :memory: < comparabili-bilocale-roma.sql
-- I canoni sono richieste mensili. Il campione non stima i canoni firmati.
CREATE TABLE comparabili (
  codice TEXT PRIMARY KEY,
  microzona TEXT NOT NULL,
  superficie_mq INTEGER NOT NULL CHECK (superficie_mq > 0),
  canone_eur INTEGER NOT NULL CHECK (canone_eur > 0),
  formula_annuncio TEXT NOT NULL,
  incluso INTEGER NOT NULL CHECK (incluso IN (0, 1)),
  fonte TEXT NOT NULL
);

INSERT INTO comparabili VALUES
  ('A', 'Via Ferento', 60, 1200, 'Durata non indicata', 1, 'https://www.idealista.it/immobile/13348557/'),
  ('B', 'Via Taranto · Villa Fiorelli', 55, 1200, '4+4 indicato', 1, 'https://www.idealista.it/immobile/37128602/'),
  ('C', 'Viale Carlo Felice', 55, 1300, '3+2 o locazione per studenti', 1, 'https://www.idealista.it/immobile/37641988/'),
  ('D', 'Via Federico Sclopis · 1º piano', 64, 1300, 'Durata non indicata', 1, 'https://www.idealista.it/immobile/36803161/'),
  ('E', 'Via Federico Sclopis · piano terra', 63, 1150, 'Durata non indicata', 1, 'https://www.idealista.it/immobile/36794725/'),
  ('F', 'Via Vetulonia', 62, 1300, 'Solo transitorio, 12–18 mesi', 0, 'https://www.idealista.it/immobile/36555743/'),
  ('G', 'Via Vercelli', 65, 1700, 'Contratto transitorio', 0, 'https://www.idealista.it/immobile/33123853/');

WITH prezzi AS (
  SELECT codice, 1.0 * canone_eur / superficie_mq AS euro_mq
  FROM comparabili
  WHERE incluso = 1 AND superficie_mq BETWEEN 55 AND 65
), ordinati AS (
  SELECT euro_mq,
         ROW_NUMBER() OVER (ORDER BY euro_mq, codice) AS posizione,
         COUNT(*) OVER () AS totale
  FROM prezzi
)
SELECT MAX(totale) AS annunci,
       ROUND(AVG(euro_mq), 2) AS mediana_eur_mq_mese,
       ROUND(AVG(euro_mq) * 60, 2) AS equivalente_60mq_eur_mese
FROM ordinati
WHERE posizione IN ((totale + 1) / 2, (totale + 2) / 2);
