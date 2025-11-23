"""
EEG Signal Processing Module
Filtering, FFT, and feature extraction from raw EEG data
"""

import numpy as np
from scipy import signal
from scipy.fft import rfft, rfftfreq
from dataclasses import dataclass, field
from typing import Optional, Dict, List, Tuple
from enum import Enum

from loguru import logger


class FrequencyBand(Enum):
    """EEG frequency bands"""
    DELTA = "delta"
    THETA = "theta"
    ALPHA = "alpha"
    BETA = "beta"
    GAMMA = "gamma"


@dataclass
class BandPowers:
    """Power values for each frequency band"""
    delta: float = 0.0      # 0.5-4 Hz
    theta: float = 0.0      # 4-8 Hz
    alpha: float = 0.0      # 8-13 Hz
    beta: float = 0.0       # 13-30 Hz
    gamma: float = 0.0      # 30-100 Hz

    # Relative powers (sum to 1.0)
    delta_relative: float = 0.0
    theta_relative: float = 0.0
    alpha_relative: float = 0.0
    beta_relative: float = 0.0
    gamma_relative: float = 0.0

    def to_dict(self) -> Dict[str, float]:
        return {
            'delta': self.delta,
            'theta': self.theta,
            'alpha': self.alpha,
            'beta': self.beta,
            'gamma': self.gamma,
            'delta_relative': self.delta_relative,
            'theta_relative': self.theta_relative,
            'alpha_relative': self.alpha_relative,
            'beta_relative': self.beta_relative,
            'gamma_relative': self.gamma_relative,
        }

    def get_relative(self, band: str) -> float:
        """Get relative power for a band"""
        return getattr(self, f"{band}_relative", 0.0)


@dataclass
class EEGData:
    """Processed EEG data for a time window"""
    raw: np.ndarray                    # Raw signal (samples x channels)
    filtered: np.ndarray               # Filtered signal
    band_powers: List[BandPowers]      # Per-channel band powers
    average_powers: BandPowers         # Average across channels
    timestamps: np.ndarray             # Sample timestamps
    sample_rate: float                 # Sampling rate

    # Quality metrics
    signal_quality: float = 0.0        # 0-1 quality score
    artifact_detected: bool = False

    @property
    def duration(self) -> float:
        """Duration of data in seconds"""
        return len(self.raw) / self.sample_rate

    @property
    def n_channels(self) -> int:
        """Number of channels"""
        return self.raw.shape[1] if len(self.raw.shape) > 1 else 1


class SignalProcessor:
    """
    Process raw EEG signals from Muse-2

    Performs:
    - Bandpass filtering
    - Artifact removal
    - FFT and power spectral density
    - Band power extraction
    """

    # Frequency band definitions (Hz)
    BAND_RANGES = {
        FrequencyBand.DELTA: (0.5, 4),
        FrequencyBand.THETA: (4, 8),
        FrequencyBand.ALPHA: (8, 13),
        FrequencyBand.BETA: (13, 30),
        FrequencyBand.GAMMA: (30, 100),
    }

    def __init__(
        self,
        sample_rate: float = 256,
        window_size: float = 1.0,
        filter_order: int = 4,
        notch_freq: float = 60.0,
        low_cutoff: float = 0.5,
        high_cutoff: float = 100.0
    ):
        self.sample_rate = sample_rate
        self.window_size = window_size
        self.filter_order = filter_order
        self.notch_freq = notch_freq
        self.low_cutoff = low_cutoff
        self.high_cutoff = high_cutoff

        # Pre-compute filter coefficients
        self._init_filters()

        # Artifact detection thresholds
        self.artifact_threshold = 100  # microvolts
        self.flatline_threshold = 0.1

    def _init_filters(self):
        """Initialize filter coefficients"""
        nyquist = self.sample_rate / 2

        # Bandpass filter
        low = self.low_cutoff / nyquist
        high = min(self.high_cutoff / nyquist, 0.99)
        self._bp_b, self._bp_a = signal.butter(
            self.filter_order, [low, high], btype='band'
        )

        # Notch filter for power line noise
        notch_freq_norm = self.notch_freq / nyquist
        if notch_freq_norm < 1.0:
            self._notch_b, self._notch_a = signal.iirnotch(
                notch_freq_norm, Q=30
            )
        else:
            self._notch_b = self._notch_a = None

    def process(
        self,
        raw_data: np.ndarray,
        timestamps: Optional[np.ndarray] = None
    ) -> EEGData:
        """
        Process raw EEG data

        Args:
            raw_data: Raw EEG data (samples x channels)
            timestamps: Optional sample timestamps

        Returns:
            Processed EEGData object
        """
        if raw_data.size == 0:
            return self._empty_result()

        # Ensure 2D array
        if raw_data.ndim == 1:
            raw_data = raw_data.reshape(-1, 1)

        n_samples, n_channels = raw_data.shape

        # Generate timestamps if not provided
        if timestamps is None:
            timestamps = np.arange(n_samples) / self.sample_rate

        # Apply filters
        filtered = self._apply_filters(raw_data)

        # Detect artifacts
        artifact_detected = self._detect_artifacts(filtered)

        # Calculate band powers for each channel
        channel_powers = []
        for ch in range(n_channels):
            powers = self._calculate_band_powers(filtered[:, ch])
            channel_powers.append(powers)

        # Average across channels (excluding AUX)
        avg_powers = self._average_powers(channel_powers[:4])  # First 4 channels

        # Calculate signal quality
        quality = self._calculate_quality(filtered, artifact_detected)

        return EEGData(
            raw=raw_data,
            filtered=filtered,
            band_powers=channel_powers,
            average_powers=avg_powers,
            timestamps=timestamps,
            sample_rate=self.sample_rate,
            signal_quality=quality,
            artifact_detected=artifact_detected
        )

    def _apply_filters(self, data: np.ndarray) -> np.ndarray:
        """Apply bandpass and notch filters"""
        # Bandpass filter
        filtered = signal.filtfilt(self._bp_b, self._bp_a, data, axis=0)

        # Notch filter
        if self._notch_b is not None:
            filtered = signal.filtfilt(
                self._notch_b, self._notch_a, filtered, axis=0
            )

        return filtered

    def _calculate_band_powers(self, channel_data: np.ndarray) -> BandPowers:
        """Calculate power in each frequency band for a single channel"""
        n_samples = len(channel_data)

        if n_samples < 4:
            return BandPowers()

        # Compute FFT
        fft_vals = rfft(channel_data)
        fft_freqs = rfftfreq(n_samples, 1.0 / self.sample_rate)

        # Power spectral density
        psd = np.abs(fft_vals) ** 2 / n_samples

        # Calculate power in each band
        powers = {}
        total_power = 0.0

        for band, (low, high) in self.BAND_RANGES.items():
            # Find frequency indices for this band
            idx = np.where((fft_freqs >= low) & (fft_freqs <= high))[0]

            if len(idx) > 0:
                band_power = np.mean(psd[idx])
            else:
                band_power = 0.0

            powers[band.value] = band_power
            total_power += band_power

        # Calculate relative powers
        if total_power > 0:
            relative = {k: v / total_power for k, v in powers.items()}
        else:
            relative = {k: 0.0 for k in powers}

        return BandPowers(
            delta=powers['delta'],
            theta=powers['theta'],
            alpha=powers['alpha'],
            beta=powers['beta'],
            gamma=powers['gamma'],
            delta_relative=relative['delta'],
            theta_relative=relative['theta'],
            alpha_relative=relative['alpha'],
            beta_relative=relative['beta'],
            gamma_relative=relative['gamma'],
        )

    def _average_powers(self, channel_powers: List[BandPowers]) -> BandPowers:
        """Average band powers across channels"""
        if not channel_powers:
            return BandPowers()

        n = len(channel_powers)

        return BandPowers(
            delta=sum(p.delta for p in channel_powers) / n,
            theta=sum(p.theta for p in channel_powers) / n,
            alpha=sum(p.alpha for p in channel_powers) / n,
            beta=sum(p.beta for p in channel_powers) / n,
            gamma=sum(p.gamma for p in channel_powers) / n,
            delta_relative=sum(p.delta_relative for p in channel_powers) / n,
            theta_relative=sum(p.theta_relative for p in channel_powers) / n,
            alpha_relative=sum(p.alpha_relative for p in channel_powers) / n,
            beta_relative=sum(p.beta_relative for p in channel_powers) / n,
            gamma_relative=sum(p.gamma_relative for p in channel_powers) / n,
        )

    def _detect_artifacts(self, data: np.ndarray) -> bool:
        """Detect common EEG artifacts"""
        # Check for amplitude artifacts (blinks, muscle)
        if np.max(np.abs(data)) > self.artifact_threshold:
            return True

        # Check for flatline
        if np.std(data) < self.flatline_threshold:
            return True

        return False

    def _calculate_quality(self, data: np.ndarray, artifact: bool) -> float:
        """Calculate signal quality score (0-1)"""
        if artifact:
            return 0.3

        # Based on signal characteristics
        std = np.std(data)

        # Good range for EEG is roughly 10-50 µV
        if 5 < std < 100:
            quality = 1.0
        elif 2 < std < 200:
            quality = 0.7
        else:
            quality = 0.3

        return quality

    def _empty_result(self) -> EEGData:
        """Return empty result for invalid input"""
        return EEGData(
            raw=np.array([]),
            filtered=np.array([]),
            band_powers=[],
            average_powers=BandPowers(),
            timestamps=np.array([]),
            sample_rate=self.sample_rate,
            signal_quality=0.0,
            artifact_detected=False
        )

    def detect_blink(self, data: np.ndarray, channels: List[int] = [1, 2]) -> bool:
        """
        Detect eye blink artifact

        Args:
            data: EEG data (samples x channels)
            channels: Channel indices to check (default: AF7, AF8)
        """
        if data.size == 0:
            return False

        for ch in channels:
            if ch < data.shape[1]:
                channel_data = data[:, ch]

                # Blinks are characterized by large amplitude deflections
                if np.max(np.abs(channel_data)) > self.artifact_threshold:
                    return True

        return False

    def detect_jaw_clench(self, data: np.ndarray, channels: List[int] = [0, 3]) -> bool:
        """
        Detect jaw clench artifact

        Args:
            data: EEG data (samples x channels)
            channels: Channel indices to check (default: TP9, TP10)
        """
        if data.size == 0:
            return False

        for ch in channels:
            if ch < data.shape[1]:
                channel_data = data[:, ch]

                # Jaw clenches show high-frequency muscle activity
                high_freq_power = self._get_high_freq_power(channel_data)

                if high_freq_power > 50:  # Threshold for muscle artifact
                    return True

        return False

    def _get_high_freq_power(self, data: np.ndarray) -> float:
        """Get power in high frequency range (muscle artifact)"""
        if len(data) < 4:
            return 0.0

        fft_vals = rfft(data)
        fft_freqs = rfftfreq(len(data), 1.0 / self.sample_rate)
        psd = np.abs(fft_vals) ** 2

        # High frequency (>30 Hz) indicative of muscle
        high_idx = np.where(fft_freqs > 30)[0]

        if len(high_idx) > 0:
            return np.mean(psd[high_idx])
        return 0.0

    def get_psd(
        self,
        data: np.ndarray,
        nperseg: int = 256
    ) -> Tuple[np.ndarray, np.ndarray]:
        """
        Get power spectral density using Welch's method

        Args:
            data: Single channel data
            nperseg: Segment length for Welch's method

        Returns:
            Tuple of (frequencies, psd)
        """
        freqs, psd = signal.welch(
            data,
            fs=self.sample_rate,
            nperseg=min(nperseg, len(data))
        )
        return freqs, psd

    def compute_coherence(
        self,
        data1: np.ndarray,
        data2: np.ndarray,
        nperseg: int = 256
    ) -> Tuple[np.ndarray, np.ndarray]:
        """
        Compute coherence between two channels

        Returns:
            Tuple of (frequencies, coherence)
        """
        freqs, coh = signal.coherence(
            data1, data2,
            fs=self.sample_rate,
            nperseg=min(nperseg, len(data1))
        )
        return freqs, coh
