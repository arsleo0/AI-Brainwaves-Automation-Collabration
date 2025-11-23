"""
MCP Bridge - Connect to other MCP servers
Allows NeuroConductor to communicate with other MCP-enabled tools
"""

import asyncio
import json
from typing import Optional, Dict, List, Any
from dataclasses import dataclass, field
import httpx

from loguru import logger


@dataclass
class MCPServer:
    """Represents an MCP server connection"""
    name: str
    url: str
    capabilities: List[str] = field(default_factory=list)
    connected: bool = False


@dataclass
class MCPToolCall:
    """Represents a tool call to an MCP server"""
    server: str
    tool: str
    arguments: Dict[str, Any] = field(default_factory=dict)


class MCPBridge:
    """
    Bridge to communicate with other MCP servers

    Enables NeuroConductor to:
    - Call tools on other MCP servers
    - Pass brain state data to creative tools
    - Integrate with Blender, Photoshop, Godot, etc.
    """

    def __init__(self):
        self._servers: Dict[str, MCPServer] = {}
        self._http_client = httpx.AsyncClient(timeout=30.0)

        # Tool result cache
        self._cache: Dict[str, Any] = {}
        self._cache_ttl = 5.0  # seconds

    async def connect(self, name: str, url: str) -> bool:
        """
        Connect to an MCP server

        Args:
            name: Friendly name for the server
            url: Server URL (e.g., http://localhost:8001)

        Returns:
            True if connection successful
        """
        try:
            # Try to get server capabilities
            response = await self._http_client.get(f"{url}/capabilities")

            if response.status_code == 200:
                data = response.json()
                capabilities = data.get('capabilities', [])
            else:
                capabilities = []

            server = MCPServer(
                name=name,
                url=url,
                capabilities=capabilities,
                connected=True
            )

            self._servers[name] = server
            logger.info(f"Connected to MCP server: {name} at {url}")

            return True

        except Exception as e:
            logger.error(f"Failed to connect to {name}: {e}")

            # Store server anyway for later connection
            self._servers[name] = MCPServer(
                name=name,
                url=url,
                connected=False
            )

            return False

    async def disconnect(self, name: str):
        """Disconnect from an MCP server"""
        if name in self._servers:
            self._servers[name].connected = False
            logger.info(f"Disconnected from MCP server: {name}")

    async def call_tool(
        self,
        server_name: str,
        tool_name: str,
        arguments: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """
        Call a tool on an MCP server

        Args:
            server_name: Name of the server
            tool_name: Name of the tool to call
            arguments: Tool arguments

        Returns:
            Tool result
        """
        if server_name not in self._servers:
            return {'error': f"Server not found: {server_name}"}

        server = self._servers[server_name]

        if not server.connected:
            return {'error': f"Server not connected: {server_name}"}

        try:
            payload = {
                'tool': tool_name,
                'arguments': arguments or {}
            }

            response = await self._http_client.post(
                f"{server.url}/tools/call",
                json=payload
            )

            if response.status_code == 200:
                return response.json()
            else:
                return {
                    'error': f"Tool call failed: {response.status_code}",
                    'details': response.text
                }

        except Exception as e:
            logger.error(f"Tool call error: {e}")
            return {'error': str(e)}

    async def list_tools(self, server_name: str) -> List[Dict[str, Any]]:
        """
        List available tools on a server

        Args:
            server_name: Name of the server

        Returns:
            List of tool definitions
        """
        if server_name not in self._servers:
            return []

        server = self._servers[server_name]

        try:
            response = await self._http_client.get(f"{server.url}/tools")

            if response.status_code == 200:
                return response.json().get('tools', [])
            else:
                return []

        except Exception as e:
            logger.error(f"List tools error: {e}")
            return []

    async def broadcast_state(
        self,
        state: Dict[str, Any],
        servers: Optional[List[str]] = None
    ):
        """
        Broadcast brain state to multiple servers

        Args:
            state: Current brain state
            servers: List of server names (all if None)
        """
        target_servers = servers or list(self._servers.keys())

        tasks = []
        for server_name in target_servers:
            if self._servers.get(server_name, {}).connected:
                task = self.call_tool(
                    server_name,
                    'update_brain_state',
                    {'state': state}
                )
                tasks.append(task)

        if tasks:
            await asyncio.gather(*tasks, return_exceptions=True)

    # Pre-built integrations
    async def blender_set_detail(self, focus_level: float):
        """
        Set Blender detail level based on focus

        Higher focus = higher detail/subdivision
        """
        return await self.call_tool(
            'blender',
            'set_subdivision',
            {'level': int(focus_level * 4)}  # 0-4 levels
        )

    async def photoshop_set_brush(
        self,
        pressure: float,
        flow: float,
        smoothing: float
    ):
        """
        Set Photoshop brush dynamics based on mental state

        Args:
            pressure: Brush pressure (0-1)
            flow: Brush flow (0-1)
            smoothing: Brush smoothing (0-1)
        """
        return await self.call_tool(
            'photoshop',
            'set_brush_dynamics',
            {
                'pressure': int(pressure * 100),
                'flow': int(flow * 100),
                'smoothing': int(smoothing * 100)
            }
        )

    async def godot_set_parameter(
        self,
        parameter: str,
        value: float
    ):
        """
        Set Godot game parameter

        Args:
            parameter: Parameter name
            value: Parameter value
        """
        return await self.call_tool(
            'godot',
            'set_parameter',
            {'name': parameter, 'value': value}
        )

    async def map_brain_to_creative(
        self,
        focus: float,
        creativity: float,
        relaxation: float
    ):
        """
        Map brain states to creative tool parameters

        Generic mapping that works with various tools
        """
        mappings = {
            # Blender-style mappings
            'detail_level': focus,
            'smoothness': relaxation,
            'variation': creativity,

            # Photoshop-style mappings
            'brush_pressure': focus * 0.8 + 0.2,
            'brush_flow': (focus + creativity) / 2,
            'brush_smoothing': relaxation,

            # General creative parameters
            'intensity': focus,
            'randomness': creativity * 0.5,
            'stability': relaxation,
        }

        return mappings

    def get_connected_servers(self) -> List[str]:
        """Get list of connected server names"""
        return [
            name for name, server in self._servers.items()
            if server.connected
        ]

    def get_server_info(self, name: str) -> Optional[Dict[str, Any]]:
        """Get information about a server"""
        if name in self._servers:
            server = self._servers[name]
            return {
                'name': server.name,
                'url': server.url,
                'capabilities': server.capabilities,
                'connected': server.connected,
            }
        return None

    async def cleanup(self):
        """Cleanup resources"""
        await self._http_client.aclose()
