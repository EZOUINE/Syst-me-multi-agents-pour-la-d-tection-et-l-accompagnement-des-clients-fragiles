from database.db import AsyncSessionLocal
from database.crud import get_latest_rapport, update_rapport_decision
from mcp_server.tools.email_service import envoyer_mail_client


async def get_rapport_financier(client_id: str) -> dict:
    """
    Récupère le dernier rapport financier d'un client depuis PostgreSQL
    """
    async with AsyncSessionLocal() as session:
        rapport = await get_latest_rapport(session, client_id)
        if not rapport:
            return {"erreur": f"Aucun rapport trouvé pour {client_id}"}
        return {
            "client_id": rapport.client_id,
            "rapport": rapport.rapport,
            "mail": rapport.mail,
            "statut": rapport.statut
        }


async def valider_notification(
    client_id: str,
    conseiller_nom: str,
    decision: str,
    motif_refus: str = ""
) -> dict:
    """
    Le conseiller valide ou refuse l'envoi du mail au client
    """
    async with AsyncSessionLocal() as session:
        rapport = await update_rapport_decision(
            session, client_id, decision, conseiller_nom, motif_refus
        )
        if not rapport:
            return {"erreur": f"Aucun rapport trouvé pour {client_id}"}

        # Si validé → envoyer le mail au client
        if decision == "valide":
            resultat_envoi = envoyer_mail_client(client_id, rapport.mail)
            return {
                "statut": "mail_envoye",
                "client_id": client_id,
                "decision": decision,
                "envoi": resultat_envoi
            }

    return {
        "statut": "validation_ok",
        "client_id": client_id,
        "decision": decision
    }