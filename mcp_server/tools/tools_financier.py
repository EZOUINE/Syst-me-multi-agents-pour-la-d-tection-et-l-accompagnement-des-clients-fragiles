import os
import json
from database.db import AsyncSessionLocal
from database.crud import (
    get_latest_analyse,
    get_client_by_id,
    save_rapport as save_rapport_db
)

BASE_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

LIBELLES = {
    "solde_negatif": "Solde négatif",
    "decouvert_recurrent": "Découvert récurrent",
    "solde_faible_fin_mois": "Solde faible en fin de mois",
    "absence_salaire": "Absence de salaire",
    "domiciliation_transferee": "Domiciliation transférée vers une autre banque",
    "baisse_salaire": "Baisse de salaire",
    "credits_impayes": "Crédits impayés",
    "taux_endettement_eleve": "Taux d'endettement élevé",
    "multi_credits": "Multi-crédits",
    "absence_epargne": "Absence d'épargne AWB",
    "epargne_transferee": "Épargne transférée vers une autre banque",
    "aucune_capacite_epargne": "Aucune capacité d'épargne",
    "retraits_gab_excessifs": "Retraits GAB excessifs",
    "rejets_prelevements": "Rejets de prélèvements",
    "frais_bancaires_eleves": "Frais bancaires élevés",
    "incidents_paiement": "Incidents de paiement"
}

# Gravité de chaque signal — reprend la pondération du scoring.
# Sert à traiter l'urgence (dette, impayés) avant le confort (épargne, packs).
POIDS = {
    "credits_impayes": 30,
    "incidents_paiement": 25,
    "absence_salaire": 25,
    "decouvert_recurrent": 20,
    "domiciliation_transferee": 20,
    "taux_endettement_eleve": 20,
    "rejets_prelevements": 20,
    "solde_negatif": 15,
    "baisse_salaire": 15,
    "multi_credits": 15,
    "aucune_capacite_epargne": 15,
    "solde_faible_fin_mois": 10,
    "absence_epargne": 10,
    "epargne_transferee": 10,
    "retraits_gab_excessifs": 10,
    "frais_bancaires_eleves": 10
}


def _extraire_triggers(brut: str) -> list:
    """
    Les triggers sont stockés en JSON en base. Le format CSV reste accepté
    pour rester compatible avec les analyses antérieures.
    """
    if not brut:
        return []
    try:
        valeur = json.loads(brut)
        if isinstance(valeur, list):
            return [str(t).strip() for t in valeur if str(t).strip()]
    except json.JSONDecodeError:
        pass
    return [t.strip() for t in brut.split(",") if t.strip()]


async def get_analyse_financiere(client_id: str) -> dict:
    """
    Récupère la dernière analyse du client depuis PostgreSQL.
    """
    async with AsyncSessionLocal() as session:
        analyse = await get_latest_analyse(session, client_id)

    if not analyse:
        return {"erreur": f"Aucune analyse trouvée pour {client_id}"}

    return {
        "client_id": analyse.client_id,
        "score_fragilite": analyse.score_fragilite,
        "niveau_risque": analyse.niveau_risque,
        "triggers_detectes": _extraire_triggers(analyse.triggers_detectes)
    }


def get_produits_par_triggers(triggers_detectes: str) -> list:
    """
    Récupère les produits AWB adaptés aux signaux détectés, sans doublon.
    Les signaux les plus graves sont traités en premier, et la liste est limitée
    à 4 produits : au-delà, le courrier ressemble à un catalogue.
    """
    chemin = os.path.join(BASE_DIR, 'rag', 'products.json')
    with open(chemin, 'r', encoding='utf-8') as f:
        products = json.load(f)

    triggers = [t.strip() for t in triggers_detectes.split(',') if t.strip()]
    triggers.sort(key=lambda t: POIDS.get(t, 0), reverse=True)

    vus = set()
    produits_recommandes = []
    for trigger in triggers:
        for produit in products.get(trigger, []):
            if produit["nom"] not in vus:
                vus.add(produit["nom"])
                produits_recommandes.append(produit)

    return produits_recommandes[:4]


async def generer_rapport_financier(client_id: str) -> dict:
    """
    Génère le rapport financier à partir de l'analyse enregistrée en base.
    Les signaux viennent de l'analyse, jamais du modèle de langage.
    """
    async with AsyncSessionLocal() as session:
        client = await get_client_by_id(session, client_id)
        analyse = await get_latest_analyse(session, client_id)

    if not client or not analyse:
        return {"erreur": f"Analyse introuvable pour {client_id}"}

    triggers = _extraire_triggers(analyse.triggers_detectes)
    triggers.sort(key=lambda t: POIDS.get(t, 0), reverse=True)

    if triggers:
        lignes_anomalies = "\n".join(f"  - {LIBELLES.get(t, t)}" for t in triggers)
    else:
        lignes_anomalies = "  Aucune anomalie détectée. Situation financière saine."

    rapport = f"""Client : {client.prenom} {client.nom} ({client.client_id})
Score de fragilité : {analyse.score_fragilite}/100
Niveau de risque : {analyse.niveau_risque}

Anomalies détectées ({len(triggers)}) :
{lignes_anomalies}"""

    produits = get_produits_par_triggers(",".join(triggers)) if triggers else []

    return {
        "rapport": rapport,
        "triggers_detectes": triggers,
        "produits_recommandes": produits
    }


async def rediger_mail(
    client_id: str,
    produits: str,
    score: int = 0,
    niveau_risque: str = ""
) -> dict:
    """
    Rédige le courrier d'accompagnement adressé au client fragile.
    Un client sans signal de fragilite ne recoit aucun courrier : le tool
    refuse d'en produire un, quelle que soit la demande du modele.
    """
    async with AsyncSessionLocal() as session:
        client = await get_client_by_id(session, client_id)
        analyse = await get_latest_analyse(session, client_id)

    if not client:
        return {"erreur": f"Client {client_id} introuvable"}
    triggers = _extraire_triggers(analyse.triggers_detectes) if analyse else []

    # Garde-fou : aucun signal, aucun courrier. La regle est appliquee par le code,
    # non confiee au jugement du modele.
    if not triggers:
        return {
            "mail": "",
            "statut": "aucun_courrier_requis",
            "motif": "Client sain, aucun accompagnement necessaire"
        }
    liste_produits = "\n".join(
        f"    - {p.strip()}" for p in produits.split(",") if p.strip()
    )
    if not liste_produits:
        return {
            "mail": "",
            "statut": "aucun_courrier_requis",
            "motif": "Aucun produit adapte, courrier non genere"
        }

    mail = f"""Objet : Accompagnement personnalisé - Attijariwafa bank

Madame, Monsieur {client.prenom} {client.nom},

Nous espérons que vous allez bien.

Certaines périodes peuvent être financièrement plus complexes que d'autres, et cela
peut peser sur la gestion de vos engagements. Chez Attijariwafa bank, nous accordons
une grande importance à l'accompagnement de nos clients, avec écoute et bienveillance.

Plusieurs solutions peuvent être envisagées pour vous aider à retrouver une situation
plus confortable, adaptée à vos capacités actuelles :

{liste_produits}

Notre objectif est de construire avec vous une solution durable, tout en préservant
notre relation de confiance. Nous vous invitons à nous contacter afin d'échanger en
toute confidentialité sur votre situation.

Nous restons à votre entière disposition.

Cordialement,

Attijariwafa bank"""

    return {
        "mail": mail,
        "statut": "en_attente_validation"
    }


async def save_rapport(
    client_id: str,
    rapport: str,
    mail: str
) -> dict:
    """
    Enregistre le rapport et le courrier dans PostgreSQL.
    """
    async with AsyncSessionLocal() as session:
        await save_rapport_db(session, client_id, rapport, mail)

    return {
        "statut": "sauvegarde_ok",
        "client_id": client_id
    }