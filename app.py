import streamlit as st
import pandas as pd
from database import (initialize_database, log_leads_to_db, cached_fetch,
                      cache_report, configure_master, master_enabled)
from api import fetch_leads, extract_listings, OPENWEB_NINJA_ENDPOINTS
from storage import load_fixture
from ui import render_metrics_banner, render_property_blocks

# 1. Boot Sequence
st.set_page_config(page_title="Autonomous Real-Estate Lead Engine", layout="wide")
initialize_database()

# Permanent store (survives app sleeps). Keys live in Streamlit Secrets, never in GitHub.
try:
    configure_master(st.secrets["SUPABASE_URL"], st.secrets["SUPABASE_KEY"])
except Exception:
    pass  # not configured: the app still works, but saved data is lost when it sleeps

# 2. Sidebar Settings
st.sidebar.header("Target Parameters")
target_city = st.sidebar.text_input("Target City", value="Los Angeles")
target_state = st.sidebar.text_input("Target State", value="CA", max_chars=2)
crawl_depth = st.sidebar.slider("Depth (Pages to Crawl)", 1, 10, 5)

st.sidebar.markdown("---")
st.sidebar.header("System Settings")
run_mode = st.sidebar.radio("Execution Mode:", ["LIVE (External APIs)", "TEST (Local Offline Data)"])
api_source = st.sidebar.selectbox("Live API Source:", list(OPENWEB_NINJA_ENDPOINTS.keys()))
force_refresh = st.sidebar.checkbox("Force refresh (uses an API credit)", value=False)

if master_enabled():
    st.sidebar.success("Permanent store: connected")
else:
    st.sidebar.warning("Permanent store NOT connected: saved cities are lost when the app sleeps.")

# Cache performance: shows how many API calls the cache has saved you
with st.sidebar.expander("Cache & quota report"):
    st.json(cache_report())

# 3. Main Header
st.title("Autonomous Real-Estate Lead Engine")
st.markdown("**Features:** Fuzzy Typo Correction | Dual-View UI | Algorithmic Verification")

# 4. Data Processing
raw_data = None
is_live = run_mode == "LIVE (External APIs)"

if not is_live:
    try:
        raw_data = load_fixture("mock_open_ninja_leads.json")
        st.info("🟡 TEST mode: showing DUMMY sample data (the same listings for every city). "
                "Nothing is saved. Switch to LIVE for real data.")
    except FileNotFoundError:
        st.error("No local fixture found. Save a JSON payload to `data/fixtures/mock_open_ninja_leads.json` to enable offline testing.")
else:
    # Typing a city costs nothing. Only this button can reach the API,
    # and only when that city is not already saved.
    if st.button("Fetch & Enrich Leads"):
        with st.spinner(f"Checking saved data / querying API for {target_city}, {target_state}..."):
            data, msg = cached_fetch(
                api_source, target_city, target_state, fetch_leads,
                force_refresh=force_refresh,
            )
            if data:
                st.success(msg)
                st.session_state["live_raw"] = data
                st.session_state["live_label"] = f"{target_city}, {target_state} ({api_source})"
            else:
                st.error(msg)
    raw_data = st.session_state.get("live_raw")
    if raw_data:
        st.caption(f"Showing live results for: {st.session_state.get('live_label')}")

# 5. UI Rendering
if raw_data:
    listings = extract_listings(raw_data)

    if listings:
        df = pd.DataFrame(listings)
        if is_live:  # only real data is stored; dummy test data never touches the database
            log_leads_to_db(listings, api_source)
        render_metrics_banner(listings, crawl_depth)
        render_property_blocks(listings, df)
    else:
        st.warning("Data loaded, but no valid property array keys were found in the payload.")
