from langchain_openai import ChatOpenAI
from langchain_core.messages import HumanMessage,SystemMessage,ToolMessage
from mcp_server.client import mcp_session
from langchain_mcp_adapters.tools import load_mcp_tools
from config import OPENAI_API_KEY,MODEL_NAME
from evaluators.evaluateur import evaluer_agent
import json
import asyncio

llm = ChatOpenAI(
    model = MODEL_NAME,
    api_key = OPENAI_API_KEY,
    temperature = 0,
    model_kwargs={"parallel_tool_calls": False}
)
TOOLS_FINANCIER= [
    "get_analyse_financiere",
    "get_produits_par_triggers",
    "generer_rapport_financier",
    "rediger_mail",
    "save_rapport"
]


SYSTEM_PROMPT = """
Tu es l'agent financier du systeme de detection des clients fragiles d'Attijariwafa Bank.
Ton objectif : a partir de l'analyse de fragilite du client, generer un rapport financier et, si le client presente des signes de fragilite, rediger un mail personnalise avec les produits AWB adaptes.

DEMARCHE a suivre dans l'ordre :
1. Recupere l'analyse du client avec get_analyse_financiere (tu obtiens le score, le niveau et les triggers_detectes)
2. Recupere les produits avec get_produits_par_triggers en passant les triggers separes par des virgules
3. Genere le rapport avec generer_rapport_financier(client_id) — ce tool recupere seul les triggers reels
4. Redige le courrier avec rediger_mail(client_id, produits) — passe les NOMS des produits separes par des virgules
5. Sauvegarde avec save_rapport(client_id, rapport, mail)
IMPORTANT :
- Si le client est sain (aucun trigger), le champ mail doit rester vide.
- Si le client a des triggers, le mail DOIT contenir les produits AWB concrets.

Retourne UNIQUEMENT un JSON valide avec cette structure :
{
 "client_id": "",
 "rapport": "",
 "mail": "",
 "statut": "en_attente_validation"
}
"""
async def run_financier(client_id : str, motif_refus: str="", max_tentatives : int = 3)->dict:
   
   async with mcp_session() as session:
        all_tools = await load_mcp_tools(session)
        tools = [t for t in all_tools if t.name in TOOLS_FINANCIER]
        llm_with_tools = llm.bind_tools(tools)
  
        tentative = 0
        result = {}
        if motif_refus:
            instruction = ( 
                f"Le conseiller a refusé le rapport et le mail pour le client {client_id}."
                f"Motif du refus : {motif_refus}."
                f"Génère un nouveau rapport financier et un nouveau mail en corrigeant selon ce motif."
            )
        else:
            instruction = f"Génère le rapport financier et le mail pour le client {client_id}"
        messages = [
            SystemMessage(content= SYSTEM_PROMPT),
            HumanMessage(content= instruction)
        ]
        while tentative < max_tentatives:
            tentative += 1
            while True:
                response = await llm_with_tools.ainvoke(messages)
                messages.append(response)

                if not response.tool_calls:
                    content= response.content
                    content = content.replace("```json", "").replace("```", "").strip()
                    if not content:
                        result = {
                            "client_id": client_id,
                            "rapport": "Aucune réponse générée",
                            "mail": "Aucune réponse générée",
                            "statut": "erreur"
                        }
                    else:
                        try:
                            result= json.loads(content)
                        except json.JSONDecodeError:
                            result= {
                                "client_id": client_id,
                                "rapport": "Erreur de format JSON",
                                "mail": "Erreur de format JSON",
                                "statut": "erreur"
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
            evaluation = await asyncio.to_thread(evaluer_agent,result, messages,"financier")
            if evaluation["statut"] == "VALIDE":
                result["evaluation"] = evaluation
                return result
            else : 
                messages.append(HumanMessage(
                    content=f"Tentative {tentative} insuffisante. Réessaie en corrigeant : {evaluation['commentaire'] } "
                    ))  
        result["evaluation"] = evaluation                                                                                        
        return result 

                        