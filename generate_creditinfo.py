"""
Genere les donnees Creditinfo (bureau de credit central Bank Al-Maghrib).
Represente les engagements de credit de chaque client dans tous les etablissements.
Lancer avec : python generate_creditinfo.py
"""
import asyncio
from datetime import datetime
from decimal import Decimal
from database.db import AsyncSessionLocal
from database.models import CreditInfo
from sqlalchemy import delete


CREDITS = {
    "CLI001": [
        {"etablissement": "Wafasalaf", "type_credit": "conso", "montant_initial": 60000,
         "capital_restant_du": 42000, "mensualite": 1800, "date_debut": datetime(2024, 6, 1),
         "statut": "contentieux", "nb_impayes": 3},
    ],
    "CLI002": [
        {"etablissement": "BCP", "type_credit": "immobilier", "montant_initial": 800000,
         "capital_restant_du": 760000, "mensualite": 4500, "date_debut": datetime(2026, 3, 1),
         "statut": "en_cours", "nb_impayes": 0},
    ],
    "CLI003": [],
    "CLI004": [],
    "CLI005": [
        {"etablissement": "Wafasalaf", "type_credit": "auto", "montant_initial": 150000,
         "capital_restant_du": 90000, "mensualite": 2500, "date_debut": datetime(2024, 1, 1),
         "statut": "en_cours", "nb_impayes": 0},
        {"etablissement": "Salafin", "type_credit": "conso", "montant_initial": 50000,
         "capital_restant_du": 30000, "mensualite": 1500, "date_debut": datetime(2024, 9, 1),
         "statut": "en_cours", "nb_impayes": 0},
        {"etablissement": "Sofac", "type_credit": "revolving", "montant_initial": 30000,
         "capital_restant_du": 20000, "mensualite": 1200, "date_debut": datetime(2025, 3, 1),
         "statut": "en_cours", "nb_impayes": 1},
    ],
    "CLI006": [
        {"etablissement": "AWB", "type_credit": "immobilier", "montant_initial": 1200000,
         "capital_restant_du": 950000, "mensualite": 6000, "date_debut": datetime(2022, 1, 1),
         "statut": "en_cours", "nb_impayes": 0},
    ],
}


async def generer():
    async with AsyncSessionLocal() as session:
        await session.execute(delete(CreditInfo))
        await session.commit()

        for client_id, credits in CREDITS.items():
            for c in credits:
                credit = CreditInfo(
                    client_id=client_id,
                    etablissement=c["etablissement"],
                    type_credit=c["type_credit"],
                    montant_initial=Decimal(str(c["montant_initial"])),
                    capital_restant_du=Decimal(str(c["capital_restant_du"])),
                    mensualite=Decimal(str(c["mensualite"])),
                    date_debut=c["date_debut"],
                    statut=c["statut"],
                    nb_impayes=c["nb_impayes"]
                )
                session.add(credit)
            print(f"{client_id} : {len(credits)} credit(s) externe(s)")

        await session.commit()
        print("\nGeneration Creditinfo terminee.")


if __name__ == "__main__":
    asyncio.run(generer())