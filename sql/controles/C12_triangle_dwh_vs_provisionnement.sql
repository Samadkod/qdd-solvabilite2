-- C12 | Cohérence | Règlements par année de survenance : entrepôt vs triangle de l'outil de provisionnement (flux F06)
-- Critères : exhaustivité, exactitude | Fréquence : trimestrielle
-- Une année d'origine est en anomalie si son montant diffère ou manque d'un côté ; montant en anomalie = écart absolu.
SELECT e.segment AS maille,
       SUM(CASE WHEN t.reglements_cumules IS NULL OR ABS(e.reglements - t.reglements_cumules) > 0.01
                THEN 1 ELSE 0 END) AS n_anomalies,
       COUNT(*) AS n_elements,
       SUM(CASE WHEN t.reglements_cumules IS NULL OR ABS(e.reglements - t.reglements_cumules) > 0.01
                THEN ABS(e.reglements - COALESCE(t.reglements_cumules, 0)) ELSE 0 END) AS montant_anomalies,
       SUM(ABS(e.reglements)) AS montant_total
FROM (SELECT d.segment, EXTRACT(YEAR FROM d.date_survenance) AS annee, SUM(s.reglements_cumules) AS reglements
      FROM dwh_sinistres_survenance d
      JOIN dwh_sinistres s ON s.sinistre_id = d.sinistre_id AND s.arrete = d.arrete
      WHERE d.arrete = $arrete
      GROUP BY d.segment, EXTRACT(YEAR FROM d.date_survenance)) e
LEFT JOIN provisionnement_triangles t
  ON t.segment = e.segment AND t.annee_survenance = e.annee AND t.arrete = $arrete
GROUP BY e.segment
