"""
Workflow Engine - Automation execution system
Manages complex multi-step workflows triggered by mental states
"""

import asyncio
import yaml
import os
from dataclasses import dataclass, field
from typing import Optional, Dict, List, Any, Callable
from enum import Enum
import time
import httpx

from loguru import logger


class WorkflowState(Enum):
    """States a workflow can be in"""
    INACTIVE = "inactive"
    ACTIVE = "active"
    PAUSED = "paused"
    COMPLETING = "completing"


@dataclass
class WorkflowAction:
    """Single action in a workflow"""
    type: str
    parameters: Dict[str, Any] = field(default_factory=dict)
    condition: Optional[Dict[str, Any]] = None


@dataclass
class Workflow:
    """Complete workflow definition"""
    name: str
    display_name: str
    description: str
    trigger: Dict[str, Any]
    entry_actions: List[WorkflowAction]
    maintain_actions: List[WorkflowAction] = field(default_factory=list)
    exit_actions: List[WorkflowAction] = field(default_factory=list)
    exit_conditions: List[Dict[str, Any]] = field(default_factory=list)


@dataclass
class WorkflowInstance:
    """Running instance of a workflow"""
    workflow: Workflow
    state: WorkflowState
    start_time: float
    last_maintain_time: float = 0
    metadata: Dict[str, Any] = field(default_factory=dict)


class WorkflowEngine:
    """
    Executes automation workflows based on mental states

    Features:
    - Multi-step workflow execution
    - Conditional actions
    - Webhook integration
    - MCP server calls
    - Script execution
    """

    def __init__(self, config_path: Optional[str] = None):
        self._workflows: Dict[str, Workflow] = {}
        self._active: Dict[str, WorkflowInstance] = {}
        self._action_handlers: Dict[str, Callable] = {}

        # HTTP client for webhooks
        self._http_client = httpx.AsyncClient()

        # Register default action handlers
        self._register_default_handlers()

        # Load workflows
        if config_path:
            self.load_config(config_path)
        else:
            self._load_default_workflows()

    def _register_default_handlers(self):
        """Register default action type handlers"""
        self._action_handlers = {
            'notification': self._handle_notification,
            'webhook': self._handle_webhook,
            'keyboard': self._handle_keyboard,
            'system': self._handle_system,
            'script': self._handle_script,
            'mcp': self._handle_mcp,
            'application': self._handle_application,
            'monitor': self._handle_monitor,
            'timer': self._handle_timer,
        }

    def _load_default_workflows(self):
        """Load built-in workflows"""
        default_workflows = [
            Workflow(
                name='deep_work',
                display_name='Deep Work Mode',
                description='Optimize environment for focused work',
                trigger={'state': 'deep_focus', 'duration': 5.0, 'confidence': 0.8},
                entry_actions=[
                    WorkflowAction(
                        type='notification',
                        parameters={'message': 'Entering Deep Work Mode', 'sound': True}
                    ),
                    WorkflowAction(
                        type='system',
                        parameters={'command': 'do_not_disturb', 'enable': True}
                    ),
                ],
                exit_actions=[
                    WorkflowAction(
                        type='notification',
                        parameters={'message': 'Deep Work session complete'}
                    ),
                    WorkflowAction(
                        type='system',
                        parameters={'command': 'do_not_disturb', 'enable': False}
                    ),
                ],
                exit_conditions=[
                    {'state': 'drowsy', 'duration': 30},
                    {'timeout': 5400},  # 90 minutes
                ]
            ),
            Workflow(
                name='creative_flow',
                display_name='Creative Flow Mode',
                description='Set up environment for creative work',
                trigger={'state': 'creative_flow', 'duration': 4.0, 'confidence': 0.7},
                entry_actions=[
                    WorkflowAction(
                        type='notification',
                        parameters={'message': 'Creative flow detected'}
                    ),
                ],
                exit_conditions=[
                    {'state_change': True},
                    {'timeout': 3600},
                ]
            ),
            Workflow(
                name='learning',
                display_name='Learning Mode',
                description='Enhanced note-taking and memory anchors',
                trigger={'state': 'learning', 'duration': 1.0, 'confidence': 0.65},
                entry_actions=[
                    WorkflowAction(
                        type='notification',
                        parameters={'message': 'Learning mode activated', 'subtle': True}
                    ),
                ],
                exit_conditions=[
                    {'state_change': True},
                    {'timeout': 1800},
                ]
            ),
            Workflow(
                name='rest_needed',
                display_name='Rest & Recovery',
                description='Fatigue detection and break suggestions',
                trigger={'state': 'drowsy', 'duration': 10.0, 'confidence': 0.8},
                entry_actions=[
                    WorkflowAction(
                        type='notification',
                        parameters={
                            'message': 'Mental fatigue detected. Consider taking a break.',
                            'priority': 'high'
                        }
                    ),
                ],
                exit_conditions=[
                    {'manual_exit': True},
                    {'timeout': 600},
                ]
            ),
        ]

        for workflow in default_workflows:
            self._workflows[workflow.name] = workflow

    def load_config(self, config_path: str):
        """Load workflows from YAML configuration"""
        try:
            with open(config_path, 'r') as f:
                config = yaml.safe_load(f)

            if 'workflows' in config:
                for name, wf_def in config['workflows'].items():
                    workflow = self._parse_workflow(name, wf_def)
                    self._workflows[name] = workflow

            logger.info(f"Loaded {len(self._workflows)} workflows from {config_path}")

        except Exception as e:
            logger.error(f"Error loading workflow config: {e}")

    def _parse_workflow(self, name: str, definition: Dict) -> Workflow:
        """Parse workflow definition from config"""
        entry_actions = [
            WorkflowAction(
                type=a.get('type', 'system'),
                parameters={k: v for k, v in a.items() if k != 'type'},
            )
            for a in definition.get('entry_actions', [])
        ]

        maintain_actions = [
            WorkflowAction(
                type=a.get('type', 'system'),
                parameters={k: v for k, v in a.items() if k not in ['type', 'condition']},
                condition=a.get('condition'),
            )
            for a in definition.get('maintain_actions', [])
        ]

        exit_actions = [
            WorkflowAction(
                type=a.get('type', 'system'),
                parameters={k: v for k, v in a.items() if k != 'type'},
            )
            for a in definition.get('exit_actions', [])
        ]

        return Workflow(
            name=name,
            display_name=definition.get('name', name),
            description=definition.get('description', ''),
            trigger=definition.get('trigger', {}),
            entry_actions=entry_actions,
            maintain_actions=maintain_actions,
            exit_actions=exit_actions,
            exit_conditions=definition.get('exit_conditions', []),
        )

    async def trigger(self, workflow_name: str) -> bool:
        """
        Trigger a workflow

        Args:
            workflow_name: Name of workflow to trigger

        Returns:
            True if workflow started successfully
        """
        if workflow_name not in self._workflows:
            logger.warning(f"Workflow not found: {workflow_name}")
            return False

        if workflow_name in self._active:
            logger.debug(f"Workflow already active: {workflow_name}")
            return False

        workflow = self._workflows[workflow_name]

        # Create instance
        instance = WorkflowInstance(
            workflow=workflow,
            state=WorkflowState.ACTIVE,
            start_time=time.time(),
        )

        self._active[workflow_name] = instance

        logger.info(f"Starting workflow: {workflow.display_name}")

        # Execute entry actions
        for action in workflow.entry_actions:
            await self._execute_action(action, instance)

        return True

    async def stop(self, workflow_name: str, run_exit: bool = True) -> bool:
        """
        Stop a running workflow

        Args:
            workflow_name: Name of workflow to stop
            run_exit: Whether to run exit actions

        Returns:
            True if workflow was stopped
        """
        if workflow_name not in self._active:
            return False

        instance = self._active[workflow_name]
        instance.state = WorkflowState.COMPLETING

        logger.info(f"Stopping workflow: {instance.workflow.display_name}")

        # Execute exit actions
        if run_exit:
            for action in instance.workflow.exit_actions:
                await self._execute_action(action, instance)

        del self._active[workflow_name]
        return True

    async def check_conditions(self, current_state: str) -> List[str]:
        """
        Check exit conditions for all active workflows

        Args:
            current_state: Current mental state name

        Returns:
            List of workflows that should exit
        """
        to_exit = []

        for name, instance in self._active.items():
            if self._should_exit(instance, current_state):
                to_exit.append(name)

        return to_exit

    def _should_exit(self, instance: WorkflowInstance, current_state: str) -> bool:
        """Check if workflow should exit based on conditions"""
        elapsed = time.time() - instance.start_time

        for condition in instance.workflow.exit_conditions:
            # Timeout condition
            if 'timeout' in condition:
                if elapsed >= condition['timeout']:
                    return True

            # State change condition
            if condition.get('state_change'):
                trigger_state = instance.workflow.trigger.get('state')
                if trigger_state and current_state != trigger_state:
                    return True

            # Specific state condition
            if 'state' in condition:
                if current_state == condition['state']:
                    duration_req = condition.get('duration', 0)
                    # Would need to track state duration
                    return True

        return False

    async def run_maintain_actions(self):
        """Run maintain actions for all active workflows"""
        for instance in self._active.values():
            if instance.state != WorkflowState.ACTIVE:
                continue

            for action in instance.workflow.maintain_actions:
                # Check condition if specified
                if action.condition:
                    # Simplified condition check
                    pass

                # Check interval
                interval = action.parameters.get('interval', 0)
                if interval > 0:
                    if time.time() - instance.last_maintain_time < interval:
                        continue

                await self._execute_action(action, instance)
                instance.last_maintain_time = time.time()

    async def _execute_action(
        self,
        action: WorkflowAction,
        instance: WorkflowInstance
    ):
        """Execute a single workflow action"""
        handler = self._action_handlers.get(action.type)

        if handler:
            try:
                # Substitute variables in parameters
                params = self._substitute_variables(
                    action.parameters,
                    instance
                )
                await handler(params, instance)

            except Exception as e:
                logger.error(f"Action execution error ({action.type}): {e}")
        else:
            logger.warning(f"No handler for action type: {action.type}")

    def _substitute_variables(
        self,
        params: Dict[str, Any],
        instance: WorkflowInstance
    ) -> Dict[str, Any]:
        """Substitute variables in action parameters"""
        result = {}

        for key, value in params.items():
            if isinstance(value, str):
                # Substitute environment variables
                if value.startswith('${') and value.endswith('}'):
                    var_name = value[2:-1]
                    value = os.getenv(var_name, '')

                # Substitute instance variables
                value = value.replace('${timestamp}', str(time.time()))
                value = value.replace('${workflow}', instance.workflow.name)

            result[key] = value

        return result

    # Action handlers
    async def _handle_notification(
        self,
        params: Dict[str, Any],
        instance: WorkflowInstance
    ):
        """Handle notification action"""
        message = params.get('message', '')
        priority = params.get('priority', 'normal')
        sound = params.get('sound', False)

        # Log notification (real implementation would use system notifications)
        logger.info(f"[Notification] {message} (priority: {priority})")

        # Could integrate with desktop notifications here
        # from plyer import notification
        # notification.notify(title='NeuroConductor', message=message)

    async def _handle_webhook(
        self,
        params: Dict[str, Any],
        instance: WorkflowInstance
    ):
        """Handle webhook action"""
        url = params.get('url', '')
        method = params.get('method', 'POST')
        body = params.get('body', {})

        if not url:
            return

        try:
            if method.upper() == 'POST':
                response = await self._http_client.post(url, json=body)
            else:
                response = await self._http_client.get(url)

            logger.debug(f"Webhook {url}: {response.status_code}")

        except Exception as e:
            logger.error(f"Webhook error: {e}")

    async def _handle_keyboard(
        self,
        params: Dict[str, Any],
        instance: WorkflowInstance
    ):
        """Handle keyboard action"""
        key = params.get('key')
        sequence = params.get('sequence', [])

        # Would integrate with keyboard controller
        logger.debug(f"Keyboard action: {key or sequence}")

    async def _handle_system(
        self,
        params: Dict[str, Any],
        instance: WorkflowInstance
    ):
        """Handle system command"""
        command = params.get('command', '')
        logger.debug(f"System command: {command} with params {params}")

        # Implement system commands
        if command == 'do_not_disturb':
            enable = params.get('enable', True)
            # Platform-specific DND implementation
            logger.info(f"Do Not Disturb: {'enabled' if enable else 'disabled'}")

        elif command == 'halt_all':
            # Emergency stop - stop all workflows
            for name in list(self._active.keys()):
                await self.stop(name, run_exit=False)
            logger.warning("Emergency stop: all workflows halted")

    async def _handle_script(
        self,
        params: Dict[str, Any],
        instance: WorkflowInstance
    ):
        """Handle script execution"""
        path = params.get('path')
        inline = params.get('inline')

        if inline:
            # Execute inline script
            import subprocess
            try:
                result = subprocess.run(
                    inline,
                    shell=True,
                    capture_output=True,
                    text=True,
                    timeout=30
                )
                logger.debug(f"Script output: {result.stdout}")
            except Exception as e:
                logger.error(f"Script error: {e}")

        elif path:
            # Execute script file
            import subprocess
            try:
                result = subprocess.run(
                    ['bash', path],
                    capture_output=True,
                    text=True,
                    timeout=60
                )
                logger.debug(f"Script output: {result.stdout}")
            except Exception as e:
                logger.error(f"Script error: {e}")

    async def _handle_mcp(
        self,
        params: Dict[str, Any],
        instance: WorkflowInstance
    ):
        """Handle MCP server call"""
        server = params.get('server')
        tool = params.get('tool')
        args = params.get('args', {})

        logger.debug(f"MCP call: {server}/{tool} with args {args}")

        # Would integrate with MCP bridge
        # await mcp_bridge.call(server, tool, args)

    async def _handle_application(
        self,
        params: Dict[str, Any],
        instance: WorkflowInstance
    ):
        """Handle application launch/control"""
        action = params.get('action', 'launch')
        app = params.get('app')
        apps = params.get('apps', [])

        logger.debug(f"Application {action}: {app or apps}")

        # Would integrate with system application launcher

    async def _handle_monitor(
        self,
        params: Dict[str, Any],
        instance: WorkflowInstance
    ):
        """Handle monitoring action"""
        metric = params.get('metric')
        threshold = params.get('threshold')
        action_on_drop = params.get('action_on_drop')

        logger.debug(f"Monitor {metric} > {threshold}")

        # Would check current metrics and trigger action if needed

    async def _handle_timer(
        self,
        params: Dict[str, Any],
        instance: WorkflowInstance
    ):
        """Handle timer action"""
        duration = params.get('duration', 60)
        logger.debug(f"Timer started: {duration}s")

        # Would start a timer

    def get_active_workflows(self) -> List[str]:
        """Get list of active workflow names"""
        return list(self._active.keys())

    def get_workflow_info(self, name: str) -> Optional[Dict[str, Any]]:
        """Get information about a workflow"""
        if name in self._active:
            instance = self._active[name]
            return {
                'name': name,
                'display_name': instance.workflow.display_name,
                'state': instance.state.value,
                'start_time': instance.start_time,
                'elapsed': time.time() - instance.start_time,
            }
        elif name in self._workflows:
            workflow = self._workflows[name]
            return {
                'name': name,
                'display_name': workflow.display_name,
                'description': workflow.description,
                'state': 'inactive',
            }
        return None

    @property
    def workflows(self) -> Dict[str, Workflow]:
        """Get all workflow definitions"""
        return self._workflows.copy()

    async def cleanup(self):
        """Cleanup resources"""
        await self._http_client.aclose()
