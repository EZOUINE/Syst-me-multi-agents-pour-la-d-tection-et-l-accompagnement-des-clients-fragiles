import pytest
from mcp_server.tools import tools_analyse


def indicateurs_sains():
    """Profil de reference : un client sans aucune difficulte."""
    return {
        "client_id": "TEST01",
        "a_compte_epargne_awb": True,
        "solde_minimum": 12000.0,
        "nb_fois_solde_negatif": 0,
        "soldes_fin_mois": {
            "2026-01": 12000.0, "2026-02": 15000.0, "2026-03": 18000.0,
            "2026-04": 21000.0, "2026-05": 24000.0, "2026-06": 27000.0
        },
        "salaire_par_mois": {
            "2026-01": 20000.0, "2026-02": 20000.0, "2026-03": 20000.0,
            "2026-04": 20000.0, "2026-05": 20000.0, "2026-06": 20000.0
        },
        "total_credits_par_mois": {},
        "nb_credits_distincts_awb": 0,
        "libelles_credits_awb": [],
        "total_retraits_gab": 6000.0,
        "nb_rejets": 0,
        "nb_incidents": 0,
        "total_commissions": 0,
        "virements_epargne_externe": 0
    }


def creditinfo_vide():
    return {
        "client_id": "TEST01",
        "nombre_credits": 0,
        "credits": [],
        "total_mensualites": 0,
        "total_capital_restant": 0,
        "nb_credits_impayes": 0
    }


@pytest.fixture
def simuler(monkeypatch):
    """
    Remplace les acces base par des donnees fournies par le test.
    On teste les regles metier, pas PostgreSQL.
    """
    def _simuler(indicateurs, creditinfo):
        async def faux_indicateurs(client_id):
            return indicateurs

        async def faux_creditinfo(client_id):
            return creditinfo

        monkeypatch.setattr(tools_analyse, "calculer_indicateurs", faux_indicateurs)
        monkeypatch.setattr(tools_analyse, "consulter_creditinfo", faux_creditinfo)

    return _simuler


@pytest.mark.asyncio
async def test_client_sain_aucun_trigger(simuler):
    """Un client au profil sain ne doit lever aucun signal."""
    simuler(indicateurs_sains(), creditinfo_vide())

    resultat = await tools_analyse.detecter_triggers("TEST01")

    assert resultat["triggers_detectes"] == []
    assert resultat["nombre_triggers"] == 0


@pytest.mark.asyncio
async def test_solde_negatif_detecte(simuler):
    """Un solde passe sous zero au moins une fois leve le signal."""
    ind = indicateurs_sains()
    ind["solde_minimum"] = -450.0
    simuler(ind, creditinfo_vide())

    resultat = await tools_analyse.detecter_triggers("TEST01")

    assert "solde_negatif" in resultat["triggers_detectes"]


@pytest.mark.asyncio
async def test_decouvert_recurrent_a_partir_de_trois_fois(simuler):
    """Deux decouverts ne suffisent pas, trois declenchent le signal."""
    ind = indicateurs_sains()
    ind["solde_minimum"] = -200.0
    ind["nb_fois_solde_negatif"] = 2
    simuler(ind, creditinfo_vide())
    resultat = await tools_analyse.detecter_triggers("TEST01")
    assert "decouvert_recurrent" not in resultat["triggers_detectes"]

    ind["nb_fois_solde_negatif"] = 3
    simuler(ind, creditinfo_vide())
    resultat = await tools_analyse.detecter_triggers("TEST01")
    assert "decouvert_recurrent" in resultat["triggers_detectes"]


@pytest.mark.asyncio
async def test_absence_salaire(simuler):
    """Aucun virement de salaire sur la periode leve le signal."""
    ind = indicateurs_sains()
    ind["salaire_par_mois"] = {}
    simuler(ind, creditinfo_vide())

    resultat = await tools_analyse.detecter_triggers("TEST01")

    assert "absence_salaire" in resultat["triggers_detectes"]
    assert "domiciliation_transferee" not in resultat["triggers_detectes"]


@pytest.mark.asyncio
async def test_domiciliation_transferee(simuler):
    """
    Le salaire arrive puis s'arrete : le client a domicilie ailleurs.
    C'est le scenario du client CLI002.
    """
    ind = indicateurs_sains()
    ind["salaire_par_mois"] = {
        "2026-01": 12000.0,
        "2026-02": 12000.0,
        "2026-03": 12000.0
    }
    simuler(ind, creditinfo_vide())

    resultat = await tools_analyse.detecter_triggers("TEST01")

    assert "domiciliation_transferee" in resultat["triggers_detectes"]
    assert "absence_salaire" not in resultat["triggers_detectes"]


@pytest.mark.asyncio
async def test_credits_impayes_via_creditinfo(simuler):
    """
    Un impaye declare au bureau de credit central leve le signal,
    meme si les releves AWB ne montrent aucun rejet.
    """
    credit = creditinfo_vide()
    credit["nombre_credits"] = 1
    credit["nb_credits_impayes"] = 1
    credit["total_mensualites"] = 1800
    credit["credits"] = [{
        "etablissement": "Wafasalaf",
        "type_credit": "conso",
        "mensualite": 1800,
        "statut": "contentieux",
        "nb_impayes": 3
    }]
    simuler(indicateurs_sains(), credit)

    resultat = await tools_analyse.detecter_triggers("TEST01")

    assert "credits_impayes" in resultat["triggers_detectes"]
    assert "incidents_paiement" in resultat["triggers_detectes"]


@pytest.mark.asyncio
async def test_taux_endettement_seuil_quarante_pourcent(simuler):
    """Le signal se declenche au-dela de 40% du salaire, pas en dessous."""
    credit = creditinfo_vide()
    credit["total_mensualites"] = 8000  # 40% de 20000 : limite non franchie
    simuler(indicateurs_sains(), credit)
    resultat = await tools_analyse.detecter_triggers("TEST01")
    assert "taux_endettement_eleve" not in resultat["triggers_detectes"]

    credit["total_mensualites"] = 8500  # 42.5% : seuil franchi
    simuler(indicateurs_sains(), credit)
    resultat = await tools_analyse.detecter_triggers("TEST01")
    assert "taux_endettement_eleve" in resultat["triggers_detectes"]


@pytest.mark.asyncio
async def test_multi_credits_cumule_awb_et_externe(simuler):
    """Le comptage additionne les credits AWB et ceux des autres etablissements."""
    ind = indicateurs_sains()
    ind["nb_credits_distincts_awb"] = 1

    credit = creditinfo_vide()
    credit["nombre_credits"] = 2

    simuler(ind, credit)
    resultat = await tools_analyse.detecter_triggers("TEST01")

    assert "multi_credits" in resultat["triggers_detectes"]


@pytest.mark.asyncio
async def test_absence_epargne_awb(simuler):
    """Un client sans compte epargne AWB actif leve le signal."""
    ind = indicateurs_sains()
    ind["a_compte_epargne_awb"] = False
    simuler(ind, creditinfo_vide())

    resultat = await tools_analyse.detecter_triggers("TEST01")

    assert "absence_epargne" in resultat["triggers_detectes"]


@pytest.mark.asyncio
async def test_epargne_transferee(simuler):
    """
    Des virements sortants vers une epargne externe revelent un transfert.
    C'est le scenario du client CLI003.
    """
    ind = indicateurs_sains()
    ind["virements_epargne_externe"] = 25000.0
    simuler(ind, creditinfo_vide())

    resultat = await tools_analyse.detecter_triggers("TEST01")

    assert "epargne_transferee" in resultat["triggers_detectes"]


@pytest.mark.asyncio
async def test_aucun_doublon_dans_les_signaux(simuler):
    """
    Un rejet leve a la fois credits_impayes et rejets_prelevements :
    chaque signal ne doit apparaitre qu'une fois.
    """
    ind = indicateurs_sains()
    ind["nb_rejets"] = 2
    ind["nb_incidents"] = 2
    simuler(ind, creditinfo_vide())

    resultat = await tools_analyse.detecter_triggers("TEST01")
    triggers = resultat["triggers_detectes"]

    assert len(triggers) == len(set(triggers))