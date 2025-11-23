"""
Streamlit Dashboard
Beautiful web dashboard for NeuroConductor
"""

import streamlit as st
import numpy as np
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import time
from datetime import datetime
import asyncio

# Page config must be first Streamlit command
st.set_page_config(
    page_title="NeuroConductor",
    page_icon="🧠",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS
st.markdown("""
<style>
    .main-header {
        font-size: 2.5rem;
        font-weight: bold;
        background: linear-gradient(90deg, #667eea 0%, #764ba2 100%);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        margin-bottom: 1rem;
    }
    .metric-card {
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        padding: 1rem;
        border-radius: 10px;
        color: white;
        text-align: center;
    }
    .state-indicator {
        font-size: 1.2rem;
        padding: 0.5rem 1rem;
        border-radius: 20px;
        display: inline-block;
    }
    .state-focused { background: #4ECDC4; color: white; }
    .state-relaxed { background: #45B7D1; color: white; }
    .state-creative { background: #96CEB4; color: white; }
    .state-fatigued { background: #FF6B6B; color: white; }
    .state-neutral { background: #95a5a6; color: white; }
</style>
""", unsafe_allow_html=True)


def create_gauge(value: float, title: str, color: str) -> go.Figure:
    """Create a gauge chart for metrics"""
    fig = go.Figure(go.Indicator(
        mode="gauge+number",
        value=value * 100,
        domain={'x': [0, 1], 'y': [0, 1]},
        title={'text': title, 'font': {'size': 16}},
        number={'suffix': '%', 'font': {'size': 24}},
        gauge={
            'axis': {'range': [0, 100], 'tickwidth': 1},
            'bar': {'color': color},
            'bgcolor': 'white',
            'borderwidth': 2,
            'bordercolor': 'gray',
            'steps': [
                {'range': [0, 30], 'color': '#f0f0f0'},
                {'range': [30, 70], 'color': '#e0e0e0'},
                {'range': [70, 100], 'color': '#d0d0d0'},
            ],
            'threshold': {
                'line': {'color': 'red', 'width': 2},
                'thickness': 0.75,
                'value': 90
            }
        }
    ))

    fig.update_layout(
        height=200,
        margin=dict(l=20, r=20, t=40, b=20),
    )

    return fig


def create_eeg_plot(data: np.ndarray, sample_rate: int = 256) -> go.Figure:
    """Create real-time EEG plot"""
    channel_names = ['TP9', 'AF7', 'AF8', 'TP10']
    colors = ['#FF6B6B', '#4ECDC4', '#45B7D1', '#96CEB4']

    fig = make_subplots(
        rows=4, cols=1,
        shared_xaxes=True,
        vertical_spacing=0.05,
        subplot_titles=channel_names
    )

    times = np.arange(len(data)) / sample_rate

    for i, (name, color) in enumerate(zip(channel_names, colors)):
        if i < data.shape[1]:
            fig.add_trace(
                go.Scatter(
                    x=times,
                    y=data[:, i],
                    name=name,
                    line=dict(color=color, width=1),
                    showlegend=False
                ),
                row=i+1, col=1
            )

    fig.update_layout(
        height=500,
        margin=dict(l=50, r=20, t=30, b=30),
    )

    fig.update_xaxes(title_text="Time (s)", row=4, col=1)

    return fig


def create_spectrum_plot(freqs: np.ndarray, psd: np.ndarray) -> go.Figure:
    """Create frequency spectrum plot"""
    fig = go.Figure()

    fig.add_trace(go.Scatter(
        x=freqs,
        y=psd,
        fill='tozeroy',
        line=dict(color='#667eea'),
    ))

    # Band annotations
    bands = [
        ('δ', 2, 'Delta'),
        ('θ', 6, 'Theta'),
        ('α', 10, 'Alpha'),
        ('β', 20, 'Beta'),
        ('γ', 40, 'Gamma'),
    ]

    for symbol, freq, name in bands:
        if freq <= max(freqs):
            fig.add_vline(
                x=freq,
                line_dash="dash",
                line_color="gray",
                annotation_text=symbol,
                annotation_position="top"
            )

    fig.update_layout(
        title='Frequency Spectrum',
        xaxis_title='Frequency (Hz)',
        yaxis_title='Power',
        height=250,
        margin=dict(l=50, r=20, t=50, b=30),
    )

    return fig


def create_band_bars(powers: dict) -> go.Figure:
    """Create band power bar chart"""
    bands = ['Delta', 'Theta', 'Alpha', 'Beta', 'Gamma']
    colors = ['#FF6B6B', '#4ECDC4', '#45B7D1', '#96CEB4', '#FFE66D']

    values = [
        powers.get('delta_relative', 0.2),
        powers.get('theta_relative', 0.2),
        powers.get('alpha_relative', 0.2),
        powers.get('beta_relative', 0.2),
        powers.get('gamma_relative', 0.2),
    ]

    fig = go.Figure(data=[
        go.Bar(
            x=bands,
            y=values,
            marker_color=colors,
            text=[f'{v:.0%}' for v in values],
            textposition='outside',
        )
    ])

    fig.update_layout(
        title='Band Powers',
        yaxis=dict(range=[0, 0.6], title='Relative Power'),
        height=250,
        margin=dict(l=50, r=20, t=50, b=30),
    )

    return fig


def generate_simulated_data():
    """Generate simulated EEG data for demo"""
    t = np.linspace(0, 5, 1280)
    data = np.zeros((1280, 4))

    for ch in range(4):
        # Mix of frequencies
        delta = 20 * np.sin(2 * np.pi * 2 * t)
        theta = 10 * np.sin(2 * np.pi * 6 * t)
        alpha = 15 * np.sin(2 * np.pi * 10 * t + ch * 0.5)
        beta = 5 * np.sin(2 * np.pi * 20 * t)
        noise = np.random.normal(0, 2, len(t))

        data[:, ch] = delta + theta + alpha + beta + noise

    return data


def main():
    """Main dashboard function"""
    # Header
    st.markdown('<p class="main-header">🧠 NeuroConductor Dashboard</p>', unsafe_allow_html=True)

    # Sidebar
    with st.sidebar:
        st.header("Settings")

        # Connection status
        connected = st.checkbox("Simulate Connection", value=True)

        if connected:
            st.success("🟢 Connected")
        else:
            st.error("🔴 Disconnected")

        st.divider()

        # Update rate
        update_rate = st.slider("Update Rate (Hz)", 1, 30, 10)

        # Display options
        st.subheader("Display")
        show_raw = st.checkbox("Show Raw EEG", value=True)
        show_spectrum = st.checkbox("Show Spectrum", value=True)
        show_bands = st.checkbox("Show Band Powers", value=True)

        st.divider()

        # Actions
        st.subheader("Actions")
        if st.button("Start Calibration"):
            st.info("Calibration would start here")

        if st.button("Reset Session"):
            st.info("Session reset")

    # Main content
    # State metrics row
    st.subheader("Mental State")

    # Generate demo values
    focus = 0.3 + 0.4 * np.sin(time.time() / 5)
    relaxation = 0.4 + 0.3 * np.cos(time.time() / 7)
    creativity = 0.5 + 0.2 * np.sin(time.time() / 3)
    fatigue = 0.2 + 0.1 * (time.time() % 60) / 60
    flow = max(0, min(1, (focus + relaxation) / 2 - 0.2))

    # Determine dominant state
    states = {
        'focused': focus,
        'relaxed': relaxation,
        'creative': creativity,
        'fatigued': fatigue,
    }
    dominant = max(states, key=states.get)

    # State indicator
    state_class = f"state-{dominant}"
    st.markdown(
        f'<span class="state-indicator {state_class}">{dominant.title()}</span>',
        unsafe_allow_html=True
    )

    # Gauges
    col1, col2, col3, col4, col5 = st.columns(5)

    with col1:
        st.plotly_chart(
            create_gauge(focus, "Focus", "#4ECDC4"),
            use_container_width=True
        )

    with col2:
        st.plotly_chart(
            create_gauge(relaxation, "Relaxation", "#45B7D1"),
            use_container_width=True
        )

    with col3:
        st.plotly_chart(
            create_gauge(creativity, "Creativity", "#96CEB4"),
            use_container_width=True
        )

    with col4:
        st.plotly_chart(
            create_gauge(fatigue, "Fatigue", "#FF6B6B"),
            use_container_width=True
        )

    with col5:
        st.plotly_chart(
            create_gauge(flow, "Flow", "#667eea"),
            use_container_width=True
        )

    st.divider()

    # EEG visualization
    if show_raw:
        st.subheader("Real-time EEG")
        eeg_data = generate_simulated_data()
        st.plotly_chart(create_eeg_plot(eeg_data), use_container_width=True)

    # Spectrum and bands
    if show_spectrum or show_bands:
        col1, col2 = st.columns(2)

        if show_spectrum:
            with col1:
                freqs = np.linspace(0, 50, 256)
                psd = np.exp(-freqs / 10) + 0.5 * np.exp(-((freqs - 10) ** 2) / 10)
                st.plotly_chart(create_spectrum_plot(freqs, psd), use_container_width=True)

        if show_bands:
            with col2:
                powers = {
                    'delta_relative': 0.15 + 0.05 * np.random.random(),
                    'theta_relative': 0.18 + 0.05 * np.random.random(),
                    'alpha_relative': 0.30 + 0.10 * np.random.random(),
                    'beta_relative': 0.25 + 0.05 * np.random.random(),
                    'gamma_relative': 0.12 + 0.03 * np.random.random(),
                }
                st.plotly_chart(create_band_bars(powers), use_container_width=True)

    st.divider()

    # Bottom row: History and Workflows
    col1, col2 = st.columns(2)

    with col1:
        st.subheader("Command History")

        # Demo history
        history = [
            {"time": "12:34:56", "command": "focus", "confidence": "87%"},
            {"time": "12:34:52", "command": "meditation", "confidence": "72%"},
            {"time": "12:34:45", "command": "focus", "confidence": "81%"},
            {"time": "12:34:30", "command": "creative_flow", "confidence": "68%"},
        ]

        for item in history:
            st.text(f"{item['time']} - {item['command']} ({item['confidence']})")

    with col2:
        st.subheader("Active Workflows")

        # Demo workflows
        workflows = [
            {"name": "Deep Work Mode", "status": "Active", "duration": "23 min"},
        ]

        for wf in workflows:
            st.success(f"🟢 {wf['name']} - {wf['duration']}")

        st.caption("Available workflows:")
        st.text("• Creative Flow\n• Learning Mode\n• Rest & Recovery")

    # Footer
    st.divider()
    st.caption(f"NeuroConductor v0.1.0 | Last update: {datetime.now().strftime('%H:%M:%S')}")


def run_dashboard():
    """Entry point for running dashboard"""
    main()


if __name__ == "__main__":
    run_dashboard()
