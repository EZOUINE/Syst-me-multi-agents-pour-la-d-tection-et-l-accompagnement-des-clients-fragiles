from mcp_server.tools.tools_financier import get_produits_par_triggers


def test_aucun_trigger_aucun_produit():
    """Un client sain ne recoit aucune proposition commerciale."""
    assert get_produits_par_triggers("") == []


def test_produits_sans_doublon():
    """
    Plusieurs signaux pointent vers le meme produit (le rachat de credits
    apparait sous quatre signaux). Il ne doit etre propose qu'une fois.
    """
    triggers = "credits_impayes,taux_endettement_eleve,multi_credits"
    produits = get_produits_par_triggers(triggers)

    noms = [p["nom"] for p in produits]
    assert len(noms) == len(set(noms))


def test_limite_a_quatre_produits():
    """
    Au-dela de quatre offres, le courrier ressemble a un catalogue
    et perd sa credibilite aupres du client.
    """
    triggers = ",".join([
        "credits_impayes", "taux_endettement_eleve", "multi_credits",
        "absence_epargne", "solde_negatif", "decouvert_recurrent",
        "frais_bancaires_eleves", "incidents_paiement"
    ])
    produits = get_produits_par_triggers(triggers)

    assert len(produits) <= 4


def test_urgence_traitee_avant_confort():
    """
    Un client en impaye doit se voir proposer une restructuration de dette
    avant un produit d'epargne, quel que soit l'ordre des signaux recus.
    """
    triggers = "solde_faible_fin_mois,absence_epargne,credits_impayes"
    produits = get_produits_par_triggers(triggers)

    assert "Rachat de crédits" in produits[0]["nom"]


def test_produits_ont_un_nom_et_une_description():
    """Chaque produit propose doit etre exploitable dans le courrier."""
    produits = get_produits_par_triggers("credits_impayes,absence_epargne")

    for p in produits:
        assert p["nom"].strip()
        assert p["description"].strip()