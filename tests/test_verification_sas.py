"""Page « Vérification SAS » : lecture du fichier écrit par sas/98_verifier.sas et bilan."""
import pandas as pd
import pytest

from verification_sas import ATTENDUES, charger, resume


def _fichier(tmp_path, decale=0.0, retirer=0):
    ref = pd.read_csv(ATTENDUES, sep=";")
    df = ref.assign(valeur_sas=ref["valeur_attendue"] + decale, ecart=abs(decale),
                    verdict="OK" if abs(decale) < 1e-6 else "ÉCART",
                    execution="2026-10-23T13:10:50", version_sas="9.04.01M9P060525")
    df = df.iloc[retirer:]
    p = tmp_path / "verification_sas.csv"
    df.to_csv(p, sep=";", index=False)
    return p


def test_bilan_parite(tmp_path):
    r = resume(charger(_fichier(tmp_path, 3e-7)))
    assert (r["n"], r["ok"], r["ecarts"], r["a_jour"], r["desaccords"]) == (59, 59, 0, True, 0)


def test_verdict_sas_non_cru_sur_parole(tmp_path):
    """Revue du 28/11/2026 : le bilan reprenait le verdict du CSV. Une valeur SAS fausse marquée « OK » est détectée."""
    p = _fichier(tmp_path, 0.0)
    df = pd.read_csv(p, sep=";")
    df.loc[0, "valeur_sas"] += 0.01  # verdict laissé à « OK »
    df.to_csv(p, sep=";", index=False)
    r = resume(charger(p))
    assert (r["ok"], r["ecarts"], r["desaccords"]) == (58, 1, 1)
    ligne = r["detail"][~r["detail"]["accord"]].iloc[0]
    assert ligne["verdict_sas"] == "OK" and ligne["verdict_recalcule"] == "ÉCART"


def test_valeur_absente_comptee_manquante(tmp_path):
    r = resume(charger(_fichier(tmp_path, retirer=2)))
    assert r["n"] == 59 and (r["detail"]["verdict_recalcule"] == "MANQUANT").sum() == 2


def test_ecarts_detectes(tmp_path):
    r = resume(charger(_fichier(tmp_path, 1e-3)))
    assert r["ecarts"] == 59


def test_fichier_ancien_signale(tmp_path):
    """Un fichier produit avec une autre version des valeurs attendues (ici 43 lignes) n'est pas « à jour »."""
    assert resume(charger(_fichier(tmp_path, retirer=16)))["a_jour"] is False


def test_format_refuse(tmp_path):
    p = tmp_path / "autre.csv"
    p.write_text("a;b\n1;2\n", encoding="utf-8")
    with pytest.raises(ValueError, match="98_verifier"):
        charger(p)


def test_resultat_sas_versionne_a_jour(tmp_path):
    """Exécution SAS OnDemand du 01/12/2026 : 59 sur 59 sur les valeurs attendues de ce jour-là. Depuis E18
    (décembre 2026, 5 contrôles des flux aval), 14 valeurs attendues ont changé (couverture, compteurs d'anomalies) :
    le fichier est signalé « à relancer ». Après la prochaine exécution de lancer_qdd.sas, remplacer le fichier et
    revenir à : (59, 59, 0, True)."""
    from verification_sas import FICHIER
    df = charger(FICHIER)
    r = resume(df)
    assert (r["n"], r["a_jour"], r["ecarts"]) == (59, False, 14)
    perimees = set(r["detail"].loc[r["detail"]["verdict_recalcule"] != "OK", "indicateur"])
    assert perimees == {"taux_couverture_zones_risque", "nb_zones_non_couvertes", "nb_anomalies_ouvertes",
                        "nb_anomalies_haute", "nb_anomalies_recurrentes", "nb_anomalies_en_retard"}
    # sur ses propres valeurs attendues, le résultat SAS reste exact : 59 sur 59, aucun désaccord
    propres = tmp_path / "attendues_01_12.csv"
    df[["campagne", "indicateur", "valeur_attendue"]].to_csv(propres, sep=";", index=False)
    r0 = resume(df, propres)
    assert (r0["n"], r0["ok"], r0["desaccords"], r0["a_jour"]) == (59, 59, 0, True)
    assert r0["ecart_max"] < 1e-6