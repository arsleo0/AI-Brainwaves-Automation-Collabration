"""
Virtual Keyboard/Mouse Controller
Sends keyboard and mouse events based on BCI commands
"""

import time
from typing import Optional, List, Dict, Any, Union
from dataclasses import dataclass
from enum import Enum

from loguru import logger

try:
    from pynput.keyboard import Key, Controller as KeyboardCtrl
    from pynput.mouse import Button, Controller as MouseCtrl
    PYNPUT_AVAILABLE = True
except ImportError:
    PYNPUT_AVAILABLE = False
    logger.warning("pynput not available - keyboard control disabled")


class KeyAction(Enum):
    """Types of key actions"""
    PRESS = "press"
    RELEASE = "release"
    TAP = "tap"
    TYPE = "type"


@dataclass
class KeyBinding:
    """Represents a key or key combination"""
    keys: List[str]
    action: KeyAction = KeyAction.TAP


class KeyboardController:
    """
    Virtual keyboard and mouse controller

    Translates BCI commands to keyboard/mouse events
    """

    # Special key mapping
    SPECIAL_KEYS = {
        'ctrl': Key.ctrl,
        'alt': Key.alt,
        'shift': Key.shift,
        'cmd': Key.cmd,
        'super': Key.cmd,
        'enter': Key.enter,
        'return': Key.enter,
        'tab': Key.tab,
        'space': Key.space,
        'backspace': Key.backspace,
        'delete': Key.delete,
        'escape': Key.esc,
        'esc': Key.esc,
        'up': Key.up,
        'down': Key.down,
        'left': Key.left,
        'right': Key.right,
        'home': Key.home,
        'end': Key.end,
        'pageup': Key.page_up,
        'pagedown': Key.page_down,
        'f1': Key.f1,
        'f2': Key.f2,
        'f3': Key.f3,
        'f4': Key.f4,
        'f5': Key.f5,
        'f6': Key.f6,
        'f7': Key.f7,
        'f8': Key.f8,
        'f9': Key.f9,
        'f10': Key.f10,
        'f11': Key.f11,
        'f12': Key.f12,
    }

    def __init__(self, enabled: bool = True):
        self.enabled = enabled and PYNPUT_AVAILABLE

        if self.enabled:
            self._keyboard = KeyboardCtrl()
            self._mouse = MouseCtrl()
        else:
            self._keyboard = None
            self._mouse = None

        # Held keys (for modifiers)
        self._held_keys: List[Any] = []

        # Custom bindings
        self._bindings: Dict[str, KeyBinding] = {}

        # Safety
        self._last_action_time = 0
        self._min_action_interval = 0.05  # 50ms between actions

    def _resolve_key(self, key_str: str) -> Any:
        """Resolve key string to pynput key"""
        key_lower = key_str.lower()

        if key_lower in self.SPECIAL_KEYS:
            return self.SPECIAL_KEYS[key_lower]

        # Single character
        if len(key_str) == 1:
            return key_str

        logger.warning(f"Unknown key: {key_str}")
        return None

    def press(self, key: Union[str, List[str]]):
        """
        Press a key or key combination

        Args:
            key: Key name or list of keys for combination
        """
        if not self.enabled:
            logger.debug(f"Keyboard disabled, would press: {key}")
            return

        # Rate limiting
        if time.time() - self._last_action_time < self._min_action_interval:
            time.sleep(self._min_action_interval)

        try:
            if isinstance(key, list):
                # Key combination
                self._press_combination(key)
            else:
                # Single key
                resolved = self._resolve_key(key)
                if resolved:
                    self._keyboard.press(resolved)
                    self._keyboard.release(resolved)

            self._last_action_time = time.time()

        except Exception as e:
            logger.error(f"Key press error: {e}")

    def _press_combination(self, keys: List[str]):
        """Press a key combination (e.g., Ctrl+C)"""
        resolved_keys = []

        # Resolve all keys
        for key in keys:
            resolved = self._resolve_key(key)
            if resolved:
                resolved_keys.append(resolved)

        if not resolved_keys:
            return

        # Press modifiers first
        for key in resolved_keys[:-1]:
            self._keyboard.press(key)

        # Press main key
        self._keyboard.press(resolved_keys[-1])

        # Release in reverse order
        for key in reversed(resolved_keys):
            self._keyboard.release(key)

    def hold(self, key: str):
        """Hold a key down"""
        if not self.enabled:
            return

        resolved = self._resolve_key(key)
        if resolved:
            self._keyboard.press(resolved)
            self._held_keys.append(resolved)

    def release(self, key: Optional[str] = None):
        """Release a key or all held keys"""
        if not self.enabled:
            return

        if key:
            resolved = self._resolve_key(key)
            if resolved:
                self._keyboard.release(resolved)
                if resolved in self._held_keys:
                    self._held_keys.remove(resolved)
        else:
            # Release all held keys
            for held_key in self._held_keys:
                self._keyboard.release(held_key)
            self._held_keys.clear()

    def type_text(self, text: str, interval: float = 0.05):
        """
        Type text string

        Args:
            text: Text to type
            interval: Delay between characters
        """
        if not self.enabled:
            logger.debug(f"Keyboard disabled, would type: {text}")
            return

        try:
            for char in text:
                self._keyboard.type(char)
                time.sleep(interval)

        except Exception as e:
            logger.error(f"Type error: {e}")

    def scroll(self, direction: str = 'down', amount: int = 3):
        """
        Scroll mouse wheel

        Args:
            direction: 'up' or 'down'
            amount: Number of scroll units
        """
        if not self.enabled or not self._mouse:
            return

        try:
            if direction == 'up':
                self._mouse.scroll(0, amount)
            else:
                self._mouse.scroll(0, -amount)

        except Exception as e:
            logger.error(f"Scroll error: {e}")

    def click(self, button: str = 'left', count: int = 1):
        """
        Mouse click

        Args:
            button: 'left', 'right', or 'middle'
            count: Number of clicks
        """
        if not self.enabled or not self._mouse:
            return

        try:
            btn = {
                'left': Button.left,
                'right': Button.right,
                'middle': Button.middle,
            }.get(button, Button.left)

            self._mouse.click(btn, count)

        except Exception as e:
            logger.error(f"Click error: {e}")

    def move_mouse(self, x: int, y: int, relative: bool = False):
        """
        Move mouse cursor

        Args:
            x: X coordinate or delta
            y: Y coordinate or delta
            relative: If True, move relative to current position
        """
        if not self.enabled or not self._mouse:
            return

        try:
            if relative:
                self._mouse.move(x, y)
            else:
                self._mouse.position = (x, y)

        except Exception as e:
            logger.error(f"Mouse move error: {e}")

    def add_binding(self, name: str, keys: List[str], action: KeyAction = KeyAction.TAP):
        """Add a named key binding"""
        self._bindings[name] = KeyBinding(keys=keys, action=action)

    def execute_binding(self, name: str) -> bool:
        """Execute a named binding"""
        if name not in self._bindings:
            logger.warning(f"Binding not found: {name}")
            return False

        binding = self._bindings[name]

        if binding.action == KeyAction.TAP:
            self.press(binding.keys)
        elif binding.action == KeyAction.PRESS:
            for key in binding.keys:
                self.hold(key)
        elif binding.action == KeyAction.RELEASE:
            for key in binding.keys:
                self.release(key)
        elif binding.action == KeyAction.TYPE:
            self.type_text(''.join(binding.keys))

        return True

    def execute_command(self, command: Dict[str, Any]) -> bool:
        """
        Execute a keyboard command from command mapper

        Args:
            command: Command parameters dict

        Returns:
            True if executed successfully
        """
        if 'key' in command:
            self.press(command['key'])
            return True

        if 'sequence' in command:
            self.press(command['sequence'])
            return True

        if 'binding' in command:
            return self.execute_binding(command['binding'])

        if 'type' in command:
            self.type_text(command['type'])
            return True

        if 'scroll' in command:
            direction = command.get('scroll', 'down')
            amount = command.get('amount', 3)
            self.scroll(direction, amount)
            return True

        return False

    def set_enabled(self, enabled: bool):
        """Enable or disable keyboard control"""
        self.enabled = enabled and PYNPUT_AVAILABLE
        if not self.enabled:
            self.release()  # Release any held keys

    @property
    def is_available(self) -> bool:
        """Check if keyboard control is available"""
        return PYNPUT_AVAILABLE
