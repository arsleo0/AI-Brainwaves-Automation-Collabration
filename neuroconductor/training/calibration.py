"""
Personal Baseline Calibration
Establishes individual baselines for mental state detection
"""

import numpy as np
import json
import os
from dataclasses import dataclass, field
from typing import Optional, Dict, List, Any
from datetime import datetime
import time

from loguru import logger

from ..core.signal_processor import SignalProcessor, BandPowers


@dataclass
class CalibrationSession:
    """Represents a calibration session"""
    state: str
    duration: float
    samples: List[BandPowers] = field(default_factory=list)
    start_time: float = 0
    end_time: float = 0

    @property
    def is_complete(self) -> bool:
        return len(self.samples) > 0 and self.end_time > 0


@dataclass
class CalibrationProfile:
    """Complete calibration profile for a user"""
    user_id: str
    created_at: str
    baselines: Dict[str, Dict[str, float]]
    thresholds: Dict[str, float]
    sessions: List[Dict[str, Any]] = field(default_factory=list)


class Calibration:
    """
    Personal baseline calibration system

    Guides user through calibration phases and calculates
    personalized thresholds for mental state detection.
    """

    # Calibration phases
    PHASES = [
        {
            'name': 'rest',
            'instruction': 'Relax and breathe normally. Clear your mind.',
            'duration': 30,
        },
        {
            'name': 'focus',
            'instruction': 'Focus intensely on a single point or mental task.',
            'duration': 60,
        },
        {
            'name': 'meditation',
            'instruction': 'Enter a calm, meditative state. Focus on your breath.',
            'duration': 60,
        },
    ]

    def __init__(
        self,
        processor: Optional[SignalProcessor] = None,
        profile_dir: str = "config/user_profiles"
    ):
        self.processor = processor or SignalProcessor()
        self.profile_dir = profile_dir

        self._sessions: Dict[str, CalibrationSession] = {}
        self._current_phase: Optional[str] = None
        self._profile: Optional[CalibrationProfile] = None

        # Ensure profile directory exists
        os.makedirs(profile_dir, exist_ok=True)

    def start_phase(self, phase_name: str, duration: Optional[float] = None):
        """
        Start a calibration phase

        Args:
            phase_name: Name of the phase ('rest', 'focus', 'meditation')
            duration: Override duration in seconds
        """
        # Find phase config
        phase_config = next(
            (p for p in self.PHASES if p['name'] == phase_name),
            None
        )

        if not phase_config:
            logger.error(f"Unknown calibration phase: {phase_name}")
            return

        phase_duration = duration or phase_config['duration']

        self._sessions[phase_name] = CalibrationSession(
            state=phase_name,
            duration=phase_duration,
            start_time=time.time()
        )

        self._current_phase = phase_name
        logger.info(f"Started calibration phase: {phase_name} ({phase_duration}s)")

    def add_sample(self, powers: BandPowers):
        """Add a sample to the current calibration phase"""
        if not self._current_phase:
            return

        session = self._sessions.get(self._current_phase)
        if session:
            session.samples.append(powers)

    def end_phase(self):
        """End the current calibration phase"""
        if not self._current_phase:
            return

        session = self._sessions.get(self._current_phase)
        if session:
            session.end_time = time.time()
            logger.info(
                f"Ended calibration phase: {self._current_phase} "
                f"({len(session.samples)} samples)"
            )

        self._current_phase = None

    def calculate_baselines(self) -> Dict[str, Dict[str, float]]:
        """
        Calculate baselines from calibration sessions

        Returns:
            Dict mapping state names to band power baselines
        """
        baselines = {}

        for state_name, session in self._sessions.items():
            if not session.samples:
                continue

            # Calculate mean for each band
            baselines[state_name] = {
                'delta': np.mean([s.delta_relative for s in session.samples]),
                'theta': np.mean([s.theta_relative for s in session.samples]),
                'alpha': np.mean([s.alpha_relative for s in session.samples]),
                'beta': np.mean([s.beta_relative for s in session.samples]),
                'gamma': np.mean([s.gamma_relative for s in session.samples]),
            }

            # Also calculate std for thresholding
            baselines[f"{state_name}_std"] = {
                'delta': np.std([s.delta_relative for s in session.samples]),
                'theta': np.std([s.theta_relative for s in session.samples]),
                'alpha': np.std([s.alpha_relative for s in session.samples]),
                'beta': np.std([s.beta_relative for s in session.samples]),
                'gamma': np.std([s.gamma_relative for s in session.samples]),
            }

        return baselines

    def calculate_thresholds(
        self,
        baselines: Dict[str, Dict[str, float]]
    ) -> Dict[str, float]:
        """
        Calculate detection thresholds from baselines

        Returns:
            Dict mapping pattern names to confidence thresholds
        """
        thresholds = {}

        # Focus threshold based on difference from rest
        if 'rest' in baselines and 'focus' in baselines:
            beta_diff = baselines['focus']['beta'] - baselines['rest']['beta']
            # Higher difference = we can use lower threshold
            thresholds['focus'] = max(0.6, 0.8 - beta_diff)

        # Meditation threshold
        if 'rest' in baselines and 'meditation' in baselines:
            alpha_diff = baselines['meditation']['alpha'] - baselines['rest']['alpha']
            thresholds['meditation'] = max(0.6, 0.8 - alpha_diff)

        # Default thresholds
        thresholds.setdefault('focus', 0.75)
        thresholds.setdefault('meditation', 0.70)
        thresholds.setdefault('creative_flow', 0.70)
        thresholds.setdefault('drowsy', 0.80)

        return thresholds

    def create_profile(self, user_id: str) -> CalibrationProfile:
        """
        Create a calibration profile from collected data

        Args:
            user_id: User identifier

        Returns:
            CalibrationProfile with baselines and thresholds
        """
        baselines = self.calculate_baselines()
        thresholds = self.calculate_thresholds(baselines)

        # Session summaries
        sessions = []
        for name, session in self._sessions.items():
            sessions.append({
                'state': name,
                'duration': session.duration,
                'samples': len(session.samples),
                'start_time': session.start_time,
                'end_time': session.end_time,
            })

        profile = CalibrationProfile(
            user_id=user_id,
            created_at=datetime.now().isoformat(),
            baselines=baselines,
            thresholds=thresholds,
            sessions=sessions,
        )

        self._profile = profile
        return profile

    def save_profile(self, profile: CalibrationProfile, filename: Optional[str] = None):
        """Save calibration profile to file"""
        if not filename:
            filename = f"{profile.user_id}_calibration.json"

        filepath = os.path.join(self.profile_dir, filename)

        data = {
            'user_id': profile.user_id,
            'created_at': profile.created_at,
            'baselines': profile.baselines,
            'thresholds': profile.thresholds,
            'sessions': profile.sessions,
        }

        with open(filepath, 'w') as f:
            json.dump(data, f, indent=2)

        logger.info(f"Saved calibration profile to {filepath}")

    def load_profile(self, filepath: str) -> Optional[CalibrationProfile]:
        """Load calibration profile from file"""
        try:
            with open(filepath, 'r') as f:
                data = json.load(f)

            profile = CalibrationProfile(
                user_id=data['user_id'],
                created_at=data['created_at'],
                baselines=data['baselines'],
                thresholds=data['thresholds'],
                sessions=data.get('sessions', []),
            )

            self._profile = profile
            logger.info(f"Loaded calibration profile for {profile.user_id}")
            return profile

        except Exception as e:
            logger.error(f"Error loading profile: {e}")
            return None

    def get_instruction(self, phase_name: str) -> str:
        """Get instruction text for a phase"""
        phase = next(
            (p for p in self.PHASES if p['name'] == phase_name),
            None
        )
        return phase['instruction'] if phase else ""

    def get_progress(self) -> Dict[str, Any]:
        """Get calibration progress"""
        completed = [
            name for name, session in self._sessions.items()
            if session.is_complete
        ]

        return {
            'completed': completed,
            'current': self._current_phase,
            'remaining': [
                p['name'] for p in self.PHASES
                if p['name'] not in completed and p['name'] != self._current_phase
            ],
            'total_phases': len(self.PHASES),
        }

    @property
    def profile(self) -> Optional[CalibrationProfile]:
        return self._profile


def main():
    """Run calibration from command line"""
    import argparse

    parser = argparse.ArgumentParser(description='NeuroConductor Calibration')
    parser.add_argument('--user', default='default', help='User ID')
    parser.add_argument('--output', help='Output profile path')

    args = parser.parse_args()

    calibration = Calibration()

    print("=" * 50)
    print("NeuroConductor Calibration")
    print("=" * 50)
    print()

    # Run through phases
    for phase in Calibration.PHASES:
        print(f"\nPhase: {phase['name'].title()}")
        print(f"Duration: {phase['duration']} seconds")
        print(f"\nInstruction: {phase['instruction']}")
        print()

        input("Press Enter to start...")

        calibration.start_phase(phase['name'])

        # Simulate data collection
        print(f"Collecting data for {phase['duration']} seconds...")
        for _ in range(phase['duration']):
            # Would collect real data here
            powers = BandPowers(
                delta_relative=0.2 + 0.1 * np.random.random(),
                theta_relative=0.2 + 0.1 * np.random.random(),
                alpha_relative=0.2 + 0.1 * np.random.random(),
                beta_relative=0.2 + 0.1 * np.random.random(),
                gamma_relative=0.1 + 0.05 * np.random.random(),
            )
            calibration.add_sample(powers)
            time.sleep(1)

        calibration.end_phase()
        print("Phase complete!")

    # Create and save profile
    profile = calibration.create_profile(args.user)

    output_path = args.output or f"config/user_profiles/{args.user}_calibration.json"
    calibration.save_profile(profile, os.path.basename(output_path))

    print()
    print("=" * 50)
    print("Calibration Complete!")
    print("=" * 50)
    print(f"\nProfile saved to: {output_path}")
    print(f"\nCalculated thresholds:")
    for name, threshold in profile.thresholds.items():
        print(f"  {name}: {threshold:.2f}")


if __name__ == "__main__":
    main()
