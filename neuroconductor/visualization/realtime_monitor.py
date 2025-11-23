"""
Real-time EEG Monitor
Live visualization of EEG signals and brain states
"""

import numpy as np
from typing import Optional, Dict, List, Any
from collections import deque
import time

from loguru import logger

try:
    import plotly.graph_objects as go
    from plotly.subplots import make_subplots
    PLOTLY_AVAILABLE = True
except ImportError:
    PLOTLY_AVAILABLE = False


class EEGPlot:
    """
    Real-time EEG plotting using Plotly

    Creates interactive plots for:
    - Raw EEG waveforms
    - Frequency spectrum
    - Band powers
    """

    CHANNEL_NAMES = ['TP9', 'AF7', 'AF8', 'TP10']
    CHANNEL_COLORS = ['#FF6B6B', '#4ECDC4', '#45B7D1', '#96CEB4']

    def __init__(
        self,
        window_seconds: float = 5.0,
        sample_rate: int = 256
    ):
        self.window_seconds = window_seconds
        self.sample_rate = sample_rate
        self.buffer_size = int(window_seconds * sample_rate)

        # Data buffers
        self._eeg_buffer: deque = deque(maxlen=self.buffer_size)
        self._time_buffer: deque = deque(maxlen=self.buffer_size)

    def update(self, data: np.ndarray, timestamp: Optional[float] = None):
        """
        Update plot data

        Args:
            data: EEG data (samples x channels)
            timestamp: Optional timestamp
        """
        if timestamp is None:
            timestamp = time.time()

        for i, sample in enumerate(data):
            self._eeg_buffer.append(sample)
            self._time_buffer.append(timestamp + i / self.sample_rate)

    def create_eeg_figure(self) -> go.Figure:
        """Create EEG waveform figure"""
        if not self._eeg_buffer:
            return go.Figure()

        data = np.array(list(self._eeg_buffer))
        times = np.array(list(self._time_buffer))

        # Normalize time to window
        times = times - times[0]

        fig = go.Figure()

        for i, (name, color) in enumerate(zip(self.CHANNEL_NAMES, self.CHANNEL_COLORS)):
            if i < data.shape[1]:
                fig.add_trace(go.Scatter(
                    x=times,
                    y=data[:, i],
                    name=name,
                    line=dict(color=color, width=1),
                    mode='lines'
                ))

        fig.update_layout(
            title='Real-time EEG',
            xaxis_title='Time (s)',
            yaxis_title='Amplitude (μV)',
            height=400,
            showlegend=True,
            legend=dict(orientation='h', yanchor='bottom', y=1.02),
            margin=dict(l=50, r=20, t=60, b=50),
        )

        return fig

    def create_spectrum_figure(
        self,
        freqs: np.ndarray,
        psd: np.ndarray
    ) -> go.Figure:
        """Create frequency spectrum figure"""
        fig = go.Figure()

        fig.add_trace(go.Scatter(
            x=freqs,
            y=psd,
            fill='tozeroy',
            line=dict(color='#667eea'),
        ))

        # Add band regions
        bands = [
            ('Delta', 0.5, 4, 'rgba(255, 107, 107, 0.2)'),
            ('Theta', 4, 8, 'rgba(78, 205, 196, 0.2)'),
            ('Alpha', 8, 13, 'rgba(69, 183, 209, 0.2)'),
            ('Beta', 13, 30, 'rgba(150, 206, 180, 0.2)'),
            ('Gamma', 30, 50, 'rgba(255, 230, 109, 0.2)'),
        ]

        for name, low, high, color in bands:
            fig.add_vrect(
                x0=low, x1=high,
                fillcolor=color,
                layer='below',
                line_width=0,
                annotation_text=name,
                annotation_position='top',
            )

        fig.update_layout(
            title='Frequency Spectrum',
            xaxis_title='Frequency (Hz)',
            yaxis_title='Power',
            height=300,
            margin=dict(l=50, r=20, t=60, b=50),
        )

        return fig

    def create_bands_figure(self, powers: Dict[str, float]) -> go.Figure:
        """Create band powers bar chart"""
        bands = ['Delta', 'Theta', 'Alpha', 'Beta', 'Gamma']
        colors = ['#FF6B6B', '#4ECDC4', '#45B7D1', '#96CEB4', '#FFE66D']

        values = [
            powers.get('delta_relative', 0),
            powers.get('theta_relative', 0),
            powers.get('alpha_relative', 0),
            powers.get('beta_relative', 0),
            powers.get('gamma_relative', 0),
        ]

        fig = go.Figure(data=[
            go.Bar(
                x=bands,
                y=values,
                marker_color=colors,
                text=[f'{v:.0%}' for v in values],
                textposition='auto',
            )
        ])

        fig.update_layout(
            title='Band Powers',
            yaxis_title='Relative Power',
            yaxis=dict(range=[0, 1]),
            height=300,
            margin=dict(l=50, r=20, t=60, b=50),
        )

        return fig


class RealtimeMonitor:
    """
    Complete real-time monitoring system

    Combines multiple visualizations and state display
    """

    def __init__(self, sample_rate: int = 256):
        self.sample_rate = sample_rate
        self._plot = EEGPlot(sample_rate=sample_rate)

        # State tracking
        self._current_state: Dict[str, Any] = {}
        self._command_history: List[Dict[str, Any]] = []

    def update_eeg(self, data: np.ndarray):
        """Update EEG data"""
        self._plot.update(data)

    def update_state(self, state: Dict[str, Any]):
        """Update mental state"""
        self._current_state = state

    def add_command(self, command: Dict[str, Any]):
        """Add command to history"""
        self._command_history.append({
            'timestamp': time.time(),
            **command
        })

        # Keep last 100
        if len(self._command_history) > 100:
            self._command_history = self._command_history[-100:]

    def create_dashboard_figures(self) -> Dict[str, go.Figure]:
        """Create all dashboard figures"""
        figures = {
            'eeg': self._plot.create_eeg_figure(),
        }

        return figures

    def get_state_metrics(self) -> Dict[str, float]:
        """Get current state metrics for display"""
        return {
            'focus': self._current_state.get('focus_score', 0),
            'relaxation': self._current_state.get('relaxation_score', 0),
            'creativity': self._current_state.get('creativity_score', 0),
            'fatigue': self._current_state.get('fatigue_score', 0),
            'flow': self._current_state.get('flow_probability', 0),
        }

    def get_command_history(self, limit: int = 10) -> List[Dict[str, Any]]:
        """Get recent command history"""
        return self._command_history[-limit:]
