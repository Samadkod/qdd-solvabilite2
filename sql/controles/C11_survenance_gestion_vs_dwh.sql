-- C11 | Cohérence | Date de survenance : gestion vs entrepôt, sinistre par sinistre (flux F05)
-- Critères : exhaustivité, exactitude | Fréquence : trimestrielle | Pondération : provision de dossier
SELECT g.segment AS maille,
       SUM(CASE WHEN d.sinistre_id IS NULL OR d.date_survenance <> g.date_survenance THEN 1 ELSE 0 END) AS n_anomalies,
       COUNT(*) AS n_elements,
       SUM(CASE WHEN d.sinistre_id IS NULL OR d.date_survenance <> g.date_survenance
                THEN ABS(g.provision_dossier) ELSE 0 END) AS montant_anomalies,
       SUM(ABS(g.provision_dossier)) AS montant_total
FROM gestion_sinistres g
LEFT JOIN dwh_sinistres_survenance d ON d.sinistre_id = g.sinistre_id AND d.arrete = g.arrete
WHERE g.arrete = $arrete
GROUP BY g.segment
