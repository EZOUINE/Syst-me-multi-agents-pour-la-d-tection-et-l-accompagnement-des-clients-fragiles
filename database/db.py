from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from sqlalchemy.orm import sessionmaker, declarative_base
import os
from dotenv import load_dotenv

load_dotenv()

DATABASE_URL = os.getenv("DATABASE_URL")
#engine — la connexion technique à PostgreSQL
engine = create_async_engine(DATABASE_URL, echo=False)
#AsyncSessionLocal — fabrique de sessions pour exécuter des requêtes
AsyncSessionLocal = sessionmaker(
    engine, class_=AsyncSession, expire_on_commit=False
)
#Base — classe de base dont héritent tous nos modèles (tables)
Base = declarative_base()
#get_session() — fonction qu'on utilisera pour obtenir une session à chaque requête
async def get_session():
    async with AsyncSessionLocal() as session:
        yield session