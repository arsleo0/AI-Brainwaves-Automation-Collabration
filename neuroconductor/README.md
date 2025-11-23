# NeuroConductor 🧠⚡

> **Where Thought Becomes Action**

NeuroConductor is a revolutionary Brain-Computer Interface (BCI) system that transforms your Muse-2 headband into a powerful conductor's baton for orchestrating AI systems, automation workflows, and creative tools—all through the power of focused intention.

---

## The Vision

Imagine a world where your thoughts flow seamlessly into action. Where deep focus triggers your productivity environment, meditation unlocks creative tools, and your mental state directly shapes the behavior of AI systems.

**NeuroConductor makes this possible.**

We believe that the future of human-computer interaction lies not in faster keyboards or better mice, but in understanding the language of the mind itself. By interpreting the subtle patterns in your brainwaves—the rhythms of focus, creativity, relaxation, and intention—we create an interface that responds to *who you are* and *what you need*, moment by moment.

### What This Means for You

- **Deep Work Mode**: Your sustained concentration automatically silences notifications, starts your productivity timer, and prepares your workspace
- **Creative Flow**: As you enter an alpha-theta state of relaxed creativity, your creative tools open and configure themselves for inspiration
- **Learning Enhancement**: Gamma bursts during "aha moments" trigger enhanced note-taking and memory systems
- **Intelligent Rest**: When mental fatigue sets in, the system gently suggests breaks before burnout

---

## Features

### 🎯 Multi-Modal Command System

NeuroConductor interprets your mental states through multiple EEG patterns:

| Mental State | EEG Pattern | Action |
|-------------|-------------|--------|
| **Sustained Focus** | Beta dominance (13-30 Hz) | Primary action trigger |
| **Meditation** | Alpha peak (8-13 Hz) | Mode switching |
| **Concentration + Blink** | Combined pattern | Confirmation signal |
| **Creative Burst** | Theta waves (4-8 Hz) | Creative mode activation |
| **Emergency Stop** | Gamma spike (>30 Hz) | Immediate halt |

### 🤖 AI Interpretation Layer

Powered by Claude AI, NeuroConductor goes beyond simple threshold detection:

- **Context-Aware Commands**: Understands what you're working on and suggests appropriate actions
- **Adaptive Thresholds**: Learns your personal patterns and adjusts sensitivity
- **Fatigue Prediction**: Monitors mental energy and predicts when you need rest
- **Pattern Analysis**: Identifies complex mental states beyond simple frequency bands

### 🔄 Automation Workflows

Pre-built workflows that respond to your mental state:

```yaml
Deep Work Mode:
  trigger: high_beta_sustained
  actions:
    - disable_notifications
    - start_pomodoro_timer
    - dim_ambient_lights
    - queue_focus_playlist

Creative Flow:
  trigger: alpha_theta_balance
  actions:
    - open_creative_suite
    - set_brush_dynamics_to_flow
    - enable_generative_suggestions

Learning Mode:
  trigger: gamma_bursts
  actions:
    - highlight_current_text
    - create_memory_anchor
    - schedule_spaced_review
```

### 🔌 Integration Ecosystem

Connect NeuroConductor to your entire creative and productivity stack:

- **Blender MCP**: Focus intensity controls model detail level
- **Photoshop MCP**: Mental state influences brush dynamics and tool selection
- **Godot MCP**: Brainwaves modulate game parameters in real-time
- **Custom Webhooks**: Integrate with any automation system
- **REST API**: Full programmatic control

### 🎓 Training & Calibration

- **Personal Baseline Calibration**: Learn your unique brain patterns
- **Neurofeedback Exercises**: Train your focus and relaxation abilities
- **Custom Command Training**: Create personal mental commands using ML
- **Artifact Detection**: Filter out blinks, jaw clenches, and movement

### 🛡️ Safety First

- **Confirmation Patterns**: Critical actions require intentional confirmation
- **Mental Fatigue Monitoring**: Prevents overexertion
- **Emergency Stop**: Gamma spike pattern immediately halts all automation
- **Graduated Permissions**: Different actions require different confidence levels

---

## Quick Start

### Prerequisites

- Muse 2 headband
- Python 3.9+
- Bluetooth LE support

### Installation

```bash
# Clone the repository
git clone https://github.com/arsleo0/AI-Brainwaves-Automation-Collabration.git
cd AI-Brainwaves-Automation-Collabration/neuroconductor

# Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Configure your environment
cp .env.example .env
# Edit .env with your API keys

# Run initial calibration
python -m training.calibration

# Start the dashboard
streamlit run visualization/dashboard.py
```

### First Run

1. **Put on your Muse 2** and ensure it's paired via Bluetooth
2. **Run calibration** to establish your personal baselines:
   ```bash
   python -m training.calibration
   ```
3. **Start the dashboard** to visualize your brain activity:
   ```bash
   streamlit run visualization/dashboard.py
   ```
4. **Try a basic example**:
   ```bash
   python examples/basic_focus_control.py
   ```

---

## Architecture

```
NeuroConductor Architecture
═══════════════════════════

┌─────────────┐     ┌──────────────┐     ┌─────────────────┐
│   Muse 2    │────▶│  LSL Stream  │────▶│ Signal Processor│
│  Headband   │     │  (5 channels)│     │  (Filtering,    │
└─────────────┘     └──────────────┘     │   FFT, etc.)    │
                                          └────────┬────────┘
                                                   │
                    ┌──────────────────────────────┼──────────────────────────────┐
                    │                              ▼                              │
                    │  ┌─────────────────┐   ┌──────────────┐   ┌──────────────┐  │
                    │  │ Pattern Detector│   │State Analyzer│   │ AI Conductor │  │
                    │  │ (Commands)      │   │(Mental State)│   │   (Claude)   │  │
                    │  └────────┬────────┘   └──────┬───────┘   └──────┬───────┘  │
                    │           │                   │                  │          │
                    │           └───────────────────┼──────────────────┘          │
                    │                               ▼                             │
                    │                    ┌──────────────────┐                     │
                    │                    │  Command Mapper  │                     │
                    │                    └────────┬─────────┘                     │
                    │                             │                               │
                    └─────────────────────────────┼───────────────────────────────┘
                                                  │
                    ┌─────────────────────────────┼─────────────────────────────┐
                    │                             ▼                             │
                    │  ┌─────────────┐   ┌──────────────┐   ┌───────────────┐   │
                    │  │  Keyboard   │   │  MCP Bridge  │   │   Webhooks    │   │
                    │  │  Controller │   │              │   │   REST API    │   │
                    │  └─────────────┘   └──────────────┘   └───────────────┘   │
                    │                                                           │
                    │                    Output Layer                           │
                    └───────────────────────────────────────────────────────────┘
```

---

## Configuration

### Default Mappings

Edit `config/default_mappings.yaml` to customize mental state to command mappings:

```yaml
mental_states:
  focus:
    bands:
      beta: { min: 0.6, max: 1.0 }
      alpha: { min: 0.0, max: 0.4 }
    duration: 2.0  # seconds
    actions:
      - primary_action

  meditation:
    bands:
      alpha: { min: 0.6, max: 1.0 }
      theta: { min: 0.2, max: 0.5 }
    duration: 3.0
    actions:
      - mode_switch
```

### User Profiles

Create personal profiles in `config/user_profiles/` for different users or contexts:

```yaml
# config/user_profiles/creative_session.yaml
name: Creative Session
baseline_adjustment: 0.8
preferred_actions:
  focus: open_canvas
  meditation: enable_generative
  flow: start_music
```

### Automation Workflows

Define complex automation sequences in `config/automation_workflows.yaml`:

```yaml
workflows:
  deep_work:
    name: Deep Work Mode
    trigger:
      state: high_focus
      duration: 5.0
      confidence: 0.8
    actions:
      - type: webhook
        url: http://localhost:8080/focus-mode
      - type: keyboard
        sequence: [ctrl, shift, d]
      - type: mcp
        server: productivity
        tool: start_timer
        args: { duration: 25 }
```

---

## API Reference

### MCP Server Tools

NeuroConductor exposes BCI capabilities as MCP tools:

```python
# Available tools when connected as MCP server

get_mental_state()
# Returns current mental state analysis

get_band_powers()
# Returns current power in each frequency band

set_command_threshold(command: str, threshold: float)
# Adjust sensitivity for specific commands

trigger_calibration(duration: int)
# Start a calibration session

get_focus_score()
# Returns 0-100 focus score

get_relaxation_score()
# Returns 0-100 relaxation score

train_custom_pattern(name: str, samples: int)
# Train a new mental command
```

### REST API Endpoints

```
GET  /api/v1/state          - Current mental state
GET  /api/v1/bands          - Frequency band powers
GET  /api/v1/history        - Command history
POST /api/v1/calibrate      - Start calibration
POST /api/v1/train          - Train custom pattern
WS   /api/v1/stream         - Real-time WebSocket stream
```

---

## Examples

### Basic Focus Control

```python
from neuroconductor.core import MuseConnector, StateAnalyzer
from neuroconductor.orchestration import CommandMapper

# Connect to Muse
muse = MuseConnector()
muse.connect()

# Set up analysis
analyzer = StateAnalyzer()
mapper = CommandMapper()

# Main loop
while True:
    eeg_data = muse.get_latest()
    state = analyzer.analyze(eeg_data)

    if state.focus_score > 0.8:
        mapper.execute('primary_action')
    elif state.relaxation_score > 0.8:
        mapper.execute('mode_switch')
```

### Creative Flow Automation

```python
from neuroconductor import NeuroConductor

nc = NeuroConductor()
nc.load_workflow('creative_flow')

@nc.on_state('alpha_theta_balance')
def on_creative_flow(state):
    print(f"Creative flow detected! Coherence: {state.coherence}")
    # Your creative automation here

nc.run()
```

### AI-Assisted Meditation

```python
from neuroconductor import NeuroConductor
from neuroconductor.orchestration import AIConductor

nc = NeuroConductor()
ai = AIConductor()

@nc.on_state('meditation')
async def guide_meditation(state):
    guidance = await ai.get_meditation_guidance(
        current_state=state,
        session_duration=nc.session_time,
        goal='deep_relaxation'
    )
    print(guidance)

nc.run()
```

---

## Advanced Features

### Custom Mental Commands

Train the system to recognize your personal mental patterns:

```python
from neuroconductor.training import PatternLearner

learner = PatternLearner()

# Record samples of your "open browser" thought
learner.record_pattern('open_browser', samples=20)

# Train the model
learner.train()

# Use in your workflow
@nc.on_pattern('open_browser')
def open_browser():
    webbrowser.open('https://google.com')
```

### Multi-Device Collaboration

Connect multiple Muse devices for collaborative BCI:

```python
from neuroconductor.core import MultiMuseConnector

multi = MultiMuseConnector()
multi.add_device('user1', 'Muse-XXXX')
multi.add_device('user2', 'Muse-YYYY')

@multi.on_synchronized_state('focus')
def collaborative_focus(states):
    if all(s.focus_score > 0.7 for s in states):
        print("Team focus achieved!")
```

### Emotion Detection

Experimental emotion detection from EEG patterns:

```python
from neuroconductor.core import StateAnalyzer

analyzer = StateAnalyzer(enable_emotion=True)

state = analyzer.analyze(eeg_data)
print(f"Valence: {state.emotion.valence}")  # -1 to 1
print(f"Arousal: {state.emotion.arousal}")  # 0 to 1
```

---

## Dashboard

NeuroConductor includes a beautiful Streamlit dashboard showing:

- **Real-time EEG Waves**: Live visualization of all 5 channels
- **Frequency Spectrum**: Power in each frequency band
- **Mental State Indicators**: Focus, relaxation, flow state meters
- **Command History**: Log of detected commands and actions
- **Automation Status**: Currently active workflows
- **Training Progress**: Calibration and custom pattern training

Launch with:
```bash
streamlit run visualization/dashboard.py
```

---

## Troubleshooting

### Connection Issues

```bash
# Check if Muse is paired
python -c "from neuroconductor.core import MuseConnector; MuseConnector().scan()"

# Reset Bluetooth
sudo systemctl restart bluetooth
```

### Signal Quality

- Ensure good electrode contact (wet the sensors slightly)
- Minimize muscle tension (relax jaw and forehead)
- Stay still during calibration

### Performance

- Reduce dashboard update rate for lower-end systems
- Disable emotion detection if not needed
- Use a dedicated Bluetooth adapter for best results

---

## Contributing

We welcome contributions! Please see [CONTRIBUTING.md](CONTRIBUTING.md) for guidelines.

Areas where we especially need help:
- Additional mental state patterns
- Integration with more MCP servers
- Mobile companion app
- Hardware optimizations

---

## Research & Ethics

NeuroConductor is built on decades of BCI research. We're committed to:

- **Privacy**: All processing is local; your brain data never leaves your machine
- **Transparency**: Open source and well-documented
- **Accessibility**: Making BCI technology available to everyone
- **Safety**: Conservative defaults and multiple confirmation layers

---

## License

MIT License - see [LICENSE](LICENSE) for details.

---

## Acknowledgments

- The Muse team for creating accessible EEG hardware
- The LSL community for real-time streaming protocols
- The MCP ecosystem for enabling AI tool integration
- All the researchers who made consumer BCI possible

---

<p align="center">
  <b>Think. Intend. Create.</b><br>
  <i>The future of human-computer interaction starts in your mind.</i>
</p>
