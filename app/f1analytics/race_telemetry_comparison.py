import plotly.graph_objects as go
from plotly.subplots import make_subplots
from fastf1 import plotting
import streamlit as st
import pandas as pd
import numpy as np

def race_telemetry_comparison(session, drivers_selected, title="Race Telemetry Comparison"):




 

    # Get the race control messages as a DataFrame
    messages = session.race_control_messages

    # Display all columns for full details
    print(messages)

    print(f"\n=== ALL RACE CONTROL MESSAGES - {session.name} ===\n")
    for idx, msg in session.race_control_messages.iterrows():
        print(f"{msg['Time'].time()} | {msg['Message']}")
    print(f"\nTotal messages: {len(session.race_control_messages)}")
    # ================================================================
    # 1. TIRE COLORS
    # ================================================================
    TIRE_COLORS = {
        'SOFT':         '#FF3333',
        'MEDIUM':       '#FFFF33',
        'HARD':         '#FFFFFF',
        'INTERMEDIATE': '#33AA33',
        'WET':          '#3366FF',
        'UNKNOWN':      '#888888',
    }

    # ================================================================
    # 2. TEAM-BASED LINE COLORS (same logic as before)
    # ================================================================
    color_map = {}
    used_colors = {}
    for drv in drivers_selected:
        laps = session.laps.pick_drivers(drv)
        if laps.empty: 
            continue
        team_color = plotting.get_team_color(laps.iloc[0]['Team'], session=session)
        if not team_color:
            team_color = plotting.get_driver_color(drv, session=session) or '#808080'

        if team_color not in used_colors:
            used_colors[team_color] = 0
            final_color = team_color
            dash = 'solid'
        else:
            used_colors[team_color] += 1
            brightness = 0.7 if used_colors[team_color] == 1 else 1.4
            r, g, b = [int(team_color.lstrip('#')[i:i+2], 16) for i in (0, 2, 4)]
            r = max(0, min(255, int(r * brightness)))
            g = max(0, min(255, int(g * brightness)))
            b = max(0, min(255, int(b * brightness)))
            final_color = f"#{r:02x}{g:02x}{b:02x}"
            dash = 'dash' if used_colors[team_color] == 1 else 'dot'

        color_map[drv] = (final_color, dash)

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
        driver_laps['Compound'] = driver_laps['Compound'].fillna('UNKNOWN')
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
    vsc_periods = []

    # ——— Method 1: session.status (2018+) ———
    if hasattr(session, 'status') and session.status is not None and not session.status.empty:
        print("   → Using session.status")
        status = session.status.copy()
        status['Lap'] = pd.to_numeric(status['Lap'], errors='coerce')

        in_sc = in_vsc = False
        sc_start = vsc_start = None

        for _, row in status.iterrows():
            lap = row['Lap']
            msg = str(row['Message']).upper()

            if 'SAFETY CAR DEPLOYED' in msg:
                in_sc, sc_start = True, lap
                if in_vsc:
                    vsc_periods.append((vsc_start, lap))
                    in_vsc = False

            elif 'VIRTUAL SAFETY CAR DEPLOYED' in msg:
                in_vsc, vsc_start = True, lap
                if in_sc:
                    sc_periods.append((sc_start, lap))
                    in_sc = False

            elif any(x in msg for x in ['SAFETY CAR IN THIS LAP', 'ALL CLEAR', 'GREEN FLAG']):
                if in_sc:
                    sc_periods.append((sc_start, lap + 1))
                    in_sc = False
                if in_vsc:
                    vsc_periods.append((vsc_start, lap))
                    in_vsc = False

            elif 'VIRTUAL SAFETY CAR ENDING' in msg and in_vsc:
                vsc_periods.append((vsc_start, lap + 1))
                in_vsc = False

        total_laps = session.total_laps or df['LapNumber'].max()
        if in_sc:
            sc_periods.append((sc_start, total_laps + 2))
        if in_vsc:
            vsc_periods.append((vsc_start, total_laps + 2))

    # ——— Method 2: Fallback via huge lap time jumps ———
    if not sc_periods and not vsc_periods:
        print("   → Falling back to lap-time spike detection")
        times = df.groupby('LapNumber')['LapTimeSeconds'].median()
        median_normal = times.quantile(0.5)
        slow_laps = times[times > median_normal * 2.4].index

        if len(slow_laps) > 0:
            # Group consecutive slow laps
            periods = []
            start = slow_laps[0]
            prev = slow_laps[0]
            for lap in slow_laps[1:]:
                if lap <= prev + 2:
                    prev = lap
                else:
                    periods.append((start, prev + 1))
                    start = prev = lap
            periods.append((start, prev + 1))

            # Long = SC, short = VSC
            for s, e in periods:
                if e - s >= 5:
                    sc_periods.append((s, e))
                else:
                    vsc_periods.append((s, e))

    print(f"   → Detected SC periods: {sc_periods}")
    print(f"   → Detected VSC periods: {vsc_periods}")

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
            if any(s <= lap <= e for s, e in sc_periods + vsc_periods):
                if current:
                    segments.append(pd.DataFrame(current))
                    current = []
                continue
            current.append(row)
        if current:
            segments.append(pd.DataFrame(current))

        for i, seg in enumerate(segments):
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
                    color=seg['Compound'].map(TIRE_COLORS),
                    line=dict(width=2, color='black') if seg['Compound'].iloc[0] == 'HARD' else dict(width=1, color='black')
                ),
                hovertemplate=(
                    f"<b>{label}</b><br>"
                    f"Tire: {seg['Compound'].iloc[0]}<br>"
                    "Lap: %{x}<br>"
                    "Time: %{y:.3f}s<extra></extra>"
                )
            ))

    # SC / VSC shading
    for start, end in sc_periods:
        fig.add_vrect(x0=start-0.5, x1=end+0.5, fillcolor="#FFD700", opacity=0.45,
                      annotation_text="SC", annotation_position="top", layer="below")

    for start, end in vsc_periods:
        fig.add_vrect(x0=start-0.5, x1=end+0.5, fillcolor="#FFFF00", opacity=0.25,
                      annotation_text="VSC", annotation_position="top", layer="below")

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