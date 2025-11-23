"""
Mental State Analyzer
High-level analysis of mental states from EEG patterns
"""

import numpy as np
from dataclasses import dataclass, field
from typing import Optional, Dict, List, Any
from collections import deque
import time

from loguru import logger

from .signal_processor import EEGData, BandPowers


@dataclass
class EmotionState:
    """Emotional state estimation from EEG"""
    valence: float = 0.0      # -1 (negative) to 1 (positive)
    arousal: float = 0.0      # 0 (calm) to 1 (excited)
    dominance: float = 0.5    # 0 (submissive) to 1 (dominant)
    confidence: float = 0.0   # Confidence in estimation


@dataclass
class MentalState:
    """Complete mental state analysis"""
    # Primary metrics (0-1 scale)
    focus_score: float = 0.0
    relaxation_score: float = 0.0
    creativity_score: float = 0.0
    fatigue_score: float = 0.0

    # Flow state metrics
    flow_probability: float = 0.0
    coherence: float = 0.0

    # Derived states
    dominant_state: str = "neutral"
    secondary_state: Optional[str] = None

    # Raw data
    band_powers: Optional[BandPowers] = None
    emotion: Optional[EmotionState] = None

    # Quality & timing
    signal_quality: float = 0.0
    timestamp: float = field(default_factory=time.time)

    def to_dict(self) -> Dict[str, Any]:
        return {
            'focus_score': self.focus_score,
            'relaxation_score': self.relaxation_score,
            'creativity_score': self.creativity_score,
            'fatigue_score': self.fatigue_score,
            'flow_probability': self.flow_probability,
            'coherence': self.coherence,
            'dominant_state': self.dominant_state,
            'secondary_state': self.secondary_state,
            'signal_quality': self.signal_quality,
            'timestamp': self.timestamp,
        }


class StateAnalyzer:
    """
    Analyzes EEG data to determine mental states

    Provides high-level mental state scores and classifications
    based on frequency band patterns and their relationships.
    """

    def __init__(
        self,
        baseline: Optional[Dict[str, float]] = None,
        enable_emotion: bool = False,
        smoothing_window: int = 5
    ):
        self.baseline = baseline or self._default_baseline()
        self.enable_emotion = enable_emotion
        self.smoothing_window = smoothing_window

        # History for smoothing
        self._history: deque = deque(maxlen=smoothing_window)

        # Calibration data
        self._calibration_data: Dict[str, List[float]] = {}

        # Long-term tracking for fatigue
        self._session_start = time.time()
        self._fatigue_baseline = None

    def _default_baseline(self) -> Dict[str, float]:
        """Default baseline values for band powers"""
        return {
            'delta': 0.25,
            'theta': 0.20,
            'alpha': 0.25,
            'beta': 0.20,
            'gamma': 0.10,
        }

    def analyze(self, eeg_data: EEGData) -> MentalState:
        """
        Analyze EEG data and return mental state

        Args:
            eeg_data: Processed EEG data

        Returns:
            MentalState with all metrics
        """
        powers = eeg_data.average_powers

        # Calculate primary metrics
        focus = self._calculate_focus(powers)
        relaxation = self._calculate_relaxation(powers)
        creativity = self._calculate_creativity(powers)
        fatigue = self._calculate_fatigue(powers)

        # Calculate flow state
        flow = self._calculate_flow(powers, focus, relaxation)
        coherence = self._calculate_coherence(eeg_data)

        # Determine dominant state
        dominant, secondary = self._determine_states(
            focus, relaxation, creativity, fatigue
        )

        # Emotion detection (optional)
        emotion = None
        if self.enable_emotion:
            emotion = self._analyze_emotion(powers)

        state = MentalState(
            focus_score=focus,
            relaxation_score=relaxation,
            creativity_score=creativity,
            fatigue_score=fatigue,
            flow_probability=flow,
            coherence=coherence,
            dominant_state=dominant,
            secondary_state=secondary,
            band_powers=powers,
            emotion=emotion,
            signal_quality=eeg_data.signal_quality,
            timestamp=time.time(),
        )

        # Apply smoothing
        self._history.append(state)
        smoothed = self._smooth_state(state)

        return smoothed

    def _calculate_focus(self, powers: BandPowers) -> float:
        """
        Calculate focus score

        High focus: High beta, low alpha/theta
        """
        # Beta to alpha+theta ratio
        beta = powers.beta_relative
        alpha = powers.alpha_relative
        theta = powers.theta_relative

        # Normalize relative to baseline
        beta_norm = beta / self.baseline['beta']
        alpha_norm = alpha / self.baseline['alpha']
        theta_norm = theta / self.baseline['theta']

        # Focus formula: high beta, low alpha/theta
        focus = beta_norm / (1 + 0.5 * alpha_norm + 0.3 * theta_norm)

        # Normalize to 0-1
        return min(1.0, max(0.0, focus / 3.0))

    def _calculate_relaxation(self, powers: BandPowers) -> float:
        """
        Calculate relaxation score

        High relaxation: High alpha, low beta
        """
        alpha = powers.alpha_relative
        theta = powers.theta_relative
        beta = powers.beta_relative

        # Normalize
        alpha_norm = alpha / self.baseline['alpha']
        theta_norm = theta / self.baseline['theta']
        beta_norm = beta / self.baseline['beta']

        # Relaxation formula: high alpha/theta, low beta
        relaxation = (alpha_norm + 0.5 * theta_norm) / (1 + 0.5 * beta_norm)

        return min(1.0, max(0.0, relaxation / 2.5))

    def _calculate_creativity(self, powers: BandPowers) -> float:
        """
        Calculate creativity score

        Creative state: Alpha-theta balance, moderate beta
        """
        alpha = powers.alpha_relative
        theta = powers.theta_relative
        beta = powers.beta_relative

        # Alpha-theta ratio close to 1 indicates creative state
        if theta > 0.01:
            alpha_theta_balance = 1.0 - abs(1.0 - alpha / theta) / 2
        else:
            alpha_theta_balance = 0.0

        # Moderate beta is good for creativity
        beta_factor = 1.0 - abs(0.3 - beta) / 0.3

        creativity = alpha_theta_balance * 0.7 + beta_factor * 0.3

        return min(1.0, max(0.0, creativity))

    def _calculate_fatigue(self, powers: BandPowers) -> float:
        """
        Calculate mental fatigue score

        Fatigue indicators: High theta, low beta, decreased alpha
        """
        theta = powers.theta_relative
        alpha = powers.alpha_relative
        beta = powers.beta_relative

        # Time-based fatigue factor
        session_duration = (time.time() - self._session_start) / 3600  # hours
        time_factor = min(1.0, session_duration / 2)  # Max at 2 hours

        # EEG-based fatigue
        theta_norm = theta / self.baseline['theta']
        beta_norm = beta / self.baseline['beta']

        eeg_fatigue = theta_norm / (1 + beta_norm)
        eeg_fatigue = min(1.0, eeg_fatigue / 2.0)

        # Combine factors
        fatigue = 0.6 * eeg_fatigue + 0.4 * time_factor

        return min(1.0, max(0.0, fatigue))

    def _calculate_flow(
        self,
        powers: BandPowers,
        focus: float,
        relaxation: float
    ) -> float:
        """
        Calculate probability of flow state

        Flow: Balance of focus and relaxation, with moderate challenge
        """
        # Flow requires both focus and some relaxation
        if focus < 0.3 or relaxation < 0.2:
            return 0.0

        # Optimal balance for flow
        balance = 1.0 - abs(focus - relaxation - 0.2)

        # Gamma activity associated with peak performance
        gamma = powers.gamma_relative
        gamma_factor = min(1.0, gamma / 0.15)

        flow = balance * 0.7 + gamma_factor * 0.3

        return min(1.0, max(0.0, flow))

    def _calculate_coherence(self, eeg_data: EEGData) -> float:
        """
        Calculate neural coherence

        Higher coherence indicates more organized brain activity
        """
        if len(eeg_data.band_powers) < 2:
            return 0.5

        # Compare power patterns across channels
        powers_list = [bp.to_dict() for bp in eeg_data.band_powers[:4]]

        # Calculate variance across channels
        variances = []
        for band in ['alpha', 'beta', 'theta']:
            values = [p[f'{band}_relative'] for p in powers_list]
            if len(values) > 1:
                variance = np.var(values)
                variances.append(variance)

        if not variances:
            return 0.5

        # Low variance = high coherence
        avg_variance = np.mean(variances)
        coherence = 1.0 - min(1.0, avg_variance * 10)

        return coherence

    def _determine_states(
        self,
        focus: float,
        relaxation: float,
        creativity: float,
        fatigue: float
    ) -> tuple:
        """Determine dominant and secondary mental states"""
        states = {
            'focused': focus,
            'relaxed': relaxation,
            'creative': creativity,
            'fatigued': fatigue,
        }

        # Sort by score
        sorted_states = sorted(
            states.items(),
            key=lambda x: x[1],
            reverse=True
        )

        dominant = sorted_states[0][0]

        # Secondary state if score is significant
        secondary = None
        if len(sorted_states) > 1 and sorted_states[1][1] > 0.3:
            secondary = sorted_states[1][0]

        # Special states
        if focus < 0.2 and relaxation < 0.2:
            dominant = 'neutral'

        return dominant, secondary

    def _analyze_emotion(self, powers: BandPowers) -> EmotionState:
        """
        Analyze emotional state from EEG

        Based on frontal alpha asymmetry and other patterns
        """
        alpha = powers.alpha_relative
        beta = powers.beta_relative
        theta = powers.theta_relative

        # Valence: Approach (positive) vs withdrawal (negative)
        # Higher left frontal alpha = positive valence
        # This is simplified - real implementation would need channel-specific
        valence = (alpha - 0.25) * 2  # Normalize around baseline
        valence = max(-1.0, min(1.0, valence))

        # Arousal: Based on beta/alpha ratio
        if alpha > 0.01:
            arousal = beta / alpha
            arousal = min(1.0, arousal / 2.0)
        else:
            arousal = 0.5

        # Dominance: Based on beta power
        dominance = min(1.0, beta / 0.3)

        # Confidence based on signal quality
        confidence = min(0.7, powers.alpha_relative + powers.beta_relative)

        return EmotionState(
            valence=valence,
            arousal=arousal,
            dominance=dominance,
            confidence=confidence
        )

    def _smooth_state(self, current: MentalState) -> MentalState:
        """Apply temporal smoothing to state"""
        if len(self._history) < 2:
            return current

        # Exponential moving average
        alpha = 0.3

        prev = self._history[-2]

        return MentalState(
            focus_score=alpha * current.focus_score + (1 - alpha) * prev.focus_score,
            relaxation_score=alpha * current.relaxation_score + (1 - alpha) * prev.relaxation_score,
            creativity_score=alpha * current.creativity_score + (1 - alpha) * prev.creativity_score,
            fatigue_score=alpha * current.fatigue_score + (1 - alpha) * prev.fatigue_score,
            flow_probability=alpha * current.flow_probability + (1 - alpha) * prev.flow_probability,
            coherence=alpha * current.coherence + (1 - alpha) * prev.coherence,
            dominant_state=current.dominant_state,
            secondary_state=current.secondary_state,
            band_powers=current.band_powers,
            emotion=current.emotion,
            signal_quality=current.signal_quality,
            timestamp=current.timestamp,
        )

    def calibrate(self, state_name: str, eeg_data: EEGData):
        """
        Record calibration data for a specific state

        Args:
            state_name: Name of state being calibrated (e.g., 'rest', 'focus')
            eeg_data: EEG data during calibration
        """
        powers = eeg_data.average_powers

        if state_name not in self._calibration_data:
            self._calibration_data[state_name] = []

        self._calibration_data[state_name].append({
            'delta': powers.delta_relative,
            'theta': powers.theta_relative,
            'alpha': powers.alpha_relative,
            'beta': powers.beta_relative,
            'gamma': powers.gamma_relative,
        })

    def apply_calibration(self):
        """Apply collected calibration data to update baselines"""
        if 'rest' in self._calibration_data:
            rest_data = self._calibration_data['rest']
            if rest_data:
                # Update baseline from rest state
                self.baseline = {
                    'delta': np.mean([d['delta'] for d in rest_data]),
                    'theta': np.mean([d['theta'] for d in rest_data]),
                    'alpha': np.mean([d['alpha'] for d in rest_data]),
                    'beta': np.mean([d['beta'] for d in rest_data]),
                    'gamma': np.mean([d['gamma'] for d in rest_data]),
                }
                logger.info(f"Updated baseline from calibration: {self.baseline}")

    def reset_session(self):
        """Reset session tracking (e.g., for fatigue calculation)"""
        self._session_start = time.time()
        self._history.clear()

    def get_session_duration(self) -> float:
        """Get current session duration in seconds"""
        return time.time() - self._session_start

    def get_average_state(self, window: int = 10) -> MentalState:
        """Get average state over recent history"""
        if not self._history:
            return MentalState()

        recent = list(self._history)[-window:]

        return MentalState(
            focus_score=np.mean([s.focus_score for s in recent]),
            relaxation_score=np.mean([s.relaxation_score for s in recent]),
            creativity_score=np.mean([s.creativity_score for s in recent]),
            fatigue_score=np.mean([s.fatigue_score for s in recent]),
            flow_probability=np.mean([s.flow_probability for s in recent]),
            coherence=np.mean([s.coherence for s in recent]),
            dominant_state=recent[-1].dominant_state,
            secondary_state=recent[-1].secondary_state,
            signal_quality=np.mean([s.signal_quality for s in recent]),
            timestamp=time.time(),
        )
