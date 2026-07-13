from datetime import datetime

def envoyer_mail_client(client_id: str, mail: str, email_client: str = None) -> dict:
    """
    Simule l'envoi du mail au client.
    En production, remplacer par un vrai envoi SMTP.
    """
    print("=" * 60)
    print(f"MAIL ENVOYÉ AU CLIENT {client_id}")
    print(f"Date : {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"Destinataire : {email_client or 'email non renseigné'}")
    print("-" * 60)
    print(mail)
    print("=" * 60)

    return {
        "statut": "mail_envoye",
        "client_id": client_id,
        "date_envoi": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    }