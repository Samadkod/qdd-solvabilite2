-- C11 | Lignes en anomalie : sinistres absents de l'entrepôt ou dont la date de survenance y diffère
SELECT g.segment AS maille, g.sinistre_id AS objet, ABS(g.provision_dossier) AS montant, 1 AS poids,
       'gestion ' || CAST(g.date_survenance AS VARCHAR) || ' ; entrepôt '
       || COALESCE(CAST(d.date_survenance AS VARCHAR), 'absent') AS valeurs
FROM gestion_sinistres g
LEFT JOIN dwh_sinistres_survenance d ON d.sinistre_id = g.sinistre_id AND d.arrete = g.arrete
WHERE g.arrete = $arrete AND (d.sinistre_id IS NULL OR d.date_survenance <> g.date_survenance)
