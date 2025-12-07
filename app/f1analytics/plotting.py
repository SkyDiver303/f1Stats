import plotly.graph_objects as go
from plotly.subplots import make_subplots
from fastf1 import plotting
import streamlit as st
import pandas as pd
import numpy as np
from f1analytics.format import (driver_color_map)

def plot_telemetry_comparison(session, lap_dict, title="Telemetry Comparison"):
    if not lap_dict:
        raise ValueError("No laps provided")

    # Get telemetry with distance
    tel = {drv: lp.get_telemetry().add_distance() for drv, lp in lap_dict.items()}

    # colors to team
    print("hello", list(lap_dict.keys()))
    color_map = driver_color_map(session, list(lap_dict.keys()))

    # Create subplots
    fig = make_subplots(
        rows=5, cols=1,
        shared_xaxes=True,
        vertical_spacing=0.05,
        subplot_titles=("Speed (km/h)", "Throttle (%)", "Brake (%)", "RPMS", "Gear"),
        row_heights=[0.35, 0.25, 0.25, 0.25, 0.15]
    )

    for drv, lp in lap_dict.items():
        t = tel[drv]
        label = f"{lp.Driver} ({lp.Team})"

        # unpack (color, dash) from the map
        line_color, line_dash = color_map.get(drv, ("#808080", "solid"))

        # Speed
        fig.add_trace(go.Scatter(
            x=t['Distance'], y=t['Speed'],
            mode='lines',
            name=label,
            line=dict(color=line_color, width=3, dash=line_dash),
            hovertemplate=f"<b>{label}</b><br>Distance: %{{x:.0f}} m<br>Speed: %{{y:.1f}} km/h<extra></extra>"
        ), row=1, col=1)

        # Throttle
        fig.add_trace(go.Scatter(
            x=t['Distance'], y=t['Throttle'] * 100,
            mode='lines',
            name=label,
            line=dict(color=line_color, width=2.5, dash=line_dash),
            showlegend=False,
            hovertemplate=f"<b>{label}</b><br>Distance: %{{x:.0f}} m<br>Throttle: %{{y:.1f}}%<extra></extra>"
        ), row=2, col=1)

        # Brake
        fig.add_trace(go.Scatter(
            x=t['Distance'], y=t['Brake'] * 100,
            mode='lines',
            name=label,
            line=dict(color=line_color, width=2.5, dash=line_dash),
            showlegend=False,
            hovertemplate=f"<b>{label}</b><br>Distance: %{{x:.0f}} m<br>Brake: %{{y:.1f}}%<extra></extra>"
        ), row=3, col=1)

        # RPM
        fig.add_trace(go.Scatter(
            x=t['Distance'], y=t['RPM'],
            mode='lines',
            name=label,
            line=dict(color=line_color, width=2.5, dash=line_dash),
            showlegend=False,
            hovertemplate=f"<b>{label}</b><br>Distance: %{{x:.0f}} m<br>RPM: %{{y:.0f}}<extra></extra>"
        ), row=4, col=1)

        # Gear
        fig.add_trace(go.Scatter(
            x=t['Distance'], y=t['nGear'],
            mode='lines',
            name=label,
            line=dict(color=line_color, width=2.5, dash=line_dash, shape='hv'),
            showlegend=False,
            hovertemplate=f"<b>{label}</b><br>Distance: %{{x:.0f}} m<br>Gear: %{{y}}<extra></extra>"
        ), row=5, col=1)

    # Update layouts
    fig.update_yaxes(title_text="Speed (km/h)", row=1, col=1)
    fig.update_yaxes(title_text="Throttle (%)", range=[0, 105], row=2, col=1)
    fig.update_yaxes(title_text="Brake (%)", range=[0, 105], row=3, col=1)
    fig.update_yaxes(title_text="RPM", row=4, col=1)
    fig.update_yaxes(title_text="Gear", range=[0.5, 8.5], tick0=2, dtick=2, row=5, col=1)

    fig.update_xaxes(title_text="Distance (m)", row=5, col=1)

    fig.update_layout(
        title=dict(text=title, font=dict(size=18, family="Arial Black"), x=0.5),
        height=900,
        hovermode="x unified",
        template="plotly_white",
        legend=dict(title="Drivers", orientation="h",
                    yanchor="bottom", y=1.02, xanchor="right", x=1),
        margin=dict(t=100, b=60)
    )

    for i in range(1, 5):
        fig.update_xaxes(showgrid=True, gridwidth=1, gridcolor='lightgray', row=i, col=1)
        fig.update_yaxes(showgrid=True, gridwidth=1, gridcolor='lightgray', row=i, col=1)

    return fig
