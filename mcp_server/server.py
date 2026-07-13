import sys
import os
sys.path.insert(0,os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from mcp.server.fastmcp import FastMCP

from mcp_server.tools.tools_analyse import (
    get_comptes_client,
    get_transactions_client,
    calculer_indicateurs,
    consulter_creditinfo,
    detecter_triggers,
    calculate_fragility_score,
    save_analyse
)
from mcp_server.tools.tools_financier import (
    get_analyse_financiere,
    get_produits_par_triggers,
    generer_rapport_financier,
    rediger_mail,
    save_rapport

)
from mcp_server.tools.tools_service_client import (
    get_rapport_financier,
    valider_notification
)

mcp = FastMCP("client_fragile_tools")

mcp.add_tool(get_comptes_client)
mcp.add_tool(get_transactions_client)
mcp.add_tool(calculer_indicateurs)
mcp.add_tool(consulter_creditinfo)
mcp.add_tool(detecter_triggers)
mcp.add_tool(calculate_fragility_score)
mcp.add_tool(save_analyse)
mcp.add_tool(get_analyse_financiere)
mcp.add_tool(get_produits_par_triggers)
mcp.add_tool(generer_rapport_financier)
mcp.add_tool(rediger_mail)
mcp.add_tool(save_rapport)
mcp.add_tool(get_rapport_financier)
mcp.add_tool(valider_notification)

if __name__=="__main__":
    mcp.run()






    
