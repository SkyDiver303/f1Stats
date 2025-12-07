import fastf1
from pathlib import Path

CACHE_DIR = Path(__file__).parent.parent / "cache"
CACHE_DIR.mkdir(exist_ok=True)
fastf1.Cache.enable_cache(CACHE_DIR)

def get_session(year: int, gp: str, session_type: str = 'R'):
    session = fastf1.get_session(year, gp, session_type)
    #print(f"Loading {year} {gp} {session_type}...")
    session.load(telemetry=True, laps=True, weather=True, messages=True)
    #print(f"Loaded! Weekend: {session.event['EventName']} ({session.event['Country']}) | Session: {session.name}")
    return session
