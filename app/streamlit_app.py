import streamlit as st
import utils
st.set_page_config(page_title="F1 Stats Pro", layout="wide")

st.title("F1 Stats Pro")
st.markdown("""
### Welcome to your personal F1 analytics dashboard

Click any page on the left to explore:

**Telemetry Comparison** → Speed, throttle, brake, gear overlays  
**Tyre Strategy** → Stints, compounds, degradation, pit stops  
**Track Dominance** → Who was fastest in each sector  
**Live Race** → Real-time gaps during GP weekends  
**Season Stats** → Driver/team standings, points evolution

Made with fastf1 + Streamlit
""")

