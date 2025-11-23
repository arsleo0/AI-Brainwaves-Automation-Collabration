#!/usr/bin/env python3
"""
Creative Flow Automation Example
Demonstrates automatic workflow triggering based on creative mental states
"""

import time
import asyncio
from loguru import logger

# Add parent directory to path
import sys
sys.path.insert(0, '..')

from neuroconductor.core import MuseConnector, SignalProcessor, StateAnalyzer, PatternDetector
from neuroconductor.orchestration import WorkflowEngine, AIConductor


async def main():
    """Creative flow automation example"""
    print("=" * 50)
    print("NeuroConductor - Creative Flow Automation")
    print("=" * 50)
    print()
    print("This example demonstrates automatic workflow triggering")
    print("when creative mental states are detected.")
    print()

    # Initialize components
    logger.info("Initializing components...")

    muse = MuseConnector()
    processor = SignalProcessor()
    analyzer = StateAnalyzer(enable_emotion=True)
    detector = PatternDetector()
    workflow_engine = WorkflowEngine()
    ai_conductor = AIConductor()

    # Custom callback for pattern detection
    def on_creative_flow(pattern):
        print(f"\n🎨 Creative flow detected! Confidence: {pattern.confidence:.2f}")
        print("   Triggering creative workflow...")

    # Register callback
    detector.register_callback('creative_flow', on_creative_flow)

    # Connect to Muse
    print("Connecting to Muse...")
    if not muse.connect():
        print("Failed to connect. Running in simulation mode.")

    print("\nStarted! Enter a creative state to trigger workflow.")
    print("(Relaxed focus with alpha-theta balance)")
    print("Press Ctrl+C to stop.\n")

    # Set activity context for AI
    ai_conductor.set_activity("creative_work")

    try:
        while True:
            # Get EEG data
            raw_data = muse.get_latest(n_samples=256)

            if len(raw_data) < 256:
                await asyncio.sleep(0.1)
                continue

            # Process signal
            eeg_data = processor.process(raw_data)

            if eeg_data.artifact_detected:
                continue

            # Analyze mental state
            state = analyzer.analyze(eeg_data)

            # Display current state with emotion
            emotion_str = ""
            if state.emotion:
                valence = "+" if state.emotion.valence > 0 else "-"
                emotion_str = f" | Emotion: {valence}{abs(state.emotion.valence):.1f}"

            print(f"\rCreativity: {state.creativity_score:.0%} | "
                  f"Flow: {state.flow_probability:.0%} | "
                  f"Alpha: {state.band_powers.alpha_relative:.0%}{emotion_str}    ", end='')

            # Detect patterns
            patterns = detector.detect(eeg_data)

            # Check for creative flow
            for pattern in patterns:
                if pattern.name == 'creative_flow':
                    # Trigger workflow
                    await workflow_engine.trigger('creative_flow')

                    # Get AI insight
                    insight = await ai_conductor.analyze_state(state, patterns)
                    print(f"\n   AI Insight: {insight.message}")

            # Check workflow exit conditions
            active = workflow_engine.get_active_workflows()
            if active:
                to_exit = await workflow_engine.check_conditions(state.dominant_state)
                for wf in to_exit:
                    await workflow_engine.stop(wf)
                    print(f"\n   Workflow '{wf}' completed.")

            # Run maintain actions
            await workflow_engine.run_maintain_actions()

            await asyncio.sleep(0.1)

    except KeyboardInterrupt:
        print("\n\nStopping...")

    finally:
        # Stop any active workflows
        for wf in workflow_engine.get_active_workflows():
            await workflow_engine.stop(wf)

        await workflow_engine.cleanup()
        muse.disconnect()
        print("Disconnected from Muse.")


if __name__ == "__main__":
    asyncio.run(main())
