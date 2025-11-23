"""
Focus Trainer - Neurofeedback Exercises
Train focus and relaxation abilities through real-time feedback
"""

import numpy as np
from dataclasses import dataclass, field
from typing import Optional, Dict, List, Any, Callable
import time

from loguru import logger


@dataclass
class NeurofeedbackSession:
    """Represents a neurofeedback training session"""
    exercise: str
    target_metric: str
    target_value: float
    duration: float
    scores: List[float] = field(default_factory=list)
    timestamps: List[float] = field(default_factory=list)
    start_time: float = 0
    end_time: float = 0

    @property
    def average_score(self) -> float:
        return np.mean(self.scores) if self.scores else 0.0

    @property
    def time_above_target(self) -> float:
        if not self.scores:
            return 0.0
        return sum(1 for s in self.scores if s >= self.target_value) / len(self.scores)


class FocusTrainer:
    """
    Neurofeedback training system

    Provides exercises to:
    - Improve focus and concentration
    - Enhance relaxation ability
    - Train specific mental states
    """

    # Built-in exercises
    EXERCISES = {
        'focus_basic': {
            'name': 'Basic Focus',
            'description': 'Maintain high beta/low alpha for sustained focus',
            'target_metric': 'focus_score',
            'target_value': 0.7,
            'duration': 120,
            'difficulty': 'beginner',
        },
        'focus_advanced': {
            'name': 'Advanced Focus',
            'description': 'Achieve and maintain deep focus state',
            'target_metric': 'focus_score',
            'target_value': 0.85,
            'duration': 180,
            'difficulty': 'advanced',
        },
        'relaxation_basic': {
            'name': 'Basic Relaxation',
            'description': 'Increase alpha waves for calm focus',
            'target_metric': 'relaxation_score',
            'target_value': 0.6,
            'duration': 120,
            'difficulty': 'beginner',
        },
        'alpha_enhancement': {
            'name': 'Alpha Enhancement',
            'description': 'Boost alpha power for relaxed awareness',
            'target_metric': 'alpha_relative',
            'target_value': 0.35,
            'duration': 180,
            'difficulty': 'intermediate',
        },
        'flow_state': {
            'name': 'Flow State Training',
            'description': 'Balance focus and relaxation for flow',
            'target_metric': 'flow_probability',
            'target_value': 0.6,
            'duration': 300,
            'difficulty': 'advanced',
        },
        'theta_meditation': {
            'name': 'Theta Meditation',
            'description': 'Increase theta for deep meditation',
            'target_metric': 'theta_relative',
            'target_value': 0.25,
            'duration': 300,
            'difficulty': 'intermediate',
        },
    }

    def __init__(self):
        self._current_session: Optional[NeurofeedbackSession] = None
        self._session_history: List[NeurofeedbackSession] = []
        self._feedback_callback: Optional[Callable] = None

        # Achievement tracking
        self._best_scores: Dict[str, float] = {}
        self._total_training_time: float = 0

    def list_exercises(self) -> List[Dict[str, Any]]:
        """Get list of available exercises"""
        return [
            {
                'id': ex_id,
                'name': ex['name'],
                'description': ex['description'],
                'duration': ex['duration'],
                'difficulty': ex['difficulty'],
                'best_score': self._best_scores.get(ex_id, 0.0),
            }
            for ex_id, ex in self.EXERCISES.items()
        ]

    def start_session(
        self,
        exercise_id: str,
        custom_duration: Optional[float] = None
    ) -> bool:
        """
        Start a neurofeedback training session

        Args:
            exercise_id: ID of exercise to start
            custom_duration: Override duration in seconds

        Returns:
            True if session started successfully
        """
        if self._current_session:
            logger.warning("Session already in progress")
            return False

        if exercise_id not in self.EXERCISES:
            logger.error(f"Unknown exercise: {exercise_id}")
            return False

        exercise = self.EXERCISES[exercise_id]

        self._current_session = NeurofeedbackSession(
            exercise=exercise_id,
            target_metric=exercise['target_metric'],
            target_value=exercise['target_value'],
            duration=custom_duration or exercise['duration'],
            start_time=time.time(),
        )

        logger.info(f"Started training session: {exercise['name']}")
        return True

    def update(self, metrics: Dict[str, float]):
        """
        Update session with current metrics

        Args:
            metrics: Current mental state metrics
        """
        if not self._current_session:
            return

        session = self._current_session
        current_time = time.time()

        # Check if session complete
        elapsed = current_time - session.start_time
        if elapsed >= session.duration:
            self.end_session()
            return

        # Get target metric value
        metric_value = metrics.get(session.target_metric, 0.0)

        # Calculate score (how close to target)
        if metric_value >= session.target_value:
            score = 1.0
        else:
            score = metric_value / session.target_value

        session.scores.append(score)
        session.timestamps.append(current_time)

        # Call feedback callback
        if self._feedback_callback:
            feedback = self._generate_feedback(metric_value, session)
            self._feedback_callback(feedback)

    def _generate_feedback(
        self,
        current_value: float,
        session: NeurofeedbackSession
    ) -> Dict[str, Any]:
        """Generate feedback for current state"""
        target = session.target_value
        elapsed = time.time() - session.start_time
        remaining = max(0, session.duration - elapsed)

        # Determine feedback type
        if current_value >= target:
            status = 'above_target'
            message = "Excellent! Maintain this state."
        elif current_value >= target * 0.8:
            status = 'near_target'
            message = "Good! Almost there."
        elif current_value >= target * 0.5:
            status = 'progressing'
            message = "Keep trying, you're making progress."
        else:
            status = 'below_target'
            message = "Relax and focus on the target state."

        return {
            'status': status,
            'message': message,
            'current_value': current_value,
            'target_value': target,
            'progress': current_value / target,
            'elapsed': elapsed,
            'remaining': remaining,
            'average_score': session.average_score,
            'time_above_target': session.time_above_target,
        }

    def end_session(self) -> Optional[NeurofeedbackSession]:
        """
        End the current session

        Returns:
            Completed session or None
        """
        if not self._current_session:
            return None

        session = self._current_session
        session.end_time = time.time()

        # Update statistics
        self._session_history.append(session)
        self._total_training_time += session.end_time - session.start_time

        # Update best score
        if session.average_score > self._best_scores.get(session.exercise, 0):
            self._best_scores[session.exercise] = session.average_score

        logger.info(
            f"Session complete: {session.exercise} "
            f"(avg score: {session.average_score:.2f}, "
            f"time above target: {session.time_above_target:.0%})"
        )

        self._current_session = None
        return session

    def set_feedback_callback(self, callback: Callable[[Dict[str, Any]], None]):
        """Set callback for real-time feedback"""
        self._feedback_callback = callback

    def get_session_stats(self) -> Dict[str, Any]:
        """Get overall training statistics"""
        return {
            'total_sessions': len(self._session_history),
            'total_training_time': self._total_training_time,
            'best_scores': self._best_scores.copy(),
            'exercises_completed': list(set(s.exercise for s in self._session_history)),
        }

    def get_history(
        self,
        exercise_id: Optional[str] = None,
        limit: int = 10
    ) -> List[Dict[str, Any]]:
        """Get session history"""
        history = self._session_history

        if exercise_id:
            history = [s for s in history if s.exercise == exercise_id]

        return [
            {
                'exercise': s.exercise,
                'average_score': s.average_score,
                'time_above_target': s.time_above_target,
                'duration': s.duration,
                'start_time': s.start_time,
            }
            for s in history[-limit:]
        ]

    @property
    def current_session(self) -> Optional[NeurofeedbackSession]:
        return self._current_session

    @property
    def is_training(self) -> bool:
        return self._current_session is not None


class GuidedMeditation:
    """
    Guided meditation with EEG feedback

    Provides audio/text guidance adapted to current brain state
    """

    SCRIPTS = {
        'basic_relaxation': [
            {'time': 0, 'text': "Find a comfortable position and close your eyes."},
            {'time': 10, 'text': "Take a deep breath in... and slowly exhale."},
            {'time': 20, 'text': "Let your shoulders relax and release any tension."},
            {'time': 30, 'text': "Focus on the sensation of your breath."},
            {'time': 60, 'text': "If your mind wanders, gently bring it back to your breath."},
            {'time': 90, 'text': "Notice the calm spreading through your body."},
            {'time': 120, 'text': "Continue breathing slowly and deeply."},
        ],
        'focus_training': [
            {'time': 0, 'text': "Sit upright and alert, eyes can be open or closed."},
            {'time': 10, 'text': "Choose a single point of focus - your breath, a word, or an image."},
            {'time': 20, 'text': "Direct all your attention to this focus point."},
            {'time': 40, 'text': "When thoughts arise, acknowledge them and return to your focus."},
            {'time': 60, 'text': "Strengthen your concentration. Let your focus sharpen."},
            {'time': 90, 'text': "Maintain this focused attention."},
        ],
    }

    def __init__(self):
        self._current_script: Optional[str] = None
        self._start_time: float = 0

    def start(self, script_name: str):
        """Start a guided meditation"""
        if script_name not in self.SCRIPTS:
            logger.error(f"Unknown script: {script_name}")
            return

        self._current_script = script_name
        self._start_time = time.time()

    def get_current_guidance(self) -> Optional[str]:
        """Get current guidance text based on elapsed time"""
        if not self._current_script:
            return None

        elapsed = time.time() - self._start_time
        script = self.SCRIPTS[self._current_script]

        # Find appropriate guidance
        current_guidance = None
        for item in script:
            if item['time'] <= elapsed:
                current_guidance = item['text']
            else:
                break

        return current_guidance

    def is_active(self) -> bool:
        return self._current_script is not None

    def stop(self):
        self._current_script = None
