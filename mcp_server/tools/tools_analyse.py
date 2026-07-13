from database.db import AsyncSessionLocal
from database.crud import (
    get_client_by_id,
    get_comptes_by_client,
    get_comptes_awb,
    get_transactions_by_compte,
    get_creditinfo_by_client,
    save_analyse as save_analyse_db
)


async def get_comptes_client(client_id: str) -> dict:
    """
    Recupere la liste des comptes bancaires du client, toutes banques confondues.
    Permet de voir la structure des comptes (AWB et autres banques).
    """
    async with AsyncSessionLocal() as session:
        comptes = await get_comptes_by_client(session, client_id)
        if not comptes:
            return {"erreur": f"Aucun compte trouve pour {client_id}"}
        return {
            "client_id": client_id,
            "comptes": [
                {
                    "banque": c.banque,
                    "type_compte": c.type_compte,
                    "numero_compte": c.numero_compte,
                    "solde_actuel": float(c.solde_actuel)
                }
                for c in comptes
            ]
        }


async def get_transactions_client(client_id: str) -> dict:
    """
    Recupere toutes les transactions des comptes AWB du client sur 6 mois.
    Attijariwafa bank ne voit que ses propres comptes.
    """
    async with AsyncSessionLocal() as session:
        comptes_awb = await get_comptes_awb(session, client_id)
        if not comptes_awb:
            return {"erreur": f"Aucun compte AWB pour {client_id}"}

        resultat = []
        for compte in comptes_awb:
            transactions = await get_transactions_by_compte(session, compte.id)
            for t in transactions:
                resultat.append({
                    "compte": f"{compte.banque} {compte.type_compte}",
                    "date": t.date_operation.strftime("%Y-%m-%d"),
                    "libelle": t.libelle,
                    "categorie": t.categorie,
                    "debit": float(t.debit),
                    "credit": float(t.credit),
                    "solde_apres": float(t.solde_apres)
                })
        return {
            "client_id": client_id,
            "nombre_transactions": len(resultat),
            "transactions": resultat
        }


async def calculer_indicateurs(client_id: str) -> dict:
    """
    Calcule les indicateurs financiers cles a partir des relevés AWB du client.
    Ces indicateurs aident a detecter les signaux de fragilite.
    """
    async with AsyncSessionLocal() as session:
        comptes_awb = await get_comptes_awb(session, client_id)
        if not comptes_awb:
            return {"erreur": f"Aucun compte AWB pour {client_id}"}

        compte_courant = next((c for c in comptes_awb if c.type_compte == "courant"), None)
        a_compte_epargne_awb = any(
            c.type_compte == "epargne" and float(c.solde_actuel) > 0 for c in comptes_awb
        )

        toutes_transactions = []
        for compte in comptes_awb:
            transactions = await get_transactions_by_compte(session, compte.id)
            toutes_transactions.extend(transactions)

        tx_courant = []
        if compte_courant:
            tx_courant = await get_transactions_by_compte(session, compte_courant.id)

        # Indicateurs de solde
        soldes = [float(t.solde_apres) for t in tx_courant]
        solde_minimum = min(soldes) if soldes else 0
        nb_fois_solde_negatif = len([s for s in soldes if s < 0])

        # Soldes de fin de mois
        soldes_fin_mois = {}
        for t in tx_courant:
            mois = t.date_operation.strftime("%Y-%m")
            soldes_fin_mois[mois] = float(t.solde_apres)

        # Salaire par mois
        salaire_par_mois = {}
        for t in toutes_transactions:
            if t.categorie == "salaire":
                mois = t.date_operation.strftime("%Y-%m")
                salaire_par_mois[mois] = float(t.credit)

        # Credits preleves par mois
        total_credits_par_mois = {}
        libelles_credits = set()
        for t in toutes_transactions:
            if t.categorie == "credit" and float(t.debit) > 0:
                mois = t.date_operation.strftime("%Y-%m")
                total_credits_par_mois[mois] = total_credits_par_mois.get(mois, 0) + float(t.debit)
                libelles_credits.add(t.libelle)

        # Retraits GAB
        total_retraits_gab = sum(
            float(t.debit) for t in toutes_transactions if t.categorie == "retrait"
        )

        # Rejets et incidents
        nb_rejets = len([t for t in toutes_transactions if "REJET" in t.libelle.upper()])
        nb_incidents = len([
            t for t in toutes_transactions
            if "REJET" in t.libelle.upper() or "IMPAYE" in t.libelle.upper()
        ])

        # Commissions
        total_commissions = sum(
            float(t.debit) for t in toutes_transactions if t.categorie == "commission"
        )

        # Virements vers epargne externe
        virements_epargne_externe = sum(
            float(t.debit) for t in toutes_transactions
            if t.categorie == "epargne" and float(t.debit) > 0
            and "VERS" in t.libelle.upper() and "AWB" not in t.libelle.upper()
        )

        return {
            "client_id": client_id,
            "a_compte_epargne_awb": a_compte_epargne_awb,
            "solde_minimum": round(solde_minimum, 2),
            "nb_fois_solde_negatif": nb_fois_solde_negatif,
            "soldes_fin_mois": soldes_fin_mois,
            "salaire_par_mois": salaire_par_mois,
            "total_credits_par_mois": total_credits_par_mois,
            "nb_credits_distincts_awb": len(libelles_credits),
            "libelles_credits_awb": list(libelles_credits),
            "total_retraits_gab": round(total_retraits_gab, 2),
            "nb_rejets": nb_rejets,
            "nb_incidents": nb_incidents,
            "total_commissions": round(total_commissions, 2),
            "virements_epargne_externe": round(virements_epargne_externe, 2)
        }


async def consulter_creditinfo(client_id: str) -> dict:
    """
    Consulte le bureau de credit central (Creditinfo / Bank Al-Maghrib).
    Retourne les engagements de credit du client dans TOUS les etablissements,
    comme le fait une banque avant d'accorder un credit.
    """
    async with AsyncSessionLocal() as session:
        credits = await get_creditinfo_by_client(session, client_id)
        if not credits:
            return {
                "client_id": client_id,
                "nombre_credits": 0,
                "credits": [],
                "total_mensualites": 0,
                "total_capital_restant": 0,
                "nb_credits_impayes": 0
            }

        liste = []
        total_mensualites = 0
        total_capital = 0
        nb_impayes = 0
        for c in credits:
            liste.append({
                "etablissement": c.etablissement,
                "type_credit": c.type_credit,
                "montant_initial": float(c.montant_initial),
                "capital_restant_du": float(c.capital_restant_du),
                "mensualite": float(c.mensualite),
                "statut": c.statut,
                "nb_impayes": c.nb_impayes
            })
            total_mensualites += float(c.mensualite)
            total_capital += float(c.capital_restant_du)
            if c.statut in ("impaye", "contentieux") or c.nb_impayes > 0:
                nb_impayes += 1

        return {
            "client_id": client_id,
            "nombre_credits": len(credits),
            "credits": liste,
            "total_mensualites": round(total_mensualites, 2),
            "total_capital_restant": round(total_capital, 2),
            "nb_credits_impayes": nb_impayes
        }

async def detecter_triggers(client_id: str) -> dict:
    """
    Detecte automatiquement les triggers de fragilite en appliquant des regles precises
    sur les indicateurs du client et sa situation Creditinfo.
    Retourne la liste des triggers confirmes par les donnees.
    """
    # Recupere les indicateurs et Creditinfo
    indicateurs = await calculer_indicateurs(client_id)
    creditinfo = await consulter_creditinfo(client_id)

    if "erreur" in indicateurs:
        return {"erreur": indicateurs["erreur"]}

    triggers = []

    # Salaire mensuel de reference (le plus recent ou moyenne)
    salaires = list(indicateurs["salaire_par_mois"].values())
    salaire_mensuel = max(salaires) if salaires else 0
    nb_mois_avec_salaire = len(indicateurs["salaire_par_mois"])

    # ── Solde / liquidite ──
    if indicateurs["solde_minimum"] < 0:
        triggers.append("solde_negatif")

    if indicateurs["nb_fois_solde_negatif"] >= 3:
        triggers.append("decouvert_recurrent")

    soldes_fin = list(indicateurs["soldes_fin_mois"].values())
    if soldes_fin and all(s < 1000 for s in soldes_fin):
        triggers.append("solde_faible_fin_mois")

    # ── Revenus ──
    if nb_mois_avec_salaire == 0:
        triggers.append("absence_salaire")
    elif 1 <= nb_mois_avec_salaire <= 4:
        triggers.append("domiciliation_transferee")

    # Baisse de salaire : compare premier et dernier mois avec salaire
    if len(salaires) >= 2 and salaires[-1] < salaires[0] * 0.8:
        triggers.append("baisse_salaire")

    # ── Endettement (base sur Creditinfo + AWB) ──
    total_mensualites = creditinfo["total_mensualites"]
    if salaire_mensuel > 0 and (total_mensualites / salaire_mensuel) > 0.40:
        triggers.append("taux_endettement_eleve")

    nb_credits_total = indicateurs["nb_credits_distincts_awb"] + creditinfo["nombre_credits"]
    if nb_credits_total >= 3:
        triggers.append("multi_credits")

    if indicateurs["nb_rejets"] > 0 or creditinfo["nb_credits_impayes"] > 0:
        triggers.append("credits_impayes")

    # ── Epargne ──
    if not indicateurs["a_compte_epargne_awb"]:
        triggers.append("absence_epargne")

    if indicateurs["virements_epargne_externe"] > 0:
        triggers.append("epargne_transferee")

    # Aucune capacite d'epargne : soldes bas et stagnants
    if soldes_fin and all(s < 500 for s in soldes_fin):
        triggers.append("aucune_capacite_epargne")

    # ── Comportement ──
    if salaire_mensuel > 0 and indicateurs["total_retraits_gab"] > salaire_mensuel * 3:
        triggers.append("retraits_gab_excessifs")

    if indicateurs["nb_rejets"] > 0:
        triggers.append("rejets_prelevements")

    if indicateurs["total_commissions"] > 300:
        triggers.append("frais_bancaires_eleves")

    # Incidents : rejets AWB ou contentieux Creditinfo
    a_contentieux = any(c["statut"] == "contentieux" for c in creditinfo["credits"])
    if indicateurs["nb_incidents"] > 0 or a_contentieux:
        triggers.append("incidents_paiement")

    # Retire les doublons en gardant l'ordre
    triggers = list(dict.fromkeys(triggers))

    return {
        "client_id": client_id,
        "triggers_detectes": triggers,
        "nombre_triggers": len(triggers)
    }

def calculate_fragility_score(triggers: list[str]) -> dict:
    """
    Calcule le score de fragilite a partir de la liste des triggers detectes.
    Chaque trigger est une chaine de caractères. Le score est plafonne a 100.
    Exemple d'appel : calculate_fragility_score(["solde_negatif", "credits_impayes"])
    """
    poids = {
        "solde_negatif": 15,
        "decouvert_recurrent": 20,
        "solde_faible_fin_mois": 10,
        "absence_salaire": 25,
        "domiciliation_transferee": 20,
        "baisse_salaire": 15,
        "credits_impayes": 30,
        "taux_endettement_eleve": 20,
        "multi_credits": 15,
        "absence_epargne": 10,
        "epargne_transferee": 10,
        "aucune_capacite_epargne": 15,
        "retraits_gab_excessifs": 10,
        "rejets_prelevements": 20,
        "frais_bancaires_eleves": 10,
        "incidents_paiement": 25
    }

    # Normalise l'entree : accepte une liste de chaines
    triggers_list = []
    for t in triggers:
        if isinstance(t, str):
            triggers_list.append(t)
        elif isinstance(t, dict) and "trigger" in t:
            triggers_list.append(t["trigger"])
        elif isinstance(t, dict) and "nom" in t:
            triggers_list.append(t["nom"])

    score = sum(poids.get(t, 0) for t in triggers_list)
    score = min(score, 100)

    if score >= 90:
        niveau = "CRITIQUE"
    elif score >= 60:
        niveau = "ELEVE"
    elif score >= 30:
        niveau = "MODERE"
    else:
        niveau = "FAIBLE"

    return {
        "score_fragilite": score,
        "niveau_risque": niveau,
        "triggers_detectes": triggers_list
    }

async def save_analyse(
    client_id: str,
    score: int,
    niveau_risque: str,
    triggers: str
) -> dict:
    """
    Sauvegarde le resultat de l'analyse dans PostgreSQL.
    """
    async with AsyncSessionLocal() as session:
        await save_analyse_db(session, client_id, score, niveau_risque, triggers)
    return {
        "statut": "sauvegarde_ok",
        "client_id": client_id
    }