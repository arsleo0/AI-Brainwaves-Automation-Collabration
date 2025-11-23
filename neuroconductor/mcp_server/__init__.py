"""
NeuroConductor MCP Server Module
Exposes BCI capabilities as MCP tools for Claude
"""

from .server import NeuroConductorMCP, run_server
from .tools import BCITools

__all__ = [
    'NeuroConductorMCP',
    'run_server',
    'BCITools',
]
