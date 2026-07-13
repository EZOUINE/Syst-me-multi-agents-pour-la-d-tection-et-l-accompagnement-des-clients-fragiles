"""
Script de generation de donnees bancaires realistes.
Genere 6 mois d'historique de transactions pour 6 clients avec des scenarios varies.
Chaque client possede obligatoirement un compte AWB, et parfois des comptes dans d'autres banques.

Lancer avec : python generate_data.py
"""
import asyncio
import random
from datetime import datetime, timedelta
from decimal import Decimal
from database.db import AsyncSessionLocal, engine, Base
from database.models import Client, Compte, Transaction
from sqlalchemy import delete, select


# ── Configuration temporelle ─────────────────────────────
# 6 derniers mois : janvier 2026 -> juin 2026
MOIS = [
    (2026, 1), (2026, 2), (2026, 3),
    (2026, 4), (2026, 5), (2026, 6)
]


def date_dans_mois(annee, mois, jour):
    """Cree une date en s'assurant que le jour est valide."""
    jour = min(jour, 28)
    return datetime(annee, mois, jour)


# ── Definition des clients et de leurs comptes ───────────
CLIENTS = {
    "CLI001": {"nom": "FADEL", "prenom": "Mohammed", "salaire": 7000, "email": "mohammed.fadel@exemple.ma"},
    "CLI002": {"nom": "ALAMI", "prenom": "Fatima", "salaire": 12000, "email": "fatima.alami@exemple.ma"},
    "CLI003": {"nom": "KAMMOURI", "prenom": "Hamza", "salaire": 6500, "email": "hamza.kammouri@exemple.ma"},
    "CLI004": {"nom": "HARIR", "prenom": "Zakaria", "salaire": 15000, "email": "zakaria.harir@exemple.ma"},
    "CLI005": {"nom": "KIBOU", "prenom": "Meryem", "salaire": 10000, "email": "meryem.kibou@exemple.ma"},
    "CLI006": {"nom": "BENALI", "prenom": "Youssef", "salaire": 25000, "email": "youssef.benali@exemple.ma"},
}

def generer_transactions_client(client_id, salaire):
    """
    Genere la liste des comptes et transactions selon le scenario du client.
    Retourne : (liste_comptes, dict_transactions_par_compte_index)
    """
    comptes = []
    transactions = {}  # index_compte -> liste de transactions

    if client_id == "CLI001":
        # Scenario : difficultes financieres
        # AWB courant domicilie, solde qui plonge, credits impayes, rejets
        comptes.append({"banque": "AWB", "type_compte": "courant", "numero": "007780001280"})
        tx = []
        solde = 1200.0
        for (annee, mois) in MOIS:
            # Salaire (parfois en retard)
            solde += salaire
            tx.append(_t(annee, mois, 2, "VIREMENT SALAIRE SOCIETE", "salaire", 0, salaire, solde))
            # Loyer
            solde -= 3000
            tx.append(_t(annee, mois, 3, "PRELEVEMENT LOYER", "loyer", 3000, 0, solde))
            # Credit conso (parfois impaye)
            if mois in (3, 5):
                tx.append(_t(annee, mois, 5, "REJET PRELEVEMENT CREDIT CONSO INSUFFISANCE PROVISION", "credit", 0, 0, solde))
            else:
                solde -= 1800
                tx.append(_t(annee, mois, 5, "PRELEVEMENT CREDIT CONSO WAFASALAF", "credit", 1800, 0, solde))
            # Factures
            solde -= 400
            tx.append(_t(annee, mois, 8, "PAIEMENT FACTURE IAM INTERNET", "facture", 400, 0, solde))
            solde -= 300
            tx.append(_t(annee, mois, 10, "PAIEMENT FACTURE LYDEC ELECTRICITE", "facture", 300, 0, solde))
            # Retraits GAB frequents
            solde -= 500
            tx.append(_t(annee, mois, 12, "RETRAIT GAB AWB", "retrait", 500, 0, solde))
            solde -= 500
            tx.append(_t(annee, mois, 20, "RETRAIT GAB AWB", "retrait", 500, 0, solde))
            # Depenses courantes qui font plonger le solde
            solde -= 900
            tx.append(_t(annee, mois, 22, "PAIEMENT CARTE MARJANE", "facture", 900, 0, solde))
            # Commission pour solde negatif
            if solde < 0:
                solde -= 150
                tx.append(_t(annee, mois, 25, "COMMISSION DECOUVERT", "commission", 150, 0, solde))
        transactions[0] = tx

    elif client_id == "CLI002":
        # Scenario : domiciliation transferee vers BCP (credit immobilier)
        # AWB : salaire 3 premiers mois puis arret
        comptes.append({"banque": "AWB", "type_compte": "courant", "numero": "007780001281"})
        comptes.append({"banque": "BCP", "type_compte": "courant", "numero": "011560002345"})
        tx_awb = []
        tx_bcp = []
        solde_awb = 8000.0
        solde_bcp = 2000.0
        for i, (annee, mois) in enumerate(MOIS):
            if i < 3:
                # Salaire arrive encore sur AWB
                solde_awb += salaire
                tx_awb.append(_t(annee, mois, 2, "VIREMENT SALAIRE SOCIETE", "salaire", 0, salaire, solde_awb))
                solde_awb -= 2500
                tx_awb.append(_t(annee, mois, 5, "PRELEVEMENT LOYER", "loyer", 2500, 0, solde_awb))
                solde_awb -= 600
                tx_awb.append(_t(annee, mois, 8, "PAIEMENT FACTURE IAM", "facture", 600, 0, solde_awb))
                solde_awb -= 1500
                tx_awb.append(_t(annee, mois, 15, "RETRAIT GAB AWB", "retrait", 1500, 0, solde_awb))
                # BCP peu actif
                tx_bcp.append(_t(annee, mois, 10, "VIREMENT RECU DEPANNAGE", "virement_recu", 0, 500, solde_bcp + 500))
                solde_bcp += 500
            else:
                # Salaire transfere vers BCP + credit immobilier BCP
                solde_bcp += salaire
                tx_bcp.append(_t(annee, mois, 2, "VIREMENT SALAIRE SOCIETE", "salaire", 0, salaire, solde_bcp))
                solde_bcp -= 4500
                tx_bcp.append(_t(annee, mois, 5, "PRELEVEMENT CREDIT IMMOBILIER BCP", "credit", 4500, 0, solde_bcp))
                solde_bcp -= 700
                tx_bcp.append(_t(annee, mois, 8, "PAIEMENT FACTURE IAM", "facture", 700, 0, solde_bcp))
                # AWB devient dormant (juste quelques frais)
                solde_awb -= 50
                tx_awb.append(_t(annee, mois, 20, "COMMISSION TENUE DE COMPTE", "commission", 50, 0, solde_awb))
        transactions[0] = tx_awb
        transactions[1] = tx_bcp

    elif client_id == "CLI003":
        # Scenario : epargne transferee vers une autre banque
        # AWB courant + epargne AWB videe au mois 2 vers CIH
        comptes.append({"banque": "AWB", "type_compte": "courant", "numero": "007780001282"})
        comptes.append({"banque": "AWB", "type_compte": "epargne", "numero": "007780009911"})
        comptes.append({"banque": "CIH", "type_compte": "epargne", "numero": "230330056925"})
        tx_courant = []
        tx_epargne_awb = []
        tx_epargne_cih = []
        solde_courant = 3000.0
        solde_epargne_awb = 25000.0
        solde_epargne_cih = 0.0
        for i, (annee, mois) in enumerate(MOIS):
            solde_courant += salaire
            tx_courant.append(_t(annee, mois, 2, "VIREMENT SALAIRE SOCIETE", "salaire", 0, salaire, solde_courant))
            solde_courant -= 2200
            tx_courant.append(_t(annee, mois, 4, "PRELEVEMENT LOYER", "loyer", 2200, 0, solde_courant))
            solde_courant -= 500
            tx_courant.append(_t(annee, mois, 7, "PAIEMENT FACTURE INWI", "facture", 500, 0, solde_courant))
            solde_courant -= 1200
            tx_courant.append(_t(annee, mois, 12, "PAIEMENT SCOLARITE ECOLE", "facture", 1200, 0, solde_courant))
            solde_courant -= 800
            tx_courant.append(_t(annee, mois, 18, "RETRAIT GAB AWB", "retrait", 800, 0, solde_courant))
            if i == 1:
                # Transfert de l'epargne AWB vers CIH
                tx_epargne_awb.append(_t(annee, mois, 15, "VIREMENT SORTANT VERS CIH EPARGNE", "epargne", 25000, 0, 0))
                solde_epargne_awb = 0.0
                tx_epargne_cih.append(_t(annee, mois, 16, "VIREMENT RECU DE AWB", "epargne", 0, 25000, 25000))
                solde_epargne_cih = 25000.0
            elif i > 1:
                # Alimente l'epargne CIH
                solde_epargne_cih += 1000
                tx_epargne_cih.append(_t(annee, mois, 20, "VERSEMENT EPARGNE", "epargne", 0, 1000, solde_epargne_cih))
        transactions[0] = tx_courant
        transactions[1] = tx_epargne_awb
        transactions[2] = tx_epargne_cih

    elif client_id == "CLI004":
        # Scenario : sain, mais epargne chez CIH (pas d'epargne AWB)
        comptes.append({"banque": "AWB", "type_compte": "courant", "numero": "007780001283"})
        comptes.append({"banque": "CIH", "type_compte": "epargne", "numero": "230330056926"})
        tx_courant = []
        tx_epargne = []
        solde_courant = 10000.0
        solde_epargne = 40000.0
        for (annee, mois) in MOIS:
            solde_courant += salaire
            tx_courant.append(_t(annee, mois, 2, "VIREMENT SALAIRE SOCIETE", "salaire", 0, salaire, solde_courant))
            solde_courant -= 4000
            tx_courant.append(_t(annee, mois, 5, "PRELEVEMENT LOYER", "loyer", 4000, 0, solde_courant))
            solde_courant -= 800
            tx_courant.append(_t(annee, mois, 8, "PAIEMENT FACTURE IAM FIBRE", "facture", 800, 0, solde_courant))
            solde_courant -= 400
            tx_courant.append(_t(annee, mois, 10, "PAIEMENT NETFLIX SPOTIFY", "facture", 400, 0, solde_courant))
            solde_courant -= 2000
            tx_courant.append(_t(annee, mois, 15, "RETRAIT GAB AWB", "retrait", 2000, 0, solde_courant))
            # Epargne mensuelle vers CIH
            solde_courant -= 3000
            tx_courant.append(_t(annee, mois, 25, "VIREMENT SORTANT VERS CIH EPARGNE", "epargne", 3000, 0, solde_courant))
            solde_epargne += 3000
            tx_epargne.append(_t(annee, mois, 26, "VERSEMENT EPARGNE", "epargne", 0, 3000, solde_epargne))
        transactions[0] = tx_courant
        transactions[1] = tx_epargne

    elif client_id == "CLI005":
        # Scenario : multi-credits, taux endettement eleve, aucune capacite epargne
        comptes.append({"banque": "AWB", "type_compte": "courant", "numero": "007780001284"})
        tx = []
        solde = 4000.0
        for (annee, mois) in MOIS:
            solde += salaire
            tx.append(_t(annee, mois, 2, "VIREMENT SALAIRE SOCIETE", "salaire", 0, salaire, solde))
            # Trois credits differents
            solde -= 2500
            tx.append(_t(annee, mois, 4, "PRELEVEMENT CREDIT AUTO WAFASALAF", "credit", 2500, 0, solde))
            solde -= 1500
            tx.append(_t(annee, mois, 5, "PRELEVEMENT CREDIT CONSO SALAFIN", "credit", 1500, 0, solde))
            solde -= 1200
            tx.append(_t(annee, mois, 6, "PRELEVEMENT CREDIT ELECTROMENAGER", "credit", 1200, 0, solde))
            # Loyer
            solde -= 2500
            tx.append(_t(annee, mois, 8, "PRELEVEMENT LOYER", "loyer", 2500, 0, solde))
            # Factures
            solde -= 500
            tx.append(_t(annee, mois, 12, "PAIEMENT FACTURE ORANGE", "facture", 500, 0, solde))
            # Retrait du reste
            reste = max(solde - 200, 0)
            if reste > 0:
                solde -= reste
                tx.append(_t(annee, mois, 20, "RETRAIT GAB AWB", "retrait", reste, 0, solde))
        transactions[0] = tx

    elif client_id == "CLI006":
        # Scenario : tres sain, salaire eleve, epargne AWB reguliere
        comptes.append({"banque": "AWB", "type_compte": "courant", "numero": "007780001285"})
        comptes.append({"banque": "AWB", "type_compte": "epargne", "numero": "007780009912"})
        tx_courant = []
        tx_epargne = []
        solde_courant = 15000.0
        solde_epargne = 80000.0
        for (annee, mois) in MOIS:
            solde_courant += salaire
            tx_courant.append(_t(annee, mois, 2, "VIREMENT SALAIRE SOCIETE", "salaire", 0, salaire, solde_courant))
            solde_courant -= 6000
            tx_courant.append(_t(annee, mois, 5, "PRELEVEMENT CREDIT IMMOBILIER AWB MIFTAH", "credit", 6000, 0, solde_courant))
            solde_courant -= 1000
            tx_courant.append(_t(annee, mois, 8, "PAIEMENT FACTURE IAM FIBRE", "facture", 1000, 0, solde_courant))
            solde_courant -= 1500
            tx_courant.append(_t(annee, mois, 12, "PAIEMENT SCOLARITE ECOLE", "facture", 1500, 0, solde_courant))
            solde_courant -= 2000
            tx_courant.append(_t(annee, mois, 15, "RETRAIT GAB AWB", "retrait", 2000, 0, solde_courant))
            # Epargne mensuelle AWB
            solde_courant -= 5000
            tx_courant.append(_t(annee, mois, 25, "VIREMENT VERS COMPTE EPARGNE AWB", "epargne", 5000, 0, solde_courant))
            solde_epargne += 5000
            tx_epargne.append(_t(annee, mois, 26, "VERSEMENT EPARGNE", "epargne", 0, 5000, solde_epargne))
        transactions[0] = tx_courant
        transactions[1] = tx_epargne

    return comptes, transactions


def _t(annee, mois, jour, libelle, categorie, debit, credit, solde_apres):
    """Cree un dict transaction."""
    d = date_dans_mois(annee, mois, jour)
    return {
        "date_operation": d,
        "date_valeur": d,
        "libelle": libelle,
        "categorie": categorie,
        "debit": Decimal(str(round(debit, 2))),
        "credit": Decimal(str(round(credit, 2))),
        "solde_apres": Decimal(str(round(solde_apres, 2)))
    }


async def generer():
    async with AsyncSessionLocal() as session:
        # Nettoyage des anciennes donnees comptes/transactions
        await session.execute(delete(Transaction))
        await session.execute(delete(Compte))
        await session.execute(delete(Client))
        await session.commit()

        for client_id, infos in CLIENTS.items():
            session.add(Client(
                client_id=client_id,
                nom=infos["nom"],
                prenom=infos["prenom"],
                salaire=infos["salaire"],
                email=infos["email"]
            ))
        await session.flush()

        for client_id, infos in CLIENTS.items():
            comptes, transactions = generer_transactions_client(client_id, infos["salaire"])

            comptes_crees = []
            for c in comptes:
                # Solde actuel = dernier solde_apres des transactions de ce compte
                idx = comptes.index(c)
                tx_list = transactions.get(idx, [])
                solde_final = tx_list[-1]["solde_apres"] if tx_list else Decimal("0")

                compte = Compte(
                    client_id=client_id,
                    banque=c["banque"],
                    type_compte=c["type_compte"],
                    numero_compte=c["numero"],
                    solde_actuel=solde_final
                )
                session.add(compte)
                await session.flush()  # pour obtenir l'id
                comptes_crees.append(compte)

            # Ajout des transactions
            for idx, compte in enumerate(comptes_crees):
                for t in transactions.get(idx, []):
                    transaction = Transaction(
                        compte_id=compte.id,
                        date_operation=t["date_operation"],
                        date_valeur=t["date_valeur"],
                        libelle=t["libelle"],
                        categorie=t["categorie"],
                        debit=t["debit"],
                        credit=t["credit"],
                        solde_apres=t["solde_apres"]
                    )
                    session.add(transaction)

            print(f"{client_id} ({infos['prenom']} {infos['nom']}) : "
                  f"{len(comptes_crees)} compte(s), "
                  f"{sum(len(v) for v in transactions.values())} transactions")

        await session.commit()
        print("\nGeneration terminee avec succes.")


if __name__ == "__main__":
    asyncio.run(generer())