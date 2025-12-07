import plotly.graph_objects as go
from plotly.subplots import make_subplots
from fastf1 import plotting
import streamlit as st
import pandas as pd
import numpy as np
from f1analytics.format import (get_safety_car_laps, driver_color_map, tire_map)

def race_telemetry_comparison(session, drivers_selected, title="Race Telemetry Comparison"):
    # ================================================================
    # 1. TIRE LABELS
    # ================================================================
    tire_labels = tire_map(session)
    # ================================================================
    # 2. TEAM-BASED LINE COLORS (same logic as before)
    # ================================================================
    color_map = driver_color_map(session, drivers_selected)
    # ================================================================
    # 3. BUILD LAP DATA + COMPOUND
    # ================================================================
    laps_list = []
    for drv in drivers_selected:
        driver_laps = session.laps.pick_drivers(drv)[['LapNumber', 'LapTime', 'Compound', 'Team']]
        driver_laps = driver_laps.dropna(subset=['LapTime'])
        if driver_laps.empty:
            continue
        driver_laps['Driver'] = drv
        driver_laps['LapTimeSeconds'] = driver_laps['LapTime'].dt.total_seconds()
        driver_laps['Compound'] = driver_laps['Compound'].apply(lambda x: 'UNKNOWN' if pd.isna(x) or str(x).lower() == 'nan' else x)
        laps_list.append(driver_laps)
    if not laps_list:
        st.error("No valid lap times found.")
        return None
    df = pd.concat(laps_list, ignore_index=True)
    global_mean = df['LapTimeSeconds'].mean()
    margin = max(30, df['LapTimeSeconds'].std() * 3)
    y_min = global_mean - margin
    y_max = global_mean + margin
    # ================================================================
    # 4. ROBUST SC / VSC DETECTION (NOW GUARANTEED TO RUN)
    # ================================================================
    print("Running SC/VSC detection...")          # ← YOU WILL SEE THIS
    sc_periods = []
   
    sc_periods = get_safety_car_laps(session)
    print(f"Detected SC/VSC laps: {sc_periods}")  # ← AND THIS
    # ================================================================
    # 5. PLOT
    # ================================================================
    fig = make_subplots(rows=1, cols=1, subplot_titles=("Lap Time Evolution",))

    for drv in drivers_selected:
        drv_data = df[df['Driver'] == drv].sort_values('LapNumber')
        if drv_data.empty:
            continue

        line_color, dash = color_map.get(drv, ('#808080', 'solid'))
        team = drv_data.iloc[0]['Team']
        label = f"{drv} ({team})"

        # Split into clean segments (skip SC/VSC laps)
        segments = []
        current = []
        for _, row in drv_data.iterrows():
            lap = int(row['LapNumber'])
            if any(s <= lap <= e for s, e in sc_periods):
                if current:
                    segments.append(pd.DataFrame(current))
                    current = []
                continue
            current.append(row)
        if current:
            segments.append(pd.DataFrame(current))


        for i, seg in enumerate(segments):
            if seg.empty:
                continue
            # Get colors and labels per point
            point_colors = seg['Compound'].apply(lambda c: '#808080' if c == 'UNKNOWN' else plotting.get_compound_color(c, session=session)).tolist()
            point_labels = seg['Compound'].map(tire_labels).fillna('UNKNOWN').tolist()
            # Border widths based on colors
            border_widths = [2 if (isinstance(c, str) and c.lower() in ['#ffffff', 'white']) else 1 for c in point_colors]
            fig.add_trace(go.Scatter(
                x=seg['LapNumber'],
                y=seg['LapTimeSeconds'],
                mode='lines+markers',
                name=label,
                legendgroup=drv,
                showlegend=(i == 0),
                line=dict(color=line_color, width=3, dash=dash),
                marker=dict(
                    size=10,
                    color=point_colors,
                    line=dict(width=border_widths, color='black')
                ),
                customdata=point_labels,
                hovertemplate=(
                    f"<b>{label}</b><br>"
                    "Tire: %{customdata}<br>"
                    "Lap: %{x}<br>"
                    "Time: %{y:.3f}s<extra></extra>"
                )
            ))

    # SC / VSC shading
    for start, end in sc_periods:
        fig.add_vrect(x0=start-0.5, x1=end+0.5, fillcolor="#FFD700", opacity=0.45,
                      annotation_text="SC", annotation_position="top", layer="below")

    # Layout
    fig.update_layout(
        height=1000,
        title=f"{title} | {session.name} {session.event.year}",
        hovermode="x unified",
        template="plotly_white",
        legend=dict(orientation="h", y=1.05, x=1, xanchor="right", yanchor="top"),
    )
    fig.update_xaxes(title_text="Race Lap", tickmode='linear', dtick=1)
    fig.update_yaxes(title_text="Lap Time (s)", range=[y_min, y_max],
                     zeroline=True, zerolinecolor='red', zerolinewidth=2)

    fig.add_hline(y=global_mean, line=dict(color="red", width=1.5, dash="dot"),
                  annotation_text=f"Mean: {global_mean:.3f}s", annotation_position="top left")

    st.plotly_chart(fig, width='stretch')
    st.caption("Lines break during SC/VSC • Dots = tire compound • Red line = global average")

    return fig