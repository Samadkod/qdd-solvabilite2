"""Page « Ressources du projet » : réservée à l'espace développement, liens en https, aucun secret."""
import re

from acces import PRIVEES
from ressources import A_FAIRE, RUBRIQUES


def test_ressources_reservees_et_sans_secret():
    assert "ressources" in PRIVEES
    liens = [l for _, _, ls in RUBRIQUES for l in ls]
    assert len(liens) >= 10 and all(url.startswith("https://") for _, url, _ in liens)
    texte = " ".join(f"{n} {u} {a}" for n, u, a in liens) + " ".join(A_FAIRE)
    assert not re.search(r"npg_|sk-ant-|postgresql://|password=|client_secret", texte)
