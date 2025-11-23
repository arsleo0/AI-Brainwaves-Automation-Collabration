"""
Command Mapper - Maps brain states to actions
Routes detected patterns to appropriate system commands
"""

import asyncio
import yaml
from dataclasses import dataclass, field
from typing import Optional, Dict, List, Any, Callable, Union
from enum import Enum
import time

from loguru import logger

from ..core.pattern_detector import DetectedPattern
from ..core.state_analyzer import MentalState


class ActionType(Enum):
    """Types of actions that can be executed"""
    KEYBOARD = "keyboard"
    SYSTEM = "system"
    WORKFLOW = "workflow"
    WEBHOOK = "webhook"
    MCP = "mcp"
    SCRIPT = "script"
    NOTIFICATION = "notification"


@dataclass
class Command:
    """A command to be executed"""
    name: str
    action_type: ActionType
    parameters: Dict[str, Any] = field(default_factory=dict)
    priority: str = "normal"
    requires_confirmation: bool = False
    cooldown: float = 0.0


@dataclass
class CommandResult:
    """Result of command execution"""
    command: Command
    success: bool
    message: str = ""
    timestamp: float = field(default_factory=time.time)
    execution_time: float = 0.0


class CommandMapper:
    """
    Maps detected patterns and mental states to executable commands

    Handles:
    - Pattern to action mapping
    - Command queueing and rate limiting
    - Confirmation workflow
    - Priority handling
    """

    def __init__(self, config_path: Optional[str] = None):
        self._mappings: Dict[str, List[Command]] = {}
        self._pending_confirmation: Optional[Command] = None
        self._last_execution: Dict[str, float] = {}
        self._execution_history: List[CommandResult] = []

        # Command handlers
        self._handlers: Dict[ActionType, Callable] = {}

        # Load default mappings
        self._load_default_mappings()

        # Load custom mappings
        if config_path:
            self.load_config(config_path)

    def _load_default_mappings(self):
        """Load default pattern to command mappings"""
        self._mappings = {
            'focus': [
                Command(
                    name='primary_action',
                    action_type=ActionType.KEYBOARD,
                    parameters={'key': 'space'}
                )
            ],
            'deep_focus': [
                Command(
                    name='deep_work_mode',
                    action_type=ActionType.WORKFLOW,
                    parameters={'workflow': 'deep_work'}
                )
            ],
            'meditation': [
                Command(
                    name='mode_switch',
                    action_type=ActionType.SYSTEM,
                    parameters={'command': 'cycle_mode'}
                )
            ],
            'creative_flow': [
                Command(
                    name='creative_mode',
                    action_type=ActionType.WORKFLOW,
                    parameters={'workflow': 'creative_flow'}
                )
            ],
            'learning': [
                Command(
                    name='learning_mode',
                    action_type=ActionType.WORKFLOW,
                    parameters={'workflow': 'learning'}
                )
            ],
            'drowsy': [
                Command(
                    name='fatigue_warning',
                    action_type=ActionType.NOTIFICATION,
                    parameters={'message': 'Mental fatigue detected. Consider a break.'}
                )
            ],
            'emergency': [
                Command(
                    name='emergency_stop',
                    action_type=ActionType.SYSTEM,
                    parameters={'command': 'halt_all'},
                    priority='highest'
                )
            ],
            'confirmation': [
                Command(
                    name='confirm_pending',
                    action_type=ActionType.SYSTEM,
                    parameters={'command': 'confirm'}
                )
            ],
        }

    def load_config(self, config_path: str):
        """Load command mappings from YAML config"""
        try:
            with open(config_path, 'r') as f:
                config = yaml.safe_load(f)

            if 'actions' in config:
                for action_name, action_def in config['actions'].items():
                    action_type = ActionType(action_def.get('type', 'system'))

                    command = Command(
                        name=action_name,
                        action_type=action_type,
                        parameters=action_def.get('parameters', {}),
                        requires_confirmation=action_def.get('requires_confirmation', False),
                        cooldown=action_def.get('cooldown', 0.0),
                    )

                    # Find which pattern triggers this action
                    if 'mental_states' in config:
                        for state_name, state_def in config['mental_states'].items():
                            if action_name in state_def.get('actions', []):
                                if state_name not in self._mappings:
                                    self._mappings[state_name] = []
                                self._mappings[state_name].append(command)

            logger.info(f"Loaded command mappings from {config_path}")

        except Exception as e:
            logger.error(f"Error loading command config: {e}")

    def register_handler(
        self,
        action_type: ActionType,
        handler: Callable[[Command], CommandResult]
    ):
        """Register a handler for an action type"""
        self._handlers[action_type] = handler
        logger.debug(f"Registered handler for {action_type}")

    def get_commands(self, pattern: DetectedPattern) -> List[Command]:
        """Get commands for a detected pattern"""
        return self._mappings.get(pattern.name, [])

    async def execute(
        self,
        pattern_or_command: Union[DetectedPattern, Command, str]
    ) -> List[CommandResult]:
        """
        Execute commands for a pattern or a specific command

        Args:
            pattern_or_command: Pattern, Command, or command name string

        Returns:
            List of command results
        """
        results = []

        # Resolve to command list
        if isinstance(pattern_or_command, DetectedPattern):
            commands = self.get_commands(pattern_or_command)
        elif isinstance(pattern_or_command, Command):
            commands = [pattern_or_command]
        elif isinstance(pattern_or_command, str):
            # Find command by name
            commands = []
            for mapping_commands in self._mappings.values():
                for cmd in mapping_commands:
                    if cmd.name == pattern_or_command:
                        commands.append(cmd)
                        break
        else:
            return results

        for command in commands:
            result = await self._execute_command(command)
            results.append(result)
            self._execution_history.append(result)

        return results

    async def _execute_command(self, command: Command) -> CommandResult:
        """Execute a single command"""
        start_time = time.time()

        # Check cooldown
        last_exec = self._last_execution.get(command.name, 0)
        if time.time() - last_exec < command.cooldown:
            return CommandResult(
                command=command,
                success=False,
                message="Command on cooldown",
                execution_time=0
            )

        # Check if confirmation required
        if command.requires_confirmation and not self._pending_confirmation:
            self._pending_confirmation = command
            return CommandResult(
                command=command,
                success=False,
                message="Awaiting confirmation",
                execution_time=0
            )

        # Execute via handler
        handler = self._handlers.get(command.action_type)

        if handler:
            try:
                result = await asyncio.to_thread(handler, command)
                self._last_execution[command.name] = time.time()
                result.execution_time = time.time() - start_time
                return result

            except Exception as e:
                logger.error(f"Command execution error: {e}")
                return CommandResult(
                    command=command,
                    success=False,
                    message=str(e),
                    execution_time=time.time() - start_time
                )
        else:
            # No handler - log and return success
            logger.warning(f"No handler for {command.action_type}, command: {command.name}")
            self._last_execution[command.name] = time.time()
            return CommandResult(
                command=command,
                success=True,
                message=f"No handler (logged: {command.parameters})",
                execution_time=time.time() - start_time
            )

    def confirm(self) -> Optional[CommandResult]:
        """Confirm pending command"""
        if not self._pending_confirmation:
            return None

        command = self._pending_confirmation
        self._pending_confirmation = None

        # Execute without confirmation check
        command.requires_confirmation = False
        result = asyncio.run(self._execute_command(command))

        return result

    def cancel(self):
        """Cancel pending confirmation"""
        if self._pending_confirmation:
            name = self._pending_confirmation.name
            self._pending_confirmation = None
            logger.info(f"Cancelled pending command: {name}")

    def add_mapping(self, pattern_name: str, command: Command):
        """Add a pattern to command mapping"""
        if pattern_name not in self._mappings:
            self._mappings[pattern_name] = []
        self._mappings[pattern_name].append(command)
        logger.info(f"Added mapping: {pattern_name} -> {command.name}")

    def remove_mapping(self, pattern_name: str, command_name: Optional[str] = None):
        """Remove mapping(s) for a pattern"""
        if pattern_name in self._mappings:
            if command_name:
                self._mappings[pattern_name] = [
                    c for c in self._mappings[pattern_name]
                    if c.name != command_name
                ]
            else:
                del self._mappings[pattern_name]

    def get_history(self, limit: int = 100) -> List[CommandResult]:
        """Get command execution history"""
        return self._execution_history[-limit:]

    def get_pending(self) -> Optional[Command]:
        """Get pending confirmation command"""
        return self._pending_confirmation

    @property
    def mappings(self) -> Dict[str, List[Command]]:
        """Get all mappings"""
        return self._mappings.copy()


class CommandQueue:
    """
    Priority queue for command execution

    Handles:
    - Priority ordering
    - Rate limiting
    - Deduplication
    """

    def __init__(self, rate_limit: int = 30):
        self._queue: List[tuple] = []  # (priority, timestamp, command)
        self._rate_limit = rate_limit
        self._execution_times: List[float] = []

    def enqueue(self, command: Command):
        """Add command to queue"""
        priority = 0 if command.priority == 'highest' else 1

        # Check rate limit
        self._cleanup_old_executions()
        if len(self._execution_times) >= self._rate_limit:
            logger.warning("Rate limit exceeded, dropping command")
            return

        # Add to queue
        import heapq
        heapq.heappush(self._queue, (priority, time.time(), command))

    def dequeue(self) -> Optional[Command]:
        """Get next command from queue"""
        if not self._queue:
            return None

        import heapq
        _, _, command = heapq.heappop(self._queue)
        self._execution_times.append(time.time())
        return command

    def _cleanup_old_executions(self):
        """Remove executions older than 1 minute"""
        cutoff = time.time() - 60
        self._execution_times = [t for t in self._execution_times if t > cutoff]

    def clear(self):
        """Clear all queued commands"""
        self._queue.clear()

    @property
    def size(self) -> int:
        return len(self._queue)
