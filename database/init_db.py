import asyncio
from database.db import engine, Base
from database.models import Client, Analyse, Rapport, Compte, Transaction, CreditInfo, JournalAudit


# Cette fonction crée automatiquement les tables si elles n'existent pas
async def init_db():
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    print("Base de données PostgreSQL initialisée")


if __name__ == "__main__":
    asyncio.run(init_db())