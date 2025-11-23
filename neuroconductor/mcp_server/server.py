"""
MCP Server Implementation
Exposes NeuroConductor BCI capabilities as MCP tools
"""

import asyncio
from typing import Optional, Any
import json

from loguru import logger

try:
    from mcp.server import Server
    from mcp.server.stdio import stdio_server
    from mcp.types import Tool, TextContent
    MCP_AVAILABLE = True
except ImportError:
    MCP_AVAILABLE = False
    logger.warning("MCP SDK not available")

from .tools import BCITools


class NeuroConductorMCP:
    """
    MCP Server for NeuroConductor

    Exposes BCI tools that can be called by Claude or other MCP clients
    """

    def __init__(self):
        self._tools = BCITools()
        self._server = None

        if MCP_AVAILABLE:
            self._server = Server("neuroconductor")
            self._register_handlers()

    def _register_handlers(self):
        """Register MCP request handlers"""
        if not self._server:
            return

        @self._server.list_tools()
        async def list_tools():
            """List available BCI tools"""
            return [
                Tool(
                    name="get_mental_state",
                    description="Get current mental state analysis including focus, relaxation, creativity, and fatigue scores",
                    inputSchema={
                        "type": "object",
                        "properties": {},
                    }
                ),
                Tool(
                    name="get_band_powers",
                    description="Get current EEG frequency band powers (delta, theta, alpha, beta, gamma)",
                    inputSchema={
                        "type": "object",
                        "properties": {},
                    }
                ),
                Tool(
                    name="get_focus_score",
                    description="Get current focus score from 0-100",
                    inputSchema={
                        "type": "object",
                        "properties": {},
                    }
                ),
                Tool(
                    name="get_relaxation_score",
                    description="Get current relaxation score from 0-100",
                    inputSchema={
                        "type": "object",
                        "properties": {},
                    }
                ),
                Tool(
                    name="set_command_threshold",
                    description="Adjust detection sensitivity for a specific command pattern",
                    inputSchema={
                        "type": "object",
                        "properties": {
                            "command": {
                                "type": "string",
                                "description": "Command pattern name"
                            },
                            "threshold": {
                                "type": "number",
                                "description": "New threshold value (0.0-1.0)"
                            }
                        },
                        "required": ["command", "threshold"]
                    }
                ),
                Tool(
                    name="trigger_workflow",
                    description="Manually trigger an automation workflow",
                    inputSchema={
                        "type": "object",
                        "properties": {
                            "workflow": {
                                "type": "string",
                                "description": "Workflow name to trigger"
                            }
                        },
                        "required": ["workflow"]
                    }
                ),
                Tool(
                    name="stop_workflow",
                    description="Stop an active workflow",
                    inputSchema={
                        "type": "object",
                        "properties": {
                            "workflow": {
                                "type": "string",
                                "description": "Workflow name to stop"
                            }
                        },
                        "required": ["workflow"]
                    }
                ),
                Tool(
                    name="start_calibration",
                    description="Start a calibration session for personal baselines",
                    inputSchema={
                        "type": "object",
                        "properties": {
                            "duration": {
                                "type": "integer",
                                "description": "Calibration duration in seconds"
                            }
                        }
                    }
                ),
                Tool(
                    name="train_pattern",
                    description="Train a custom mental command pattern",
                    inputSchema={
                        "type": "object",
                        "properties": {
                            "name": {
                                "type": "string",
                                "description": "Name for the new pattern"
                            },
                            "samples": {
                                "type": "integer",
                                "description": "Number of samples to collect"
                            }
                        },
                        "required": ["name"]
                    }
                ),
                Tool(
                    name="get_command_history",
                    description="Get recent command detection history",
                    inputSchema={
                        "type": "object",
                        "properties": {
                            "limit": {
                                "type": "integer",
                                "description": "Maximum number of entries"
                            }
                        }
                    }
                ),
                Tool(
                    name="get_active_workflows",
                    description="Get list of currently active workflows",
                    inputSchema={
                        "type": "object",
                        "properties": {},
                    }
                ),
                Tool(
                    name="get_connection_status",
                    description="Get Muse device connection status and signal quality",
                    inputSchema={
                        "type": "object",
                        "properties": {},
                    }
                ),
                Tool(
                    name="suggest_break",
                    description="Check if user should take a break based on fatigue",
                    inputSchema={
                        "type": "object",
                        "properties": {},
                    }
                ),
            ]

        @self._server.call_tool()
        async def call_tool(name: str, arguments: dict):
            """Handle tool calls"""
            try:
                result = await self._handle_tool_call(name, arguments)
                return [TextContent(
                    type="text",
                    text=json.dumps(result, indent=2)
                )]
            except Exception as e:
                logger.error(f"Tool call error: {e}")
                return [TextContent(
                    type="text",
                    text=json.dumps({"error": str(e)})
                )]

    async def _handle_tool_call(self, name: str, arguments: dict) -> Any:
        """Route tool calls to appropriate handlers"""
        handlers = {
            'get_mental_state': self._tools.get_mental_state,
            'get_band_powers': self._tools.get_band_powers,
            'get_focus_score': self._tools.get_focus_score,
            'get_relaxation_score': self._tools.get_relaxation_score,
            'set_command_threshold': lambda: self._tools.set_command_threshold(
                arguments.get('command'),
                arguments.get('threshold')
            ),
            'trigger_workflow': lambda: self._tools.trigger_workflow(
                arguments.get('workflow')
            ),
            'stop_workflow': lambda: self._tools.stop_workflow(
                arguments.get('workflow')
            ),
            'start_calibration': lambda: self._tools.start_calibration(
                arguments.get('duration', 60)
            ),
            'train_pattern': lambda: self._tools.train_pattern(
                arguments.get('name'),
                arguments.get('samples', 20)
            ),
            'get_command_history': lambda: self._tools.get_command_history(
                arguments.get('limit', 10)
            ),
            'get_active_workflows': self._tools.get_active_workflows,
            'get_connection_status': self._tools.get_connection_status,
            'suggest_break': self._tools.suggest_break,
        }

        handler = handlers.get(name)
        if handler:
            if asyncio.iscoroutinefunction(handler):
                return await handler()
            else:
                return handler()

        return {"error": f"Unknown tool: {name}"}

    async def run(self):
        """Run the MCP server"""
        if not MCP_AVAILABLE:
            logger.error("MCP SDK not available")
            return

        logger.info("Starting NeuroConductor MCP server")

        async with stdio_server() as (read_stream, write_stream):
            await self._server.run(
                read_stream,
                write_stream,
                self._server.create_initialization_options()
            )


async def run_server():
    """Entry point for running MCP server"""
    server = NeuroConductorMCP()
    await server.run()


def main():
    """Main entry point"""
    asyncio.run(run_server())


if __name__ == "__main__":
    main()
