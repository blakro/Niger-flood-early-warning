-- ============================================================================
-- Système d'alerte précoce inondations — Niger
-- Étape 2 du pipeline : requêtes SQL opérationnelles
-- Base : niger_alerte.db (SQLite, générée par le notebook EDA)
--
-- Tables :
--   pluies_dekadaires (date, PCODE, rfh, rfh_avg, r1q, r3q)   1981-2026, adm2
--   ndvi_dekadaire    (date, PCODE, vim, vim_avg, viq)          2002-2026, adm2
--   inondations_2025  (impacts OCHA, une ligne par département, 29/09/2025)
--   saisons_pluies    (PCODE, year, rfh_sum, pct_normal, r1q_max, pctl_pluie...)
--   risque_2025       (scores composites et niveaux d'alerte par département)
--   pluies_nationales, bilans_annuels, suivi_dekades, seuils_r1q
--                     (séries reprises par le tableau de bord et le rapport)
--
-- Pour croiser pluie et impacts, passer par PCODE_PLUIE (pcode_pluie) : la ville
-- de Zinder, la ville de Maradi et Bankilaré n'existent pas dans la nomenclature
-- WFP et portent la pluie du département voisin. Une jointure directe sur PCODE
-- les ferait disparaître du résultat.
-- ============================================================================

-- ----------------------------------------------------------------------------
-- Q1. TABLEAU DE BORD ALERTE : départements en alerte maximale (saison 2025)
-- Usage : liste de priorisation pour le dispositif national / OCHA
-- ----------------------------------------------------------------------------
SELECT region, departement,
       ROUND(score_composite, 1)      AS score,
       niveau_alerte,
       typologie,
       sinistres,
       ROUND(pluie_pct_normale, 0)    AS pluie_pct_normale
FROM risque_2025
WHERE niveau_alerte = 'Alerte maximale'
ORDER BY score_composite DESC;

-- ----------------------------------------------------------------------------
-- Q2. DÉCLENCHEUR TEMPOREL : classement des saisons 1981-2025 (national)
-- Sur 2017-2025, plus la saison est pluvieuse, plus le bilan est lourd
-- (voir bilans_annuels) ; le signal n'est fiable que vers la fin août
-- ----------------------------------------------------------------------------
SELECT year,
       ROUND(100.0 * SUM(rfh_sum) / SUM(rfh_avg_sum), 1) AS pct_normale_nationale,
       RANK() OVER (ORDER BY SUM(rfh_sum) / SUM(rfh_avg_sum) DESC) AS rang,
       ROUND(1.0 * COUNT(*) OVER () / RANK() OVER (ORDER BY SUM(rfh_sum) / SUM(rfh_avg_sum) DESC), 1)
           AS periode_retour_ans
FROM saisons_pluies
WHERE year < 2026
GROUP BY year
ORDER BY pct_normale_nationale DESC
LIMIT 10;

-- ----------------------------------------------------------------------------
-- Q3. SUIVI DÉCADAIRE : dernières anomalies de pluie par département
-- À exécuter à chaque mise à jour CHIRPS (tous les 10 jours)
-- ----------------------------------------------------------------------------
WITH derniere_dekade AS (
    SELECT MAX(date) AS d FROM pluies_dekadaires WHERE rfh IS NOT NULL
)
SELECT COALESCE(r.pcode, p.PCODE) AS pcode,
       r.region, r.departement,
       p.date,
       ROUND(p.rfh, 1)      AS pluie_mm,
       ROUND(p.rfh_avg, 1)  AS normale_mm,
       ROUND(p.r1q, 0)      AS anomalie_1mois_pct,
       ROUND(p.r3q, 0)      AS anomalie_3mois_pct,
       CASE WHEN p.r1q >= 150 THEN 'ALERTE'
            WHEN p.r1q >= 130 THEN 'VIGILANCE'
            ELSE 'NORMAL' END AS statut_pluie
FROM pluies_dekadaires p
JOIN derniere_dekade d ON p.date = d.d
LEFT JOIN risque_2025 r ON r.pcode_pluie = p.PCODE
ORDER BY p.r1q DESC;

-- ----------------------------------------------------------------------------
-- Q4. CROISEMENT ALÉA x IMPACT : la pluie explique-t-elle les sinistrés 2025 ?
-- (non : une pluie plus anormale ne va pas avec plus de sinistrés par département)
-- ----------------------------------------------------------------------------
SELECT CASE WHEN s.r1q_max >= 150 THEN '>= 150 %'
            WHEN s.r1q_max >= 130 THEN '130-150 %'
            ELSE '< 130 %' END              AS classe_anomalie_pluie,
       COUNT(*)                              AS nb_departements,
       SUM(i."Personnes sinistrées")         AS sinistres_total,
       ROUND(AVG(i."Personnes sinistrées"))  AS sinistres_moyen
FROM saisons_pluies s
JOIN inondations_2025 i ON i.PCODE_PLUIE = s.PCODE
WHERE s.year = 2025
GROUP BY classe_anomalie_pluie
ORDER BY MIN(s.r1q_max) DESC;

-- ----------------------------------------------------------------------------
-- Q5. BILAN RÉGIONAL CONSOLIDÉ 2025 (pour rapport de situation)
-- ----------------------------------------------------------------------------
SELECT TRIM("Région")                                  AS region,
       COUNT(*)                                        AS departements,
       SUM("Personnes sinistrées")                     AS personnes_sinistrees,
       SUM("Pertes en vie humaine par Noyade"
         + "Pertes en vie humaine par Effond"
         + "Pertes en vie humaine par Foudre")         AS deces,
       SUM("Maisons effondrées")                       AS maisons_effondrees,
       ROUND(SUM("Aires de cultures inondées  /ha"))   AS cultures_inondees_ha
FROM inondations_2025
GROUP BY TRIM("Région")
ORDER BY personnes_sinistrees DESC;

-- ----------------------------------------------------------------------------
-- Q6. VÉGÉTATION : anomalie NDVI récente vs pluie (concordance des signaux)
-- Un NDVI > 110 % simultané à des pluies > 130 % confirme une saison très humide
-- ----------------------------------------------------------------------------
WITH ndvi_recent AS (
    SELECT PCODE, AVG(viq) AS viq_moy
    FROM ndvi_dekadaire
    WHERE date >= '2025-08-01' AND date <= '2025-09-21'
    GROUP BY PCODE
)
SELECT r.region, r.departement,
       ROUND(n.viq_moy, 0)          AS anomalie_ndvi_pct,
       ROUND(s.r1q_max, 0)          AS anomalie_pluie_max_pct,
       r.sinistres
FROM ndvi_recent n
JOIN saisons_pluies s ON s.PCODE = n.PCODE AND s.year = 2025
JOIN risque_2025 r    ON r.pcode_pluie = n.PCODE
ORDER BY r.sinistres DESC
LIMIT 15;

-- ----------------------------------------------------------------------------
-- Q7. HISTORIQUE D'UN DÉPARTEMENT : trajectoire pluviométrique de Guidan Roumdji
-- (département le plus sinistré en 2025) — utile pour les fiches départementales
-- ----------------------------------------------------------------------------
SELECT year,
       ROUND(rfh_sum, 0)      AS pluie_saison_mm,
       ROUND(pct_normal, 0)   AS pct_normale,
       ROUND(pctl_pluie, 0)   AS percentile_historique,
       ROUND(r1q_max, 0)      AS pic_anomalie_1mois
FROM saisons_pluies
WHERE PCODE = (SELECT pcode FROM risque_2025 WHERE departement = 'Guidan Roumdji')
  AND year >= 2015
ORDER BY year;

-- ----------------------------------------------------------------------------
-- Q8. MATRICE DE PRIORISATION : typologie x niveau d'alerte
-- Combien de départements dans chaque case ? (allocation des ressources)
-- ----------------------------------------------------------------------------
SELECT typologie,
       SUM(CASE WHEN niveau_alerte = 'Alerte maximale' THEN 1 ELSE 0 END) AS alerte_max,
       SUM(CASE WHEN niveau_alerte = 'Alerte'          THEN 1 ELSE 0 END) AS alerte,
       SUM(CASE WHEN niveau_alerte = 'Veille'          THEN 1 ELSE 0 END) AS veille,
       SUM(sinistres) AS sinistres_total
FROM risque_2025
GROUP BY typologie
ORDER BY sinistres_total DESC;
