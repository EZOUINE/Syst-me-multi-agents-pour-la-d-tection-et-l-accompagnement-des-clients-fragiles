from langchain_openai import ChatOpenAI
from langchain_core.messages import SystemMessage, HumanMessage,ToolMessage
from mcp_server.client import mcp_session
from langchain_mcp_adapters.tools import load_mcp_tools
from config import OPENAI_API_KEY, MODEL_NAME
from evaluators.evaluateur import evaluer_agent
import json
import asyncio

llm = ChatOpenAI(
    model = MODEL_NAME,
    api_key = OPENAI_API_KEY,
    temperature = 0,
    model_kwargs={"parallel_tool_calls": False})

TOOLS_SERVICE_CLIENT = [
    "valider_notification"
]

SYSTEM_PROMPT = """
Tu es l'agent service client du système de détection des clients fragiles d'Attijariwafa Bank.
Ton objectif est de récupérer le rapport financier et le mail rédigés par l'agent financier, et de les présenter au conseiller pour validation.
Tu ne prends AUCUNE décision de validation — c'est le conseiller humain qui validera ou refusera via l'interface.
Tu as accès à des tools — utilise-les librement pour atteindre ton objectif.
Retourne UNIQUEMENT un JSON valide avec cette structure :
{
    "client_id": "",
    "rapport": "",
    "mail": "",
    "statut": "en_attente_validation",
    "conseiller": "",
    "decision": "en_attente"
}
"""
async def run_service_client(
        client_id : str,
        conseiller_nom : str,
        max_tentatives : int=3)-> dict:
    async with mcp_session() as session:
        all_tools = await load_mcp_tools(session)
        tools = [t for t in all_tools if t.name in TOOLS_SERVICE_CLIENT]
        llm_with_tools = llm.bind_tools(tools)

        tentative = 0
        result = {}
        messages = [
            SystemMessage(content=SYSTEM_PROMPT),
            HumanMessage(content=f"Récupère le rapport et le mail du client {client_id} et présente-les au conseiller {conseiller_nom} pour validation")
        ]
        while tentative < max_tentatives :
            tentative += 1
            while True:
                response =await llm_with_tools.ainvoke(messages)
                messages.append(response)

                if not response.tool_calls:
                    content= response.content
                    content = content.replace("```json", "").replace("```", "").strip()
                    if not content:  
                        result = {
                            "client_id": client_id,
                            "rapport": "Aucune réponse générée",
                            "mail": "Aucune réponse générée",
                            "statut": "erreur",
                            "conseiller":conseiller_nom,
                            "decision":"non_traitee"
                        }
                    try:
                        result= json.loads(content)
                    except json.JSONDecodeError:
                        result= {
                            "client_id": client_id,
                            "rapport": "Erreur lors de la récupération du rapport",
                            "mail": "Erreur lors de la récupération du mail",
                            "statut": "erreur",
                            "conseiller": conseiller_nom,
                            "decision": "non_traitee"
                        }
                    break
                for tool_call in response.tool_calls:
                    tool_name = tool_call["name"]
                    tool_args = tool_call["args"]
                    
                    tool_map = {t.name: t for t in tools}
                    if tool_name in tool_map:
                        tool_result= await tool_map[tool_name].ainvoke(tool_args)
                        messages.append(ToolMessage(
                            content = json.dumps(tool_result, ensure_ascii=False),
                            tool_call_id= tool_call["id"]
                        ))
            evaluation = await asyncio.to_thread(evaluer_agent,result, messages,"service_client")
            if evaluation["statut"] == "VALIDE":
                result["evaluation"] = evaluation
                return result
            else : 
                messages.append(HumanMessage(
                    content=f"Tentative {tentative} insuffisante. Réessaie en corrigeant : {evaluation['commentaire'] } "
                    ))  
        result["evaluation"] = evaluation                                                                                        
        return result

                        

                        