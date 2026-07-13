from langchain_core.tools import tool

@tool
async def appeler_agent_analyse(client_id: str, motif_refus: str = "") -> dict:
    """
    Appelle l'agent analyse pour analyser la fragilite du client.
    Utilise ce tool en premier pour recuperer le score et les triggers.
    Si un motif de refus est fourni, l'agent reanalyse en tenant compte du retour du conseiller.
    """
    from agents.agent_analyse import run_analyse
    return await run_analyse(client_id, motif_refus)

@tool
async def appeler_agent_financier(client_id: str)->dict:
    """
    Appelle l'agent financier pour générer le rapport et le mail.
    Utilise ce tool après l'agent orchestrateur.
    """
    from agents.agent_financier import run_financier
    return await run_financier(client_id)

@tool
async def appeler_agent_service_client(client_id: str, conseiller_nom: str)->dict:
    """
    Appelle l'agent service client pour présenter le rapport au conseiller.
    Utilise ce tool en dernier.
    """
    from agents.agent_service_client import run_service_client
    return await run_service_client(client_id, conseiller_nom)