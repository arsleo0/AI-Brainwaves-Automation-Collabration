"""
NeuroConductor Core Module
EEG signal acquisition, processing, and analysis
"""

from .muse_connector import MuseConnector, MuseDevice
from .signal_processor import SignalProcessor, EEGData, BandPowers
from .pattern_detector import PatternDetector, DetectedPattern
from .state_analyzer import StateAnalyzer, MentalState, EmotionState

__all__ = [
    'MuseConnector',
    'MuseDevice',
    'SignalProcessor',
    'EEGData',
    'BandPowers',
    'PatternDetector',
    'DetectedPattern',
    'StateAnalyzer',
    'MentalState',
    'EmotionState',
]
