import plotly.graph_objects as go
from plotly.subplots import make_subplots
from fastf1 import plotting
import streamlit as st
import pandas as pd
import numpy as np
plotting.setup_mpl()
from f1analytics.format import (get_safety_car_laps, driver_color_map, tire_map, get_total_lap_time, get_pit_lap_time, get_first_lap_time)

def race_telemetry(session, drivers_selected, title="Race Telemetry Comparison", info=(False, False, False)):
    # declare variables
    tire_labels = tire_map(session)
    color_map = driver_color_map(session, drivers_selected)
    sc_periods = get_safety_car_laps(session)
    show_sc, show_pit_stop, show_first_lap = info
    
    # lap data
    laps_list = []
    for drv in drivers_selected:
        driver_laps = session.laps.pick_drivers(drv)[['LapNumber', 'LapTime', 'Compound', 'Team', 'PitInTime', 'PitOutTime']]
        driver_laps = driver_laps.dropna(subset=['LapTime'])
        if driver_laps.empty:
            continue
        driver_laps['Driver'] = drv
        driver_laps['LapTimeSeconds'] = driver_laps['LapTime'].dt.total_seconds()
        driver_laps['Compound'] = driver_laps['Compound'].apply(lambda x: 'UNKNOWN' if pd.isna(x) or str(x).lower() == 'nan' else x)
        driver_laps['IsPitLap'] = driver_laps['PitInTime'].notna() | driver_laps['PitOutTime'].notna()
        laps_list.append(driver_laps)
    if not laps_list:
        st.error("No valid lap times found.")
        return None
    df = pd.concat(laps_list, ignore_index=True)
    
    # Masks for exclusions
    sc_mask = df['LapNumber'].apply(lambda lap: any(s <= lap <= e for s, e in sc_periods))
    first_mask = df['LapNumber'] == 1
    pit_mask = df['IsPitLap']
    exclude_mask = (sc_mask & show_sc) | (first_mask & show_first_lap) | (pit_mask & show_pit_stop)
    
    # Data frames
    overall_df = df
    non_excluded_df = df[~exclude_mask]
    
    # Means
    global_mean = non_excluded_df['LapTimeSeconds'].mean() if not non_excluded_df.empty else overall_mean
    
    # Margin based on non-excluded data
    std = non_excluded_df['LapTimeSeconds'].std() if not non_excluded_df.empty else overall_df['LapTimeSeconds'].std()
    margin = max(30, std * 3)
    y_min = global_mean - margin
    y_max = global_mean + margin
    
    # PLOT
    fig = make_subplots(rows=1, cols=1, subplot_titles=("Lap Time Evolution",))
    for drv in drivers_selected:
        drv_data = df[df['Driver'] == drv].sort_values('LapNumber')
        if drv_data.empty:
            continue
        line_color, dash = color_map.get(drv, ('#808080', 'solid'))
        team = drv_data.iloc[0]['Team']
        label = f"{drv} ({team})"
        segments = []
        current = []
        for _, row in drv_data.iterrows():
            lap = int(row['LapNumber'])
            if (any(s <= lap <= e for s, e in sc_periods) and show_sc) or \
               (lap == 1 and show_first_lap) or \
               (row['IsPitLap'] and show_pit_stop):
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
            # Add lines trace (for legend and lines, no hover)
            fig.add_trace(go.Scatter(
                x=seg['LapNumber'],
                y=seg['LapTimeSeconds'],
                mode='lines',
                name=label,
                legendgroup=drv,
                showlegend=(i == 0),
                line=dict(color=line_color, width=3, dash=dash),
                hoverinfo='skip'
            ))
            # Add markers trace (for tire colors, with hover, no legend)
            fig.add_trace(go.Scatter(
                x=seg['LapNumber'],
                y=seg['LapTimeSeconds'],
                mode='markers',
                name=label,
                legendgroup=drv,
                showlegend=False,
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
    # === SHADING FOR SC, FIRST LAP, AND PIT STOPS (with proper overlap handling) ===

    # 1. Safety Car / VSC periods → Yellow
    if show_sc:
        for start, end in sc_periods:
            print ("scpe",start,end)
            fig.add_vrect(
                x0=start - 0.5, x1=end + 0.5,
                fillcolor="#FFD700",  # Gold/Yellow
                opacity=0.4,
                layer="below",
                line_width=0,
                annotation_text="SC/VSC",
                annotation_position="top left",
                annotation_font_color="white",
                annotation_font_size=10
            )

    # 2. First lap shading → Light blue-gray, only if enabled
    if show_first_lap:
        fig.add_vrect(
            x0=0.5, x1=1.5,  # Lap 1
            fillcolor="#A3BFFA",  # Soft blue
            opacity=0.4,
            layer="below",
            line_width=0,
            annotation_text="START",
            annotation_position="top left",
            annotation_font_color="white",
            annotation_font_size=10
        )

    # 3. Pit stop in-laps shading → Purple stripes, per driver
    if show_pit_stop:
        pit_laps = df[df['IsPitLap']]['LapNumber'].unique()
        start = pit_laps[::2]  
        end = pit_laps[1::2]
        for start, end in zip(start, end):
            fig.add_vrect(
                x0=start - 0.4, x1=end + 0.4,  # narrower so multiple on same lap don't fully block
                fillcolor="#C77CFF",  # Purple
                opacity=0.5,
                layer="below",
                line_width=0,
                annotation_text="PISTOP",
                annotation_position="top left",
                annotation=dict(
                    font_size=10,
                    font_color="white",
                    showarrow=False
                )
            )
    
    # Layout
    fig.update_layout(
        title=dict(text=title, font=dict(size=18, family="Arial Black"), x=0.5),
        height=1000,
        hovermode="x unified",
        template="plotly_white",
        legend=dict(title="Drivers", orientation="h",
                    yanchor="bottom", y=1.02, xanchor="right", x=1),
        margin=dict(t=100, b=60)
    )
    fig.update_xaxes(title_text="Race Lap", tickmode='linear', dtick=1)
    fig.update_yaxes(title_text="Lap Time (s)", range=[y_min, y_max],
                     zeroline=True, zerolinecolor='red', zerolinewidth=2)
    fig.add_hline(y=global_mean, line=dict(color="red", width=1.5, dash="dot"),
                  annotation_text=f"Mean: {global_mean:.3f}s", annotation_position="top left")
    return fig