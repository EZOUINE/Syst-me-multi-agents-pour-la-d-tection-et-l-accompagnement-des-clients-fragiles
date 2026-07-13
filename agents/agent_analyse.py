from langchain_openai import ChatOpenAI
from langchain_core.messages import HumanMessage, SystemMessage, ToolMessage
from mcp_server.client import mcp_session
from langchain_mcp_adapters.tools import load_mcp_tools
from config import OPENAI_API_KEY, MODEL_NAME
from evaluators.evaluateur import evaluer_agent
import json
import asyncio

llm = ChatOpenAI(
    model=MODEL_NAME,
    api_key=OPENAI_API_KEY,
    temperature=0,
    model_kwargs={"parallel_tool_calls": False}
)

TOOLS_ANALYSE = [
    "get_comptes_client",
    "get_transactions_client",
    "calculer_indicateurs",
    "consulter_creditinfo",
    "detecter_triggers",
    "calculate_fragility_score",
    "save_analyse"
]

SYSTEM_PROMPT = """
Tu es l'agent analyse du systeme de detection des clients fragiles d'Attijariwafa Bank.

Ton objectif : analyser la situation financiere d'un client et determiner son niveau de fragilite.

DEMARCHE a suivre dans l'ordre :
1. Recupere la structure des comptes du client avec get_comptes_client
2. Recupere ses transactions AWB avec get_transactions_client
3. Calcule les indicateurs cles avec calculer_indicateurs
4. Consulte le bureau de credit central avec consulter_creditinfo
5. Detecte les triggers de fragilite avec detecter_triggers (ce tool applique des regles precises et retourne la liste exacte des triggers)
6. Calcule le score avec calculate_fragility_score en lui passant la liste des triggers obtenue a l'etape 5
7. Sauvegarde le resultat avec save_analyse

IMPORTANT :
- Utilise EXACTEMENT les triggers retournes par detecter_triggers. Ne les modifie pas, n'en ajoute pas, n'en retire pas.
- Le score et le niveau viennent de calculate_fragility_score.
- Les etapes 1 a 4 servent a comprendre le client, mais c'est detecter_triggers qui fait foi pour les triggers.

Tu as acces a des tools. Suis la demarche pour atteindre ton objectif.
Retourne UNIQUEMENT un JSON valide avec cette structure :
{
  "client_id": "",
  "score_fragilite": 0,
  "niveau_risque": "",
  "triggers_detectes": []
}
"""

async def run_analyse(client_id: str, motif_refus: str = "", max_tentatives: int = 3) -> dict:

    async with mcp_session() as session:
        all_tools = await load_mcp_tools(session)
        tools = [t for t in all_tools if t.name in TOOLS_ANALYSE]
        llm_with_tools = llm.bind_tools(tools)

        tentative = 0
        result = {}
        if motif_refus:
            instruction = (
                f"Le conseiller a refuse l'analyse du client {client_id}. "
                f"Motif du conseiller : {motif_refus}. "
                f"Refais l'analyse en tenant compte de ce retour. "
                f"Suis la demarche complete avec les tools, mais accorde une attention "
                f"particuliere aux points souleves par le conseiller."
            )
        else:
            instruction = f"Analyse la situation financiere du client {client_id}"

        messages = [
            SystemMessage(content=SYSTEM_PROMPT),
            HumanMessage(content=instruction)
        ]
        while tentative < max_tentatives:
            tentative += 1
            while True:
                response = await llm_with_tools.ainvoke(messages)
                messages.append(response)

                if not response.tool_calls:
                    content = response.content
                    content = content.replace("```json", "").replace("```", "").strip()
                    try:
                        result = json.loads(content)
                    except json.JSONDecodeError:
                        result = {
                            "client_id": client_id,
                            "score_fragilite": 0,
                            "niveau_risque": "INCONNU",
                            "triggers_detectes": []
                        }
                    break
                for tool_call in response.tool_calls:
                    tool_name = tool_call["name"]
                    tool_args = tool_call["args"]
                    tool_map = {t.name: t for t in tools}
                    if tool_name in tool_map:
                        tool_result = await tool_map[tool_name].ainvoke(tool_args)
                        messages.append(ToolMessage(
                            content=json.dumps(tool_result, ensure_ascii=False),
                            tool_call_id=tool_call["id"]
                        ))

            evaluation = await asyncio.to_thread(evaluer_agent, result, messages, "analyse")
            if evaluation["statut"] == "VALIDE":
                result["evaluation"] = evaluation
                return result
            else:
                messages.append(HumanMessage(
                    content=f"Tentative {tentative} insuffisante. Reessaie en corrigeant : {evaluation['commentaire']}"
                ))

        result["evaluation"] = evaluation
        return result