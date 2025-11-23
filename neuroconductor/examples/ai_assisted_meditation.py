#!/usr/bin/env python3
"""
AI-Assisted Meditation Example
Demonstrates meditation with AI-generated guidance based on brain state
"""

import time
import asyncio
from loguru import logger

# Add parent directory to path
import sys
sys.path.insert(0, '..')

from neuroconductor.core import MuseConnector, SignalProcessor, StateAnalyzer
from neuroconductor.orchestration import AIConductor
from neuroconductor.training import FocusTrainer


async def main():
    """AI-assisted meditation example"""
    print("=" * 50)
    print("NeuroConductor - AI-Assisted Meditation")
    print("=" * 50)
    print()
    print("This example provides AI-generated meditation guidance")
    print("that adapts to your current brain state.")
    print()

    # Initialize components
    logger.info("Initializing components...")

    muse = MuseConnector()
    processor = SignalProcessor()
    analyzer = StateAnalyzer()
    ai_conductor = AIConductor()
    trainer = FocusTrainer()

    # Connect to Muse
    print("Connecting to Muse...")
    if not muse.connect():
        print("Failed to connect. Running in simulation mode.")

    # Session settings
    session_duration = 120  # 2 minutes
    guidance_interval = 15  # seconds

    print(f"\nStarting {session_duration}s meditation session...")
    print("Close your eyes and focus on your breath.")
    print("AI guidance will appear periodically.\n")

    await asyncio.sleep(3)  # Give user time to prepare

    # Start neurofeedback session
    trainer.start_session('relaxation_basic')

    session_start = time.time()
    last_guidance = 0

    try:
        while True:
            elapsed = time.time() - session_start

            # Check if session complete
            if elapsed >= session_duration:
                break

            # Get EEG data
            raw_data = muse.get_latest(n_samples=256)

            if len(raw_data) < 256:
                await asyncio.sleep(0.1)
                continue

            # Process and analyze
            eeg_data = processor.process(raw_data)
            state = analyzer.analyze(eeg_data)

            # Update trainer
            trainer.update({
                'relaxation_score': state.relaxation_score,
                'alpha_relative': state.band_powers.alpha_relative if state.band_powers else 0,
            })

            # Display progress
            remaining = session_duration - elapsed
            bar_length = 30
            progress = int((elapsed / session_duration) * bar_length)
            bar = "█" * progress + "░" * (bar_length - progress)

            print(f"\r[{bar}] {remaining:.0f}s | "
                  f"Relax: {state.relaxation_score:.0%} | "
                  f"Alpha: {state.band_powers.alpha_relative:.0%} ", end='')

            # Provide AI guidance periodically
            if time.time() - last_guidance >= guidance_interval:
                print()  # New line for guidance

                guidance = await ai_conductor.get_meditation_guidance(
                    current_state=state,
                    session_duration=elapsed,
                    goal='relaxation'
                )

                print(f"\n🧘 {guidance}\n")
                last_guidance = time.time()

            await asyncio.sleep(0.1)

    except KeyboardInterrupt:
        print("\n\nSession interrupted...")

    finally:
        # End session and show results
        session = trainer.end_session()

        print("\n" + "=" * 50)
        print("Session Complete!")
        print("=" * 50)

        if session:
            print(f"\nDuration: {session.duration:.0f}s")
            print(f"Average Score: {session.average_score:.0%}")
            print(f"Time Above Target: {session.time_above_target:.0%}")

            # Rating
            if session.average_score >= 0.8:
                rating = "Excellent! 🌟"
            elif session.average_score >= 0.6:
                rating = "Good session! 👍"
            elif session.average_score >= 0.4:
                rating = "Nice effort! Keep practicing."
            else:
                rating = "Keep trying, meditation takes practice."

            print(f"\n{rating}")

        # Get final AI analysis
        final_state = analyzer.get_average_state(window=10)
        print(f"\nFinal State: {final_state.dominant_state.title()}")

        if final_state.relaxation_score > 0.6:
            print("You achieved a good relaxation state. Well done!")
        else:
            print("Try to relax your jaw, shoulders, and forehead next time.")

        muse.disconnect()
        print("\nDisconnected from Muse.")


if __name__ == "__main__":
    asyncio.run(main())
