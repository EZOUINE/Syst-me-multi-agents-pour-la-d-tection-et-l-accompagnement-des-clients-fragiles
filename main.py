from security import verifier_token, exiger_role
from fastapi import Depends
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from rag.embeddings import initialiser_rag
from contextlib import asynccontextmanager
from database.init_db import init_db
from database.db import AsyncSessionLocal
from database.crud import get_all_clients, get_all_analyses, get_all_rapports
import uvicorn

@asynccontextmanager
async def lifespan(app: FastAPI): 
    initialiser_rag() 
    await init_db()
    yield

# --- Service agent Python (port 8000) ---
# Spring Boot proxifie /analyser et /valider vers ce service.
# Tous les autres endpoints sont gérés par Spring Boot (port 8080).

app = FastAPI(title="Agent Service AWB", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"]
)

@app.post("/analyser/{client_id}")
async def analyser(client_id: str, conseiller_nom: str = "Conseiller AWB",
                   user=Depends(exiger_role("admin"))):
    from agents.agent_orchestrateur import run_orchestrateur
    return await run_orchestrateur(client_id, conseiller_nom)

@app.get("/clients")
async def get_clients(user=Depends(verifier_token)):
    async with AsyncSessionLocal() as session:
        clients = await get_all_clients(session)
        return [
            {
                "client_id": c.client_id,
                "nom": c.nom,
                "prenom": c.prenom,
                "salaire": float(c.salaire),
                "solde": float(c.solde_actuel) if hasattr(c, 'solde_actuel') else 0,
                "montant_credits": 0,
                "compte_epargne": False
            }
            for c in clients
        ]
    
@app.get("/statistiques")
async def get_statistiques():
    async with AsyncSessionLocal() as session:
        clients = await get_all_clients(session)
        analyses = await get_all_analyses(session)
        rapports = await get_all_rapports(session)

    # Garde la dernière analyse par client
    dernieres_analyses = {}
    for a in analyses:
        dernieres_analyses[a.client_id] = a
    analyses_uniques = list(dernieres_analyses.values())

    return {
        "total_clients": len(clients),
        "critiques": len([a for a in analyses_uniques if a.niveau_risque == "CRITIQUE"]),
        "eleves": len([a for a in analyses_uniques if a.niveau_risque == "ELEVE"]),
        "moderes": len([a for a in analyses_uniques if a.niveau_risque == "MODERE"]),
        "faibles": len([a for a in analyses_uniques if a.niveau_risque == "FAIBLE"]),
        "en_attente_validation": len([r for r in rapports if r.statut == "en_attente_validation"]),
        "analyses_effectuees": len(analyses_uniques)
    }

@app.get("/historique/{client_id}")
async def get_historique(client_id: str):
    async with AsyncSessionLocal() as session:
        rapports = await get_all_rapports(session)
        return [
            {
                "client_id": r.client_id,
                "rapport": r.rapport,
                "mail": r.mail,
                "statut": r.statut,
                "conseiller": r.conseiller,
                "decision": r.decision,
                "date": r.date_creation.strftime("%Y-%m-%d %H:%M:%S") if r.date_creation else None
            }
            for r in rapports if r.client_id == client_id
        ]

@app.get("/historique_tous")
async def get_historique_tous():
    async with AsyncSessionLocal() as session:
        rapports = await get_all_rapports(session)
        return [
            {
                "client_id": r.client_id,
                "rapport": r.rapport,
                "mail": r.mail,
                "statut": r.statut,
                "conseiller": r.conseiller,
                "decision": r.decision,
                "motif_refus": r.motif_refus,
                "date": r.date_creation.strftime("%Y-%m-%d %H:%M:%S") if r.date_creation else None
            }
            for r in rapports
        ]

@app.post("/valider")
async def valider_mail(data: dict, user=Depends(exiger_role("conseiller"))):
    from mcp_server.tools.tools_service_client import valider_notification
    from database.crud import regulariser_impayes, solder_credits, journaliser

    conseiller = user.get("preferred_username", "inconnu")
    client_id = data["client_id"]
    decision = data["decision"]
    motif_refus = data.get("motif_refus", "")
    correction = data.get("correction", "aucune")

    resultat = await valider_notification(
        client_id=client_id,
        conseiller_nom=conseiller,
        decision=decision,
        motif_refus=motif_refus
    )

    if decision == "valide":
        from services.email_service import envoyer_courrier
        from database.crud import get_client_by_id, get_dernier_rapport

        async with AsyncSessionLocal() as session:
            client = await get_client_by_id(session, client_id)
            rapport = await get_dernier_rapport(session, client_id)

        envoi = {"envoye": False, "motif": "aucun courrier a envoyer"}

        # Un client sain ne recoit pas de courrier : le dossier est simplement clos.
        if rapport and rapport.mail and rapport.mail.strip():
            objet = "Accompagnement personnalisé - Attijariwafa bank"
            envoi = envoyer_courrier(client.email, objet, rapport.mail)

        async with AsyncSessionLocal() as session:
            await journaliser(
                session, conseiller, "dossier_valide", client_id,
                f"Courrier transmis à {client.email}" if envoi["envoye"]
                else f"Dossier clos sans envoi ({envoi['motif']})"
            )

        return {**resultat, "envoi": envoi}

    # Refus : on trace la contestation, puis toute correction de donnees
    correction_appliquee = None
    async with AsyncSessionLocal() as session:
        await journaliser(
            session, conseiller, "dossier_refuse", client_id,
            f"Motif : {motif_refus}"
        )

        if correction == "impayes_regularises":
            nb = await regulariser_impayes(session, client_id)
            correction_appliquee = f"{nb} crédit(s) régularisé(s)"
            await journaliser(
                session, conseiller, "creditinfo_corrige", client_id,
                f"Impayés déclarés régularisés — {correction_appliquee}. Motif : {motif_refus}"
            )

        elif correction == "credits_soldes":
            nb = await solder_credits(session, client_id)
            correction_appliquee = f"{nb} crédit(s) soldé(s) et retiré(s)"
            await journaliser(
                session, conseiller, "creditinfo_corrige", client_id,
                f"Crédits déclarés soldés — {correction_appliquee}. Motif : {motif_refus}"
            )

    from agents.agent_orchestrateur import run_orchestrateur
    nouveau_resultat = await run_orchestrateur(client_id, conseiller, motif_refus=motif_refus)

    return {
        "statut": "dossier_reanalyse",
        "client_id": client_id,
        "correction_appliquee": correction_appliquee,
        "nouveau_resultat": nouveau_resultat
    }

@app.get("/health")
async def health():
    return {"statut": "ok"} 

@app.get("/journal")
async def get_journal_audit(user=Depends(exiger_role("admin"))):
    from database.crud import get_journal

    async with AsyncSessionLocal() as session:
        entrees = await get_journal(session)
        return [
            {
                "horodatage": e.horodatage.strftime("%Y-%m-%d %H:%M:%S") if e.horodatage else None,
                "utilisateur": e.utilisateur,
                "action": e.action,
                "client_id": e.client_id,
                "details": e.details
            }
            for e in entrees
        ]

if __name__ == "__main__":
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
