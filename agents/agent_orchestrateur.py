from langchain_openai import ChatOpenAI
from langchain_core.messages import HumanMessage, SystemMessage, ToolMessage
from mcp_server.tools.tools_orchestrateur import (
    appeler_agent_analyse,
    appeler_agent_financier,
    appeler_agent_service_client
)
from config import OPENAI_API_KEY, MODEL_NAME
import json

llm = ChatOpenAI(
    model=MODEL_NAME, 
    api_key=OPENAI_API_KEY,
    temperature=0,
    model_kwargs={"parallel_tool_calls": False}
)
tools_orchestrateur = [
    appeler_agent_financier,
    appeler_agent_analyse,
    appeler_agent_service_client
]
llm = llm.bind_tools(tools_orchestrateur)

SYSTEM_PROMPT = """
Tu es l'orchestrateur du système de détection des clients fragiles d'Attijariwafa Bank.
Ton objectif : coordonner l'analyse complète d'un client fragile en utilisant
les agents spécialisés disponibles.
Tu as accès à des tools — utilise-les librement pour atteindre ton objectif.
Retourne UNIQUEMENT un JSON valide avec cette structure :
{
    "client_id": "",
    "score_fragilite": 0,
    "niveau_risque": "",
    "triggers_detectes": [],
    "rapport": "",
    "mail": "",
    "statut": "",
    "conseiller": "",
    "decision": ""
}
"""

async def run_orchestrateur(client_id: str, conseiller_nom: str, motif_refus: str = "") -> dict:
    if motif_refus:
        instruction = (
            f"Le conseiller {conseiller_nom} a refuse le dossier du client {client_id}. "
            f"Motif : {motif_refus}. "
            f"Relance l'analyse complete en tenant compte de ce motif : "
            f"appelle appeler_agent_analyse avec le motif_refus, puis appeler_agent_financier, "
            f"puis appeler_agent_service_client."
        )
    else:
        instruction = (
            f"Effectue l'analyse complete du client {client_id} et prepare les "
            f"recommandations pour le conseiller {conseiller_nom}"
        )

    messages = [
        SystemMessage(content=SYSTEM_PROMPT),
        HumanMessage(content=instruction)
    ]
    while True:
        response = await llm.ainvoke(messages)
        messages.append(response)

        if not response.tool_calls:
            content = response.content
            content = content.replace("```json", "").replace("```", "").strip()
            try:
                return json.loads(content)
            except json.JSONDecodeError:
                return {
                    "client_id": client_id,
                    "score_fragilite": 0,
                    "niveau_risque": "Erreur",
                    "triggers_detectes": [],
                    "rapport": "Erreur",
                    "mail": "Erreur",
                    "statut": "Erreur",
                    "conseiller": "Erreur",
                    "decision": "Erreur"
                }

        for tool_call in response.tool_calls:
            tool_name = tool_call["name"]
            tool_args = tool_call["args"]
            tool_map = {t.name: t for t in tools_orchestrateur}
            if tool_name in tool_map:
                result = await tool_map[tool_name].ainvoke(tool_args)
                messages.append(ToolMessage(
                    content=json.dumps(result),
                    tool_call_id=tool_call["id"]
                ))