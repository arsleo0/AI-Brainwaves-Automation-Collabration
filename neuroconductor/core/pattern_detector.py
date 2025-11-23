"""
Command Pattern Detector
Recognizes specific EEG patterns that map to commands
"""

import numpy as np
from dataclasses import dataclass, field
from typing import Optional, Dict, List, Any, Callable
from collections import deque
import time
import yaml

from loguru import logger

from .signal_processor import EEGData, BandPowers


@dataclass
class DetectedPattern:
    """Represents a detected command pattern"""
    name: str
    confidence: float
    timestamp: float
    duration: float
    metadata: Dict[str, Any] = field(default_factory=dict)

    def __str__(self):
        return f"{self.name} (confidence: {self.confidence:.2f})"


@dataclass
class PatternDefinition:
    """Definition of a pattern to detect"""
    name: str
    bands: Dict[str, Dict[str, float]]  # Band requirements
    duration: float  # Required duration in seconds
    confidence_threshold: float
    cooldown: float = 1.0  # Minimum time between triggers
    priority: str = "normal"

    # For combined patterns
    artifacts: List[str] = field(default_factory=list)
    artifact_params: Dict[str, Any] = field(default_factory=dict)


class PatternDetector:
    """
    Detects command patterns from processed EEG data

    Monitors for specific combinations of:
    - Frequency band power levels
    - Duration requirements
    - Artifact patterns (blinks, jaw clenches)
    """

    def __init__(self, config_path: Optional[str] = None):
        self._patterns: Dict[str, PatternDefinition] = {}
        self._history: deque = deque(maxlen=1000)
        self._last_trigger: Dict[str, float] = {}
        self._callbacks: Dict[str, List[Callable]] = {}

        # State tracking for duration requirements
        self._active_states: Dict[str, Dict] = {}

        # Artifact tracking
        self._recent_artifacts: deque = deque(maxlen=100)

        # Load default patterns
        self._load_default_patterns()

        # Load custom patterns from config
        if config_path:
            self.load_config(config_path)

    def _load_default_patterns(self):
        """Load built-in pattern definitions"""
        default_patterns = [
            PatternDefinition(
                name="focus",
                bands={
                    "beta": {"min": 0.35, "max": 1.0},
                    "alpha": {"min": 0.0, "max": 0.3},
                },
                duration=2.0,
                confidence_threshold=0.75,
            ),
            PatternDefinition(
                name="deep_focus",
                bands={
                    "beta": {"min": 0.5, "max": 1.0},
                    "gamma": {"min": 0.1, "max": 0.5},
                    "alpha": {"min": 0.0, "max": 0.2},
                },
                duration=5.0,
                confidence_threshold=0.85,
            ),
            PatternDefinition(
                name="meditation",
                bands={
                    "alpha": {"min": 0.4, "max": 1.0},
                    "theta": {"min": 0.15, "max": 0.4},
                    "beta": {"min": 0.0, "max": 0.25},
                },
                duration=3.0,
                confidence_threshold=0.7,
            ),
            PatternDefinition(
                name="creative_flow",
                bands={
                    "alpha": {"min": 0.3, "max": 0.5},
                    "theta": {"min": 0.25, "max": 0.45},
                },
                duration=4.0,
                confidence_threshold=0.7,
            ),
            PatternDefinition(
                name="learning",
                bands={
                    "gamma": {"min": 0.15, "max": 1.0},
                    "beta": {"min": 0.3, "max": 0.6},
                },
                duration=1.0,
                confidence_threshold=0.65,
            ),
            PatternDefinition(
                name="drowsy",
                bands={
                    "theta": {"min": 0.4, "max": 1.0},
                    "alpha": {"min": 0.2, "max": 0.5},
                    "beta": {"min": 0.0, "max": 0.2},
                },
                duration=10.0,
                confidence_threshold=0.8,
            ),
            PatternDefinition(
                name="emergency",
                bands={
                    "gamma": {"min": 0.5, "max": 1.0},
                },
                duration=0.5,
                confidence_threshold=0.9,
                priority="highest",
                cooldown=5.0,
            ),
        ]

        for pattern in default_patterns:
            self._patterns[pattern.name] = pattern

    def load_config(self, config_path: str):
        """Load pattern definitions from YAML config"""
        try:
            with open(config_path, 'r') as f:
                config = yaml.safe_load(f)

            if 'mental_states' in config:
                for name, definition in config['mental_states'].items():
                    pattern = PatternDefinition(
                        name=name,
                        bands=definition.get('bands', {}),
                        duration=definition.get('duration', 2.0),
                        confidence_threshold=definition.get('confidence_threshold', 0.7),
                        cooldown=definition.get('cooldown', 1.0),
                        priority=definition.get('priority', 'normal'),
                    )
                    self._patterns[name] = pattern

            logger.info(f"Loaded {len(self._patterns)} patterns from config")

        except Exception as e:
            logger.error(f"Error loading pattern config: {e}")

    def detect(self, eeg_data: EEGData) -> List[DetectedPattern]:
        """
        Detect patterns in processed EEG data

        Args:
            eeg_data: Processed EEG data

        Returns:
            List of detected patterns
        """
        detected = []
        current_time = time.time()
        powers = eeg_data.average_powers

        for name, pattern in self._patterns.items():
            # Check cooldown
            last_trigger = self._last_trigger.get(name, 0)
            if current_time - last_trigger < pattern.cooldown:
                continue

            # Calculate match confidence
            confidence = self._calculate_confidence(powers, pattern)

            if confidence >= pattern.confidence_threshold:
                # Check duration requirement
                if self._check_duration(name, pattern.duration, current_time):
                    detected_pattern = DetectedPattern(
                        name=name,
                        confidence=confidence,
                        timestamp=current_time,
                        duration=pattern.duration,
                        metadata={
                            'powers': powers.to_dict(),
                            'priority': pattern.priority,
                        }
                    )

                    detected.append(detected_pattern)
                    self._last_trigger[name] = current_time
                    self._history.append(detected_pattern)

                    # Call registered callbacks
                    self._trigger_callbacks(name, detected_pattern)

                    logger.debug(f"Pattern detected: {detected_pattern}")
            else:
                # Reset duration tracking if pattern breaks
                if name in self._active_states:
                    del self._active_states[name]

        # Sort by priority
        detected.sort(
            key=lambda p: 0 if p.metadata.get('priority') == 'highest' else 1
        )

        return detected

    def _calculate_confidence(
        self,
        powers: BandPowers,
        pattern: PatternDefinition
    ) -> float:
        """Calculate how well current powers match pattern requirements"""
        if not pattern.bands:
            return 0.0

        matches = []

        for band_name, requirements in pattern.bands.items():
            current_power = powers.get_relative(band_name)

            min_val = requirements.get('min', 0.0)
            max_val = requirements.get('max', 1.0)

            if min_val <= current_power <= max_val:
                # Calculate how centered in the range
                range_size = max_val - min_val
                if range_size > 0:
                    center = (min_val + max_val) / 2
                    distance = abs(current_power - center) / (range_size / 2)
                    match_score = 1.0 - distance * 0.3  # Slight penalty for edges
                else:
                    match_score = 1.0
                matches.append(match_score)
            else:
                # Outside range - calculate how far
                if current_power < min_val:
                    distance = min_val - current_power
                else:
                    distance = current_power - max_val

                # Partial credit for being close
                match_score = max(0, 1.0 - distance * 2)
                matches.append(match_score)

        if not matches:
            return 0.0

        return np.mean(matches)

    def _check_duration(
        self,
        pattern_name: str,
        required_duration: float,
        current_time: float
    ) -> bool:
        """Check if pattern has been active for required duration"""
        if pattern_name not in self._active_states:
            self._active_states[pattern_name] = {
                'start_time': current_time,
                'last_seen': current_time,
            }
            return required_duration <= 0

        state = self._active_states[pattern_name]

        # Update last seen
        state['last_seen'] = current_time

        # Check if continuous (allow small gaps)
        elapsed = current_time - state['start_time']

        return elapsed >= required_duration

    def register_artifact(self, artifact_type: str, timestamp: Optional[float] = None):
        """Register a detected artifact for combined pattern detection"""
        if timestamp is None:
            timestamp = time.time()

        self._recent_artifacts.append({
            'type': artifact_type,
            'timestamp': timestamp,
        })

    def check_combined_pattern(
        self,
        state_name: str,
        artifacts: List[str],
        window: float = 2.0
    ) -> bool:
        """
        Check for combined pattern (state + artifacts)

        Args:
            state_name: Required mental state
            artifacts: List of required artifacts
            window: Time window to check

        Returns:
            True if combined pattern detected
        """
        current_time = time.time()

        # Check if state is active
        if state_name not in self._active_states:
            return False

        state = self._active_states[state_name]
        if current_time - state['last_seen'] > 1.0:
            return False

        # Check for required artifacts in window
        recent = [
            a for a in self._recent_artifacts
            if current_time - a['timestamp'] <= window
        ]

        artifact_types = [a['type'] for a in recent]

        return all(art in artifact_types for art in artifacts)

    def register_callback(
        self,
        pattern_name: str,
        callback: Callable[[DetectedPattern], None]
    ):
        """Register callback for when a pattern is detected"""
        if pattern_name not in self._callbacks:
            self._callbacks[pattern_name] = []
        self._callbacks[pattern_name].append(callback)

    def _trigger_callbacks(self, pattern_name: str, pattern: DetectedPattern):
        """Trigger registered callbacks for a pattern"""
        if pattern_name in self._callbacks:
            for callback in self._callbacks[pattern_name]:
                try:
                    callback(pattern)
                except Exception as e:
                    logger.error(f"Callback error for {pattern_name}: {e}")

    def get_history(
        self,
        pattern_name: Optional[str] = None,
        limit: int = 100
    ) -> List[DetectedPattern]:
        """Get pattern detection history"""
        history = list(self._history)

        if pattern_name:
            history = [p for p in history if p.name == pattern_name]

        return history[-limit:]

    def add_pattern(self, pattern: PatternDefinition):
        """Add a new pattern definition"""
        self._patterns[pattern.name] = pattern
        logger.info(f"Added pattern: {pattern.name}")

    def remove_pattern(self, name: str):
        """Remove a pattern definition"""
        if name in self._patterns:
            del self._patterns[name]
            logger.info(f"Removed pattern: {name}")

    def set_threshold(self, pattern_name: str, threshold: float):
        """Update confidence threshold for a pattern"""
        if pattern_name in self._patterns:
            self._patterns[pattern_name].confidence_threshold = threshold
            logger.info(f"Updated threshold for {pattern_name}: {threshold}")

    def get_active_patterns(self) -> List[str]:
        """Get currently active pattern names"""
        current_time = time.time()
        active = []

        for name, state in self._active_states.items():
            if current_time - state['last_seen'] < 1.0:
                active.append(name)

        return active

    @property
    def patterns(self) -> Dict[str, PatternDefinition]:
        """Get all pattern definitions"""
        return self._patterns.copy()
