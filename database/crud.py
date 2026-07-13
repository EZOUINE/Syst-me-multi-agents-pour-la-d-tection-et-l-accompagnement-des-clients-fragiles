from sqlalchemy import select, delete
from sqlalchemy.ext.asyncio import AsyncSession
from database.models import Client, Analyse, Rapport, Compte, Transaction, CreditInfo, JournalAudit
from datetime import datetime

# ── CLIENTS ──────────────────────────────────────────
async def get_client_by_id(session: AsyncSession, client_id: str):
    result = await session.execute(
        select(Client).where(Client.client_id == client_id)
    )
    return result.scalar_one_or_none()

async def get_all_clients(session: AsyncSession):
    result = await session.execute(select(Client))
    return result.scalars().all()

# ── COMPTES ──────────────────────────────────────────
async def get_comptes_by_client(session: AsyncSession, client_id: str):
    result = await session.execute(
        select(Compte).where(Compte.client_id == client_id)
    )
    return result.scalars().all()

async def get_comptes_awb(session: AsyncSession, client_id: str):
    result = await session.execute(
        select(Compte).where(
            Compte.client_id == client_id,
            Compte.banque == "AWB"
        )
    )
    return result.scalars().all()

# ── TRANSACTIONS ─────────────────────────────────────
async def get_transactions_by_compte(session: AsyncSession, compte_id: int):
    result = await session.execute(
        select(Transaction)
        .where(Transaction.compte_id == compte_id)
        .order_by(Transaction.date_operation)
    )
    return result.scalars().all()

# ── CREDITINFO ───────────────────────────────────────
async def get_creditinfo_by_client(session: AsyncSession, client_id: str):
    result = await session.execute(
        select(CreditInfo).where(CreditInfo.client_id == client_id)
    )
    return result.scalars().all()

# ── ANALYSES ─────────────────────────────────────────
async def save_analyse(
    session: AsyncSession,
    client_id: str,
    score: int,
    niveau_risque: str,
    triggers: str
):
    analyse = Analyse(
        client_id=client_id,
        score_fragilite=score,
        niveau_risque=niveau_risque,
        triggers_detectes=triggers
    )
    session.add(analyse)
    await session.commit()
    return analyse

async def get_latest_analyse(session: AsyncSession, client_id: str):
    result = await session.execute(
        select(Analyse)
        .where(Analyse.client_id == client_id)
        .order_by(Analyse.date_analyse.desc())
    )
    return result.scalars().first()

async def get_all_analyses(session: AsyncSession):
    result = await session.execute(select(Analyse))
    return result.scalars().all()


# ── RAPPORTS ─────────────────────────────────────────
async def save_rapport(
    session: AsyncSession,
    client_id: str,
    rapport: str,
    mail: str
):
    await session.execute(
        delete(Rapport).where(
            Rapport.client_id == client_id,
            Rapport.statut == "en_attente_validation"
        )
    )
    rapport_obj = Rapport(
        client_id=client_id,
        rapport=rapport,
        mail=mail
    )
    session.add(rapport_obj)
    await session.commit()
    return rapport_obj

async def get_latest_rapport(session: AsyncSession, client_id: str):
    result = await session.execute(
        select(Rapport)
        .where(Rapport.client_id == client_id)
        .order_by(Rapport.date_creation.desc())
    )
    return result.scalars().first()

async def get_all_rapports(session: AsyncSession):
    result = await session.execute(select(Rapport))
    return result.scalars().all()

async def update_rapport_decision(
    session: AsyncSession,
    client_id: str,
    decision: str,
    conseiller_nom: str,
    motif_refus: str = ""
):
    rapport = await get_latest_rapport(session, client_id)
    if rapport:
        rapport.decision = decision
        rapport.statut = "valide" if decision == "valide" else "refuse"
        rapport.conseiller = conseiller_nom
        rapport.motif_refus = motif_refus
        rapport.date_validation = datetime.now()
        await session.commit()
    return rapport
async def regulariser_impayes(session: AsyncSession, client_id: str) -> int:
    """
    Le conseiller atteste que le client a regularise ses impayes.
    Met a jour Creditinfo en consequence. Retourne le nombre de credits corriges.
    """
    result = await session.execute(
        select(CreditInfo).where(CreditInfo.client_id == client_id)
    )
    credits = result.scalars().all()

    corriges = 0
    for c in credits:
        if c.statut in ("impaye", "contentieux") or (c.nb_impayes or 0) > 0:
            c.statut = "en_cours"
            c.nb_impayes = 0
            corriges += 1

    await session.commit()
    return corriges


async def solder_credits(session: AsyncSession, client_id: str) -> int:
    """
    Le conseiller atteste que le client a solde ses credits a la consommation.
    Les credits immobiliers sont conserves : ils ne se soldent pas en un mois.
    """
    result = await session.execute(
        select(CreditInfo).where(CreditInfo.client_id == client_id)
    )
    credits = result.scalars().all()

    soldes = 0
    for c in credits:
        if c.type_credit != "immobilier":
            await session.delete(c)
            soldes += 1

    await session.commit()
    return soldes
async def journaliser(
    session: AsyncSession,
    utilisateur: str,
    action: str,
    client_id: str,
    details: str = None
):
    """
    Trace une decision humaine engageant la banque.
    Trois actions sont journalisees : validation d'un courrier, refus d'un dossier,
    et correction des donnees Creditinfo.
    """
    session.add(JournalAudit(
        utilisateur=utilisateur,
        action=action,
        client_id=client_id,
        details=details
    ))
    await session.commit()


async def get_journal(session: AsyncSession, limite: int = 100):
    result = await session.execute(
        select(JournalAudit)
        .order_by(JournalAudit.horodatage.desc())
        .limit(limite)
    )
    return result.scalars().all()
async def get_dernier_rapport(session: AsyncSession, client_id: str):
    """
    Recupere le rapport le plus recent d'un client, celui que le conseiller valide.
    """
    result = await session.execute(
        select(Rapport)
        .where(Rapport.client_id == client_id)
        .order_by(Rapport.id.desc())
        .limit(1)
    )
    return result.scalar_one_or_none()