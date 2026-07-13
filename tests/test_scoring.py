import pytest
from mcp_server.tools.tools_analyse import calculate_fragility_score


def test_client_sain_score_nul():
    """Un client sans aucun signal obtient un score nul et un risque faible."""
    resultat = calculate_fragility_score([])
    assert resultat["score_fragilite"] == 0
    assert resultat["niveau_risque"] == "FAIBLE"


def test_score_additionne_les_poids():
    """Le score est la somme des poids des signaux detectes."""
    resultat = calculate_fragility_score(["credits_impayes", "absence_epargne"])
    assert resultat["score_fragilite"] == 40  # 30 + 10


def test_score_plafonne_a_cent():
    """Le score ne peut pas depasser 100, meme avec de nombreux signaux."""
    triggers = [
        "credits_impayes", "incidents_paiement", "absence_salaire",
        "decouvert_recurrent", "taux_endettement_eleve"
    ]
    resultat = calculate_fragility_score(triggers)
    assert resultat["score_fragilite"] == 100


@pytest.mark.parametrize("triggers,niveau_attendu", [
    ([], "FAIBLE"),
    (["absence_epargne", "frais_bancaires_eleves"], "FAIBLE"),          # 20
    (["credits_impayes"], "MODERE"),                                     # 30
    (["credits_impayes", "taux_endettement_eleve", "multi_credits"], "ELEVE"),  # 65
    (["credits_impayes", "incidents_paiement", "absence_salaire",
      "decouvert_recurrent"], "CRITIQUE"),                               # 100
])
def test_seuils_de_risque(triggers, niveau_attendu):
    """Chaque palier de score correspond au bon niveau de risque."""
    resultat = calculate_fragility_score(triggers)
    assert resultat["niveau_risque"] == niveau_attendu


def test_trigger_inconnu_ignore():
    """Un signal inconnu n'ajoute rien au score plutot que de faire echouer l'analyse."""
    resultat = calculate_fragility_score(["signal_inexistant"])
    assert resultat["score_fragilite"] == 0