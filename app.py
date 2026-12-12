import streamlit as st
import instaloader
import pandas as pd
import time
import random
import re
import numpy as np
import os
from datetime import datetime

# ==================== NEO-BEHAVIOR ENGINE ====================
class IntelligentSession:
    def __init__(self):
    self.L = instaloader.Instaloader(
    download_geotags=False,
    download_comments=False,
    compress_json=False,
    post_metadata_txt_pattern=""
   )
    # Custom User-Agent to look like a mobile browser for phone deployment
    self.L.context._session.headers.update({
    'User-Agent': 'Mozilla/5.0 (Linux; Android 10; SM-G981B) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/80.0.3987.162 Mobile Safari/537.36'
   })
  
    # Initialize Session Stats
    self.request_log = []

    def get_smart_delay(self, current_count):
   """
    Calculates delay based on network traffic simulation.
    If we are fast, Instagram throttles down. If slow, Instagram waits for us.
   """
    # Base speed: 1.5s to be safe
    delay = 1.5
  
    # 1. Random Jitter (Human error simulation)
    delay += random.uniform(-0.5, 0.5)
  
    # 2. Dynamic Throttling (If we processed many recently, slow down to prevent 429)
    if current_count > 0 and current_count % 20 == 0:
    delay += 1.0
  
    return max(0.5, delay) # Minimum 0.5s recovery time

# ==================== CORE LOGIC ====================
def extract_ai_contacts(text):
    """Regex optimized for AI data cleansing."""
    # European/North American Phone formats
    phones = re.findall(r'(?:(?:\+?1\s*(?:[.-]\s*)?)?(?:\(\s*([2-9]1[02-9]|[2-9][02-8]1)\s*\)|([2-9]1[02-9]|[2-9][02-8]1))\s*(?:[.-]\s*)?)?(?:([2-9]9[02-9]|1[02-8]|2[0345789]|3[062-879]|[45-8][78-8])\s*(?:[.-]\s*)?)(([2-8][0-9]6|62[0-79]|64[2-55]|6[4-5][0-9]|6[67][0-9]|77[0-8]|8[357][0-9]|8[4-69][78]|[78][367][0-8]|90[1-5])[0-9]|[0-9]{4})\b', text)
  
    # Email Smart Filter
    emails = re.findall(r"(?i)\b[A-Z0-9._%+-]+@(?:[A-Z0-9.-]+\.)+(?:[A-Z]{2,6})\b", text)
  
    # Deduplicate smartly
    seen = set()
    unique_phones = [p for p in phones if not (p in seen or seen.add(p))]
    unique_emails = [e for e in emails if not (e in seen or seen.add(e))]
  
    return unique_emails, unique_phones

def main():
    st.set_page_config(
    layout="wide",
    page_title="AETHER // Smart Harvester",
    page_icon="✨",
    initial_sidebar_state="expanded"
  )

    # --- UI THEMES & STYLING ---
    st.markdown("""
    <style>
   .main {background-color: #0e1117; color: #ffffff;}
    blockquote {border-left: 4px solid #00b0ff; color: #a5d6ff; padding-left: 1rem;}
   .connected_box {background-color: #00b0ff20; border: 1px solid #00b0ff; padding: 1rem; border-radius: 10px;}
    </style>
    """, unsafe_allow_html=True)

    # --- INITIALIZATION ---
    if "session" not in st.session_state:
    st.session_state.session = IntelligentSession()

    L = st.session_state.session.L
    hf = st.sidebar
  
    # --- LOGIN FRAME ---
    hf.header(":cloud: System Auth")
  
    col1, col2 = hf.columns([1, 1])
  
    with col1:
    user = hf.text_input("Username / Email")
    with col2:
    # Password input with eye icon hack
    passw = hf.text_input("Password", type="password")
  
    login_btn = hf.button("Initialize AI Matrix", type="primary")
  
    if login_btn:
    try:
    st.info("Establishing secure connection...")
    # Override defaults for a more robust login attempt
    snapshot = instaloader.LoginProfile(username=user, full_name="", profile_pic_url="") 
    if L.context.login(user, passw):
    st.session_state.logged_in = True
    st.sidebar.success(f"Authenticated: {user}")
    else:
    st.sidebar.error("Authentication Failed.")
    except Exception as e:
    st.sidebar.error(f"Error: {e}")

    # --- MAIN APP ---
    if not st.session_state.get("logged_in"):
    st.markdown("<h1 style='text-align:center'>Welcome to Aether</h1><p style='text-align:center'>First generate a session key (login).</p>")
   st.stop()

    # SEARCH ENGINE
    st.title("🔎 Omni-Search Engine")
  
    search_col1, search_col2 = st.columns([2, 1])
  
    with search_col1:
    query = st.text_input("Target Identification", placeholder="e.g. Photographer in London or @sarahj")
  
    with search_col2:
    search_filter = st.selectbox(
   "Modality", 
    ["Profile Username", "Profession (Hashtag)", "Location (Hashtag)", "Full Name"]
  )

    confirm_search = st.button("Launch Deep Scan", key="run_scan")
  
    results_container = st.container()
    stats_container = st.container()

    if confirm_search and query:
    with results_container:
    with st.spinner("Calculating pathologies..."):
    # --- SEARCH LOGIC ---
    target_user = None
  
    try:
    if "@aether" in query: # Auto-refill for testing
    target_user_name = query
    elif "Profession" in search_filter:
    # Smart Hack: Instagram logic often uses Hashtags for searches
    # We append location to profession for 'smart' discovery
    loc_suffix = ""
    if "London" in query or "NY" in query: loc_suffix = "_NY"
    target_user_name = f"#{query}{loc_suffix}" # Treat as hashtag
    elif "Username" in search_filter:
    target_user_name = query
    else:
    # Name search is hard in Instaloader API (requires text search)
    # Default to username extraction or failed scan
    target_user_name = query
  
    # Check if hashtag or direct
    target_obj = instaloader.Profile.from_username(L.context, target_user_name) if "@" not in target_user_name and "#" not in target_user_name else None

    # If hashtag, we have to guess or fail. 
    # For this tool, we will assume the user wants a specific ID.
    # Now Scrape:
  
    target_data = []
  
    if target_obj:
    profiles_to_scan = [target_obj]
    source_name = target_obj.username
    else:
    # Fallback or generic search
    st.error("Direct match not found or input treated as search query.")
    profiles_to_scan = []
    source_name = "Search Query"

    # --- HARVEST LOOP ---
    for idx, profile in enumerate(profiles_to_scan):
    card = st.card(f"Scanning: {profile.username}")
    with card:
    followers = profile.followers
    following = profile.following
  
    fa = profile.biography
    e, p = extract_ai_contacts(fa)
  
    data_row = {
    "Target": profile.username,
    "Type": "Business" if profile.is_business_account else "Personal",
    "Bio Snippet": fa[:100],
    "Detected Emails": ", ".join(e),
    "Detected Phones": ", ".join(p),
    "Followers": followers,
    "Following": following
   }
    target_data.append(data_row)
  
    # Stream Results
    df_temp = pd.DataFrame([data_row])
    st.dataframe(df_temp, use_container_width=True, hide_index=True)
  
    except Exception as e:
    st.error(f"Analysis Ended: {e}")

    # --- BULK ACTIONS ---
    if st.button("Commit New Data to CSV"):
    df_final = pd.DataFrame(target_data)
    timestamp = datetime.now().strftime("%Y_%m_%d")
    df_final.to_csv(f"aether_results_{timestamp}.csv", index=False)
    st.success(f"Data committed. file: aether_results_{timestamp}.csv")

if __name__ == "__main__":
    main()