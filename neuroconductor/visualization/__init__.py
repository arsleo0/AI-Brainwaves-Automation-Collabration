"""
NeuroConductor Visualization Module
Real-time EEG visualization and dashboard
"""

from .realtime_monitor import RealtimeMonitor, EEGPlot
from .dashboard import run_dashboard

__all__ = [
    'RealtimeMonitor',
    'EEGPlot',
    'run_dashboard',
]
