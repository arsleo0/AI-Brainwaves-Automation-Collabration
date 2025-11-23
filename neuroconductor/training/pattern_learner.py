"""
Pattern Learner - ML model for personal patterns
Train custom mental commands using machine learning
"""

import numpy as np
import json
import os
from dataclasses import dataclass, field
from typing import Optional, Dict, List, Any
import time
import pickle

from loguru import logger

try:
    from sklearn.ensemble import RandomForestClassifier
    from sklearn.preprocessing import StandardScaler
    from sklearn.model_selection import cross_val_score
    SKLEARN_AVAILABLE = True
except ImportError:
    SKLEARN_AVAILABLE = False
    logger.warning("scikit-learn not available - pattern learning disabled")


@dataclass
class CustomPattern:
    """A custom trained pattern"""
    name: str
    description: str
    samples: int
    accuracy: float
    created_at: str
    features_mean: Dict[str, float] = field(default_factory=dict)


@dataclass
class TrainingSample:
    """A single training sample"""
    pattern_name: str
    features: np.ndarray
    timestamp: float


class PatternLearner:
    """
    Machine learning system for custom pattern recognition

    Allows users to train personal mental commands by
    recording samples and building a classifier.
    """

    def __init__(self, model_dir: str = "config/user_profiles/models"):
        self.model_dir = model_dir

        # Training data
        self._samples: Dict[str, List[TrainingSample]] = {}

        # Models
        self._classifier = None
        self._scaler = None

        # Pattern registry
        self._patterns: Dict[str, CustomPattern] = {}

        # Recording state
        self._recording_pattern: Optional[str] = None
        self._recording_samples: List[np.ndarray] = []

        # Ensure model directory exists
        os.makedirs(model_dir, exist_ok=True)

    def start_recording(self, pattern_name: str, description: str = ""):
        """
        Start recording samples for a pattern

        Args:
            pattern_name: Name for the new pattern
            description: Optional description
        """
        if self._recording_pattern:
            logger.warning(f"Already recording pattern: {self._recording_pattern}")
            return

        self._recording_pattern = pattern_name
        self._recording_samples = []

        # Initialize sample storage
        if pattern_name not in self._samples:
            self._samples[pattern_name] = []

        logger.info(f"Started recording pattern: {pattern_name}")

    def add_sample(self, features: np.ndarray):
        """
        Add a sample to current recording

        Args:
            features: Feature vector for the sample
        """
        if not self._recording_pattern:
            return

        self._recording_samples.append(features)

        # Store as training sample
        sample = TrainingSample(
            pattern_name=self._recording_pattern,
            features=features,
            timestamp=time.time()
        )
        self._samples[self._recording_pattern].append(sample)

    def stop_recording(self) -> int:
        """
        Stop recording and return sample count

        Returns:
            Number of samples recorded
        """
        if not self._recording_pattern:
            return 0

        count = len(self._recording_samples)
        pattern_name = self._recording_pattern

        logger.info(f"Stopped recording {pattern_name}: {count} samples")

        self._recording_pattern = None
        self._recording_samples = []

        return count

    def record_pattern(
        self,
        pattern_name: str,
        samples: int = 20,
        sample_callback: Optional[Any] = None
    ) -> int:
        """
        Record a specified number of samples for a pattern

        Args:
            pattern_name: Name for the pattern
            samples: Number of samples to collect
            sample_callback: Callback to get feature vectors

        Returns:
            Number of samples actually recorded
        """
        self.start_recording(pattern_name)

        collected = 0
        if sample_callback:
            for _ in range(samples):
                features = sample_callback()
                if features is not None:
                    self.add_sample(features)
                    collected += 1
                time.sleep(0.1)

        self.stop_recording()
        return collected

    def train(self) -> Dict[str, Any]:
        """
        Train classifier on collected samples

        Returns:
            Training results with accuracy
        """
        if not SKLEARN_AVAILABLE:
            logger.error("scikit-learn required for training")
            return {'error': 'sklearn not available'}

        # Prepare training data
        X = []
        y = []

        for pattern_name, samples in self._samples.items():
            for sample in samples:
                X.append(sample.features)
                y.append(pattern_name)

        if len(X) < 10:
            return {'error': 'Not enough samples (need at least 10)'}

        X = np.array(X)
        y = np.array(y)

        # Scale features
        self._scaler = StandardScaler()
        X_scaled = self._scaler.fit_transform(X)

        # Train classifier
        self._classifier = RandomForestClassifier(
            n_estimators=100,
            max_depth=10,
            random_state=42
        )

        # Cross-validation
        scores = cross_val_score(self._classifier, X_scaled, y, cv=5)
        accuracy = np.mean(scores)

        # Fit on all data
        self._classifier.fit(X_scaled, y)

        # Update pattern registry
        for pattern_name in self._samples.keys():
            pattern_samples = [s for s in self._samples[pattern_name]]

            if pattern_samples:
                features = np.array([s.features for s in pattern_samples])
                features_mean = {
                    f'feature_{i}': float(np.mean(features[:, i]))
                    for i in range(features.shape[1])
                }
            else:
                features_mean = {}

            self._patterns[pattern_name] = CustomPattern(
                name=pattern_name,
                description="",
                samples=len(pattern_samples),
                accuracy=accuracy,
                created_at=time.strftime('%Y-%m-%d %H:%M:%S'),
                features_mean=features_mean,
            )

        logger.info(f"Training complete: accuracy={accuracy:.2f}")

        return {
            'accuracy': accuracy,
            'cv_scores': scores.tolist(),
            'patterns': list(self._patterns.keys()),
            'total_samples': len(X),
        }

    def predict(self, features: np.ndarray) -> Optional[Dict[str, Any]]:
        """
        Predict pattern from features

        Args:
            features: Feature vector

        Returns:
            Prediction with confidence or None
        """
        if self._classifier is None:
            return None

        # Scale features
        features_scaled = self._scaler.transform([features])

        # Predict
        prediction = self._classifier.predict(features_scaled)[0]

        # Get probabilities
        probabilities = self._classifier.predict_proba(features_scaled)[0]
        confidence = max(probabilities)

        # Get all class probabilities
        class_probs = dict(zip(self._classifier.classes_, probabilities))

        return {
            'pattern': prediction,
            'confidence': float(confidence),
            'probabilities': class_probs,
        }

    def save_model(self, filename: str = "custom_patterns.pkl"):
        """Save trained model to file"""
        if self._classifier is None:
            logger.warning("No model to save")
            return

        filepath = os.path.join(self.model_dir, filename)

        model_data = {
            'classifier': self._classifier,
            'scaler': self._scaler,
            'patterns': self._patterns,
        }

        with open(filepath, 'wb') as f:
            pickle.dump(model_data, f)

        logger.info(f"Saved model to {filepath}")

    def load_model(self, filename: str = "custom_patterns.pkl") -> bool:
        """Load trained model from file"""
        filepath = os.path.join(self.model_dir, filename)

        if not os.path.exists(filepath):
            logger.warning(f"Model file not found: {filepath}")
            return False

        try:
            with open(filepath, 'rb') as f:
                model_data = pickle.load(f)

            self._classifier = model_data['classifier']
            self._scaler = model_data['scaler']
            self._patterns = model_data['patterns']

            logger.info(f"Loaded model from {filepath}")
            return True

        except Exception as e:
            logger.error(f"Error loading model: {e}")
            return False

    def get_patterns(self) -> List[Dict[str, Any]]:
        """Get list of trained patterns"""
        return [
            {
                'name': p.name,
                'description': p.description,
                'samples': p.samples,
                'accuracy': p.accuracy,
                'created_at': p.created_at,
            }
            for p in self._patterns.values()
        ]

    def delete_pattern(self, pattern_name: str) -> bool:
        """Delete a pattern and its samples"""
        if pattern_name in self._samples:
            del self._samples[pattern_name]

        if pattern_name in self._patterns:
            del self._patterns[pattern_name]
            logger.info(f"Deleted pattern: {pattern_name}")
            return True

        return False

    def get_sample_count(self, pattern_name: Optional[str] = None) -> int:
        """Get number of samples"""
        if pattern_name:
            return len(self._samples.get(pattern_name, []))
        return sum(len(samples) for samples in self._samples.values())

    @property
    def is_trained(self) -> bool:
        return self._classifier is not None

    @property
    def is_recording(self) -> bool:
        return self._recording_pattern is not None


def extract_features(powers: Dict[str, float], state: Dict[str, float]) -> np.ndarray:
    """
    Extract feature vector from EEG data

    Args:
        powers: Band power values
        state: Mental state metrics

    Returns:
        Feature vector
    """
    features = [
        # Band powers
        powers.get('delta_relative', 0),
        powers.get('theta_relative', 0),
        powers.get('alpha_relative', 0),
        powers.get('beta_relative', 0),
        powers.get('gamma_relative', 0),

        # Ratios
        powers.get('beta_relative', 0) / max(powers.get('alpha_relative', 0.01), 0.01),
        powers.get('alpha_relative', 0) / max(powers.get('theta_relative', 0.01), 0.01),

        # State metrics
        state.get('focus_score', 0),
        state.get('relaxation_score', 0),
        state.get('coherence', 0),
    ]

    return np.array(features)
