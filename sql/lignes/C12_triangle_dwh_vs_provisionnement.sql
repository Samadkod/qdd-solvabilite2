-- C12 | Lignes en anomalie : années de survenance dont les règlements diffèrent entre l'entrepôt et le triangle
SELECT e.segment AS maille, 'année ' || CAST(e.annee AS VARCHAR) AS objet,
       ABS(e.reglements - COALESCE(t.reglements_cumules, 0)) AS montant, 1 AS poids,
       'entrepôt ' || CAST(ROUND(e.reglements, 2) AS VARCHAR) || ' € ; triangle '
       || COALESCE(CAST(ROUND(t.reglements_cumules, 2) AS VARCHAR) || ' €', 'absent') AS valeurs
FROM (SELECT d.segment, EXTRACT(YEAR FROM d.date_survenance) AS annee, SUM(s.reglements_cumules) AS reglements
      FROM dwh_sinistres_survenance d
      JOIN dwh_sinistres s ON s.sinistre_id = d.sinistre_id AND s.arrete = d.arrete
      WHERE d.arrete = $arrete
      GROUP BY d.segment, EXTRACT(YEAR FROM d.date_survenance)) e
LEFT JOIN provisionnement_triangles t
  ON t.segment = e.segment AND t.annee_survenance = e.annee AND t.arrete = $arrete
WHERE t.reglements_cumules IS NULL OR ABS(e.reglements - t.reglements_cumules) > 0.01
