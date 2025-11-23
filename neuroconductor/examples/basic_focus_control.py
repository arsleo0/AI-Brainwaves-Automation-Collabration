#!/usr/bin/env python3
"""
Basic Focus Control Example
Demonstrates simple focus-based command triggering
"""

import time
import asyncio
from loguru import logger

# Add parent directory to path
import sys
sys.path.insert(0, '..')

from neuroconductor.core import MuseConnector, SignalProcessor, StateAnalyzer, PatternDetector
from neuroconductor.orchestration import CommandMapper, ActionType, Command


def main():
    """Basic focus control example"""
    print("=" * 50)
    print("NeuroConductor - Basic Focus Control")
    print("=" * 50)
    print()
    print("This example demonstrates detecting focus states")
    print("and triggering simple keyboard commands.")
    print()

    # Initialize components
    logger.info("Initializing components...")

    muse = MuseConnector()
    processor = SignalProcessor()
    analyzer = StateAnalyzer()
    detector = PatternDetector()
    mapper = CommandMapper()

    # Set up custom command for focus
    mapper.add_mapping(
        'focus',
        Command(
            name='space_press',
            action_type=ActionType.KEYBOARD,
            parameters={'key': 'space'}
        )
    )

    # Connect to Muse
    print("Connecting to Muse...")
    if not muse.connect():
        print("Failed to connect. Running in simulation mode.")

    print("\nStarted! Focus to trigger space key press.")
    print("Press Ctrl+C to stop.\n")

    # Track last trigger time for debounce
    last_trigger = 0
    cooldown = 2.0  # seconds

    try:
        while True:
            # Get EEG data
            raw_data = muse.get_latest(n_samples=256)  # 1 second

            if len(raw_data) < 256:
                time.sleep(0.1)
                continue

            # Process signal
            eeg_data = processor.process(raw_data)

            # Skip if artifact detected
            if eeg_data.artifact_detected:
                logger.debug("Artifact detected, skipping")
                continue

            # Analyze mental state
            state = analyzer.analyze(eeg_data)

            # Display current state
            print(f"\rFocus: {state.focus_score:.0%} | "
                  f"Relax: {state.relaxation_score:.0%} | "
                  f"State: {state.dominant_state:10}", end='')

            # Detect patterns
            patterns = detector.detect(eeg_data)

            # Check for focus pattern
            for pattern in patterns:
                if pattern.name == 'focus':
                    current_time = time.time()

                    # Apply cooldown
                    if current_time - last_trigger >= cooldown:
                        print(f"\n>>> FOCUS DETECTED! Confidence: {pattern.confidence:.2f}")

                        # Execute command
                        asyncio.run(mapper.execute(pattern))

                        last_trigger = current_time

            time.sleep(0.1)

    except KeyboardInterrupt:
        print("\n\nStopping...")

    finally:
        muse.disconnect()
        print("Disconnected from Muse.")


if __name__ == "__main__":
    main()
