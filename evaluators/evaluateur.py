from langchain_openai import ChatOpenAI
from langchain_core.messages import SystemMessage, HumanMessage, ToolMessage, AIMessage
from config import OPENAI_API_KEY, MODEL_NAME
import json

llm_evaluateur = ChatOpenAI(
    model=MODEL_NAME,
    api_key=OPENAI_API_KEY,
    temperature=0
)

AGENTS_DESCRIPTION = {
    "analyse": {
        "role": "Analyser la situation financiere du client a partir de ses releves bancaires AWB sur 6 mois et de ses engagements de credit externes (Creditinfo), puis detecter les triggers de fragilite et calculer le score.",
        "tools_attendus": ["get_comptes_client", "get_transactions_client", "calculer_indicateurs", "consulter_creditinfo", "calculate_fragility_score", "save_analyse"],
        "output_attendu": "client_id, score_fragilite (0-100), niveau_risque (FAIBLE/MODERE/ELEVE/CRITIQUE), triggers_detectes",
        "criteres": [
            "L'agent a bien recupere les comptes, les transactions, les indicateurs ET consulte Creditinfo avant de conclure",
            "Les triggers detectes sont coherents avec les indicateurs reels (solde, salaire, credits, epargne, incidents)",
            "Le score et le niveau de risque correspondent aux triggers detectes et ont ete sauvegardes"
        ]
    },
    "financier": {
        "role": "Générer un rapport financier détaillé et rédiger un mail personnalisé avec les produits AWB.",
        "tools_attendus": "get_analyse_financiere, get_produits_par_triggers, generer_rapport_financier, rediger_mail, save_rapport",
        "output_attendu": "client_id, rapport (détaillé), mail (personnalisé), statut",
        "criteres": [
            "Le rapport contient les informations financières du client",
            "Le mail est personnalisé avec le nom du client",
            "Les produits AWB proposés sont adaptés aux triggers détectés",
            "Le statut est en_attente_validation"
        ]
    },
    "service_client": {
        "role": "Récupérer le rapport et le mail, les présenter au conseiller et enregistrer sa décision.",
        "tools_attendus": "get_rapport_financier, valider_notification",
        "output_attendu": "client_id, rapport, mail, statut, conseiller, decision",
        "criteres": [
            "Le rapport financier est bien récupéré et non vide",
            "Le mail rédigé est bien récupéré et non vide",
            "Le conseiller est enregistré",
            "La décision est enregistrée (valide ou refuse)"
        ]
    }
}

SYSTEM_PROMPT = """
Tu es un évaluateur expert du système de détection des clients fragiles d'Attijariwafa Bank.

Tu évalues le résultat d'un agent spécifique selon son rôle, ses tools et ses critères de qualité.

Pour chaque évaluation, tu reçois :
1. Le nom de l'agent évalué
2. Sa description complète (rôle, tools, output attendu, critères)
3. Le résultat produit par l'agent

Tu dois noter sur 3 critères (note de 0 à 10 chacun) selon la description de l'agent.
Le score_global est la moyenne des 3 critères.
Le statut est "VALIDE" si score_global >= 7, sinon "INSUFFISANT".

Retourne UNIQUEMENT un JSON valide avec cette structure :
{
    "critere_1": 0,
    "critere_2": 0,
    "critere_3": 0,
    "score_global": 0,
    "statut": "VALIDE ou INSUFFISANT",
    "commentaire": ""
}
"""
def _extraire_historique(messages: list) -> str:
    """
    Extrait et formate l'historique des messages pour l'évaluateur.
    """
    historique = []
    for msg in messages:
        if isinstance(msg, HumanMessage):
            historique.append(f"[INSTRUCTION] {msg.content}")
        elif isinstance(msg, AIMessage):
            if hasattr(msg, 'tool_calls') and msg.tool_calls:
                for tc in msg.tool_calls:
                    historique.append(
                        f"[TOOL APPELÉ] {tc['name']} "
                        f"avec arguments : {json.dumps(tc['args'], ensure_ascii=False)}"
                    )
            elif msg.content:
                historique.append(f"[RÉPONSE LLM] {msg.content[:300]}")
        elif isinstance(msg, ToolMessage):
            content_preview = msg.content[:200] if len(msg.content) > 200 else msg.content
            historique.append(f"[RÉSULTAT TOOL] {content_preview}")
    return "\n".join(historique)

def evaluer_agent(result: dict,messages: list, agent: str) -> dict:
    """
    Évalue le résultat d'un agent selon son rôle et ses critères.
    
    agent : "analyse", "financier" ou "service_client"
    """
    if agent not in AGENTS_DESCRIPTION:
        return {
            "critere_1": 0,
            "critere_2": 0,
            "critere_3": 0,
            "score_global": 0,
            "statut": "INSUFFISANT",
            "commentaire": f"Agent inconnu : {agent}"
        }

    description = AGENTS_DESCRIPTION[agent]
    
    prompt_evaluation = f"""
Agent évalué : {agent}

Rôle de l'agent : {description['role']}
Tools attendus : {','.join(description['tools_attendus'])}
Output attendu : {description['output_attendu']}

Critères d'évaluation :
1. {description['criteres'][0]}
2. {description['criteres'][1]}
3. {description['criteres'][2]}

Résultat produit par l'agent :
{json.dumps(result, ensure_ascii=False, indent=2)}

Évalue ce résultat selon les 3 critères ci-dessus.
"""

    messages = [
        SystemMessage(content=SYSTEM_PROMPT),
        HumanMessage(content=prompt_evaluation)
    ]

    response = llm_evaluateur.invoke(messages)
    
    try:
        content = response.content.replace("```json", "").replace("```", "").strip()
        return json.loads(content)
    except json.JSONDecodeError:
        return {
            "critere_1": 0,
            "critere_2": 0,
            "critere_3": 0,
            "score_global": 0,
            "statut": "INSUFFISANT",
            "commentaire": "Erreur d'évaluation"
        }