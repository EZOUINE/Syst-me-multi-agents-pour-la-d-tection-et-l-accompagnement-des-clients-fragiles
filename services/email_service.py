import smtplib
import logging
from email.message import EmailMessage

logger = logging.getLogger(__name__)

# En developpement : MailHog capture le courrier sans le transmettre.
# En production : relais SMTP interne de la banque.
SMTP_HOTE = "localhost"
SMTP_PORT = 1025
EXPEDITEUR = "accompagnement@attijariwafa.ma"


def envoyer_courrier(destinataire: str, objet: str, corps: str) -> dict:
    """
    Transmet le courrier d'accompagnement au client.
    Retourne le resultat de l'envoi sans lever d'exception : l'echec d'un envoi
    ne doit pas invalider la decision du conseiller, deja enregistree.
    """
    if not destinataire:
        logger.warning("Aucune adresse pour ce client, courrier non envoye")
        return {"envoye": False, "motif": "adresse absente"}

    message = EmailMessage()
    message["From"] = EXPEDITEUR
    message["To"] = destinataire
    message["Subject"] = objet
    message.set_content(corps)

    try:
        with smtplib.SMTP(SMTP_HOTE, SMTP_PORT, timeout=10) as serveur:
            serveur.send_message(message)
        logger.info(f"Courrier transmis a {destinataire}")
        return {"envoye": True, "destinataire": destinataire}

    except Exception as e:
        logger.error(f"Echec de l'envoi a {destinataire} : {type(e).__name__} : {e}")
        return {"envoye": False, "motif": str(e)}