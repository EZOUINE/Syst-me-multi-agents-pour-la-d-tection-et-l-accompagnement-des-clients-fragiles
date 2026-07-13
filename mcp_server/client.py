from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
from langchain_mcp_adapters.tools import load_mcp_tools
from contextlib import asynccontextmanager
import os
import sys

server_params = StdioServerParameters(
    command=sys.executable,
    args=[os.path.join(os.path.dirname(os.path.abspath(__file__)), "server.py")]
)
@asynccontextmanager
async def mcp_session():
    """Ouvre et maintient une session MCP"""
    async with stdio_client(server_params) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()
            yield session
            
async def get_mcp_tools(tool_names: list = None):
    """
    Se connecte au MCP server et retourne les tools disponibles.
    Si tool_names est fourni, retourne uniquement ces tools.
    """
    async with stdio_client(server_params) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()
            tools = await load_mcp_tools(session)
            if tool_names:
                tools = [t for t in tools if t.name in tool_names]
            return tools
