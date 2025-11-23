"""
Muse-2 LSL Streaming Connector
Handles Bluetooth connection and data streaming from Muse headband
"""

import asyncio
import numpy as np
from dataclasses import dataclass, field
from typing import Optional, Callable, List, Dict, Any
from collections import deque
import threading
import time

from loguru import logger

try:
    from muselsl import stream, list_muses
    from pylsl import StreamInlet, resolve_byprop
    MUSE_AVAILABLE = True
except ImportError:
    MUSE_AVAILABLE = False
    logger.warning("muselsl not available - using simulation mode")


@dataclass
class MuseDevice:
    """Represents a discovered Muse device"""
    name: str
    address: str
    rssi: int = 0

    def __str__(self):
        return f"{self.name} ({self.address})"


@dataclass
class EEGSample:
    """Single EEG sample with all channels"""
    timestamp: float
    channels: np.ndarray  # [TP9, AF7, AF8, TP10, AUX]

    @property
    def tp9(self) -> float:
        return self.channels[0]

    @property
    def af7(self) -> float:
        return self.channels[1]

    @property
    def af8(self) -> float:
        return self.channels[2]

    @property
    def tp10(self) -> float:
        return self.channels[3]


class MuseConnector:
    """
    Connects to Muse-2 headband and streams EEG data via LSL

    Usage:
        muse = MuseConnector()
        muse.connect()

        while True:
            data = muse.get_latest(n_samples=256)
            # Process data...
    """

    # Muse 2 channel names
    CHANNEL_NAMES = ['TP9', 'AF7', 'AF8', 'TP10', 'AUX']

    # Default sample rate for Muse 2
    DEFAULT_SAMPLE_RATE = 256

    def __init__(
        self,
        device_name: Optional[str] = None,
        buffer_size: int = 2560,  # 10 seconds at 256 Hz
        stream_name: str = "NeuroConductor"
    ):
        self.device_name = device_name
        self.buffer_size = buffer_size
        self.stream_name = stream_name

        self._inlet: Optional[StreamInlet] = None
        self._buffer: deque = deque(maxlen=buffer_size)
        self._running = False
        self._thread: Optional[threading.Thread] = None
        self._callbacks: List[Callable[[EEGSample], None]] = []

        self.sample_rate = self.DEFAULT_SAMPLE_RATE
        self.connected = False
        self.device: Optional[MuseDevice] = None

        # Connection quality tracking
        self._last_sample_time = 0
        self._samples_received = 0
        self._connection_quality = 0.0

    def scan(self, timeout: float = 10.0) -> List[MuseDevice]:
        """Scan for available Muse devices"""
        if not MUSE_AVAILABLE:
            logger.warning("Muse scanning not available - returning simulated device")
            return [MuseDevice(name="Muse-Simulator", address="00:00:00:00:00:00")]

        logger.info(f"Scanning for Muse devices (timeout: {timeout}s)...")

        try:
            muses = list_muses(timeout)
            devices = []

            for muse in muses:
                device = MuseDevice(
                    name=muse.get('name', 'Unknown'),
                    address=muse.get('address', ''),
                    rssi=muse.get('rssi', 0)
                )
                devices.append(device)
                logger.info(f"Found device: {device}")

            return devices

        except Exception as e:
            logger.error(f"Error scanning for devices: {e}")
            return []

    def connect(self, device: Optional[MuseDevice] = None) -> bool:
        """
        Connect to Muse device and start LSL stream

        Args:
            device: Specific device to connect to. If None, uses first available.

        Returns:
            True if connection successful
        """
        if self.connected:
            logger.warning("Already connected to a device")
            return True

        try:
            if not MUSE_AVAILABLE:
                logger.info("Starting simulated Muse stream")
                self._start_simulation()
                return True

            # Start the Muse LSL stream
            if device:
                self.device = device
                logger.info(f"Connecting to {device}...")
            else:
                logger.info("Connecting to first available Muse...")

            # Start streaming in background thread
            stream_thread = threading.Thread(
                target=self._start_muse_stream,
                args=(device,),
                daemon=True
            )
            stream_thread.start()

            # Wait for stream to be available
            time.sleep(2)

            # Connect to LSL stream
            if not self._connect_to_lsl():
                logger.error("Failed to connect to LSL stream")
                return False

            # Start data collection thread
            self._start_collection()

            self.connected = True
            logger.info("Successfully connected to Muse")
            return True

        except Exception as e:
            logger.error(f"Connection failed: {e}")
            return False

    def _start_muse_stream(self, device: Optional[MuseDevice] = None):
        """Start the muselsl stream"""
        try:
            if device:
                stream(device.address)
            else:
                stream()
        except Exception as e:
            logger.error(f"Muse stream error: {e}")

    def _connect_to_lsl(self, timeout: float = 10.0) -> bool:
        """Connect to LSL EEG stream"""
        logger.info("Looking for EEG stream...")

        streams = resolve_byprop('type', 'EEG', timeout=timeout)

        if not streams:
            logger.error("No EEG stream found")
            return False

        self._inlet = StreamInlet(streams[0], max_chunklen=12)

        # Get stream info
        info = self._inlet.info()
        self.sample_rate = info.nominal_srate()

        logger.info(f"Connected to stream: {info.name()} @ {self.sample_rate} Hz")
        return True

    def _start_collection(self):
        """Start the data collection thread"""
        self._running = True
        self._thread = threading.Thread(target=self._collection_loop, daemon=True)
        self._thread.start()

    def _collection_loop(self):
        """Main data collection loop"""
        while self._running:
            try:
                # Pull chunk of samples
                samples, timestamps = self._inlet.pull_chunk(
                    timeout=1.0,
                    max_samples=32
                )

                if samples:
                    for sample, ts in zip(samples, timestamps):
                        eeg_sample = EEGSample(
                            timestamp=ts,
                            channels=np.array(sample)
                        )
                        self._buffer.append(eeg_sample)
                        self._samples_received += 1
                        self._last_sample_time = time.time()

                        # Call registered callbacks
                        for callback in self._callbacks:
                            try:
                                callback(eeg_sample)
                            except Exception as e:
                                logger.error(f"Callback error: {e}")

                    # Update connection quality
                    self._update_connection_quality()

            except Exception as e:
                logger.error(f"Collection error: {e}")
                time.sleep(0.1)

    def _start_simulation(self):
        """Start simulated EEG data for testing"""
        self._running = True
        self._thread = threading.Thread(target=self._simulation_loop, daemon=True)
        self._thread.start()
        self.connected = True
        self.device = MuseDevice(name="Simulator", address="00:00:00:00:00:00")

    def _simulation_loop(self):
        """Generate simulated EEG data"""
        t = 0
        dt = 1.0 / self.sample_rate

        while self._running:
            # Generate realistic-looking EEG with multiple frequency components
            channels = []

            for _ in range(5):  # 5 channels
                # Mix of frequency bands
                delta = 20 * np.sin(2 * np.pi * 2 * t)      # 2 Hz
                theta = 10 * np.sin(2 * np.pi * 6 * t)      # 6 Hz
                alpha = 15 * np.sin(2 * np.pi * 10 * t)     # 10 Hz
                beta = 5 * np.sin(2 * np.pi * 20 * t)       # 20 Hz
                noise = np.random.normal(0, 2)              # Random noise

                channels.append(delta + theta + alpha + beta + noise)

            sample = EEGSample(
                timestamp=time.time(),
                channels=np.array(channels)
            )

            self._buffer.append(sample)
            self._samples_received += 1
            self._last_sample_time = time.time()

            # Call callbacks
            for callback in self._callbacks:
                try:
                    callback(sample)
                except Exception as e:
                    logger.error(f"Callback error: {e}")

            t += dt
            time.sleep(dt)

    def _update_connection_quality(self):
        """Update connection quality metric"""
        if self._last_sample_time == 0:
            self._connection_quality = 0.0
            return

        # Quality based on time since last sample
        time_since_sample = time.time() - self._last_sample_time
        if time_since_sample < 0.1:
            self._connection_quality = 1.0
        elif time_since_sample < 0.5:
            self._connection_quality = 0.8
        elif time_since_sample < 1.0:
            self._connection_quality = 0.5
        else:
            self._connection_quality = 0.0

    def get_latest(self, n_samples: Optional[int] = None) -> np.ndarray:
        """
        Get latest EEG samples

        Args:
            n_samples: Number of samples to return. If None, returns all buffered.

        Returns:
            Array of shape (n_samples, n_channels)
        """
        if not self._buffer:
            return np.array([])

        if n_samples is None:
            samples = list(self._buffer)
        else:
            samples = list(self._buffer)[-n_samples:]

        if not samples:
            return np.array([])

        return np.array([s.channels for s in samples])

    def get_timestamps(self, n_samples: Optional[int] = None) -> np.ndarray:
        """Get timestamps for latest samples"""
        if not self._buffer:
            return np.array([])

        if n_samples is None:
            samples = list(self._buffer)
        else:
            samples = list(self._buffer)[-n_samples:]

        return np.array([s.timestamp for s in samples])

    def register_callback(self, callback: Callable[[EEGSample], None]):
        """Register callback for new samples"""
        self._callbacks.append(callback)

    def unregister_callback(self, callback: Callable[[EEGSample], None]):
        """Unregister a callback"""
        if callback in self._callbacks:
            self._callbacks.remove(callback)

    @property
    def connection_quality(self) -> float:
        """Get current connection quality (0-1)"""
        self._update_connection_quality()
        return self._connection_quality

    @property
    def samples_received(self) -> int:
        """Get total number of samples received"""
        return self._samples_received

    def disconnect(self):
        """Disconnect from Muse and stop streaming"""
        self._running = False

        if self._thread:
            self._thread.join(timeout=2.0)

        if self._inlet:
            self._inlet.close_stream()
            self._inlet = None

        self.connected = False
        self._buffer.clear()

        logger.info("Disconnected from Muse")

    def __enter__(self):
        self.connect()
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        self.disconnect()


class MultiMuseConnector:
    """
    Connect to multiple Muse devices for collaborative BCI

    Usage:
        multi = MultiMuseConnector()
        multi.add_device('user1', 'Muse-XXXX')
        multi.add_device('user2', 'Muse-YYYY')

        while True:
            data = multi.get_all_latest()
            # Process synchronized data...
    """

    def __init__(self):
        self._connectors: Dict[str, MuseConnector] = {}

    def add_device(self, user_id: str, device_name: str):
        """Add a device for a user"""
        connector = MuseConnector(device_name=device_name)
        self._connectors[user_id] = connector

    def connect_all(self) -> bool:
        """Connect to all registered devices"""
        success = True
        for user_id, connector in self._connectors.items():
            if not connector.connect():
                logger.error(f"Failed to connect device for {user_id}")
                success = False
        return success

    def get_all_latest(self, n_samples: Optional[int] = None) -> Dict[str, np.ndarray]:
        """Get latest data from all devices"""
        return {
            user_id: connector.get_latest(n_samples)
            for user_id, connector in self._connectors.items()
        }

    def disconnect_all(self):
        """Disconnect all devices"""
        for connector in self._connectors.values():
            connector.disconnect()
