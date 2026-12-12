
import streamlit as st
import instaloader
import pandas as pd
import random
import re
import os
import time
import csv
import io
from datetime import datetime
from pathlib import Path

# ==================== CONFIGURATION & CONSTANTS ====================

# Regex patterns for data extraction
EMAIL_PATTERN = r"(?i)\b[A-Z0-9._%+-]+@(?:[A-Z0-9.-]+\.)+(?:[A-Z]{2,6})\b"

PHONE_PATTERN = r'(?:(?:\+?1\s*(?:[.-]\s*)?)?(?:\(\s*([2-9]1[02-9]|[2-9][02-8]1)\s*\)|([2-9]1[02-9]|[2-9][02-8]1))\s*(?:[.-]\s*)?)?(?:([2-9]9[02-9]|1[02-8]|2[0345789]|3[062-879]|[45-8][78-8])\s*(?:[.-]\s*)?)(([2-8][0-9]6|62[0-79]|64[2-55]|6[4-5][0-9]|6[67][0-9]|77[0-8]|8[357][0-9]|8[4-69][78]|[78][367][0-8]|90[1-5])[0-9]|[0-9]{4})\b'


# ==================== HELPER FUNCTIONS ====================

def extract_data(text):
    """Extracts emails and phone numbers from text."""
    emails = re.findall(EMAIL_PATTERN, text)
    phones = re.findall(PHONE_PATTERN, text)

    return list(set(emails)), list(set(phones))


def filter_candidates(bio, occupation, location, gender):
    """
    Checks the bio for the user selected filters.
    Returns True if the bio matches OR if the filter is left blank.
    """
    if not occupation and not location and not gender:
        return True

    text = bio.lower()

    # Search for generic matches
    found_occ = False
    if occupation:
        found_occ = any(word in text for word in occupation.split())

    found_loc = False
    if location:
        # Simple logic: Check if location words exist in bio
        found_loc = any(word in text for word in location.split())

    found_gen = False
    if gender:
        # Common gender markers in bios
        if gender.lower() in text:
            found_gen = True

    return found_occ and found_loc and found_gen


def extract_following_or_followers(session, target_username, target_type, max_results=50):
    """
    target_type: 'following' or 'followers'
    max_results: Limit the number of profiles processed for performance
    """
    target = session.get_profile(target_username)

    st.session_state['extraction_status'] = (
        f"Scanning {target_type} for {target.username}..."
    )

    results = []

    # Iteration pattern for Instaloader
    if target_type == 'following':
        iterator = target.get_followees()
    else:
        iterator = target.get_followers()

    count = 0

    for follower in iterator:
        if count >= max_results:
            st.session_state['extraction_status'] = (
                f"Processed {count} profiles (Batch limit reached)."
            )
            break

        count += 1

        # Delay to be nice to the server
        time.sleep(random.uniform(0.1, 0.3))

        try:
            pro = instaloader.Profile.from_username(
                session.context,
                follower.username
            )

            bio = pro.biography

            # Filter based on user-selected inputs
            if filter_candidates(
                bio,
                st.session_state['occupation_filter'],
                st.session_state['location_filter'],
                st.session_state['gender_filter']
            ):
                e, p = extract_data(bio)

                # Only add if we actually found data of interest
                if e or p:
                    results.append({
                        "Username": pro.username,
                        "Full Name": pro.full_name,
                        "Bio Snippet": bio[:50],
                        "Emails": ", ".join(e),
                        "Phones": ", ".join(p),
                        "Type": (
                            "following"
                            if target_type == 'following'
                            else "followers"
                        ),
                        "Followers": pro.followers
                    })

        except Exception:
            continue

    return results


def download_media(session, target_username, media_type='photos'):
    """
    Downloads photos or reels from a target profile.
    """
    if media_type == 'photos':
        session.download_profile(
            target_username,
            profile_pic_only=False
        )

    elif media_type == 'reels':
        # Instaloader does not provide a standard download_reels method.
        # A separate supported post-filtering workflow is required.
        st.warning(
            "Reels downloading requires a separate supported implementation."
        )


# ==================== APPLICATION ENTRY ====================

def main():

    # Streamlit page configuration
    st.set_page_config(
        layout="wide",
        page_title="AETHER // Deep Dive",
        page_icon="✨",
        initial_sidebar_state="expanded"
    )

    # Load session if it doesn't exist
    if "session" not in st.session_state:
        st.session_state.session = instaloader.Instaloader(
            download_geotags=False,
            download_comments=False,
            download_videos=False,
            compress_json=False
        )

    # ==========================================
    # 1. LOGIN PAGE
    # ==========================================

    if not st.session_state.get("logged_in", False):

        st.sidebar.markdown("# 🔐 Login")

        login_user = st.sidebar.text_input("Instagram Username")
        login_pass = st.sidebar.text_input(
            "Password",
            type="password"
        )

        if st.sidebar.button("Authenticate"):

            if not login_user or not login_pass:
                st.sidebar.error("Please enter credentials.")

            else:
                try:
                    st.session_state.session.context.login(
                        login_user,
                        login_pass
                    )

                    st.session_state.logged_in = True
                    st.session_state.current_user = login_user

                    st.sidebar.success(
                        f"✅ Logged in as {login_user}"
                    )

                    st.rerun()

                except Exception as e:
                    st.sidebar.error(f"Login error: {e}")

    if st.session_state.get("logged_in", False):

        st.markdown(
            "<h1 style='text-align:center'>"
            "👋 Welcome back to Aether"
            "</h1>",
            unsafe_allow_html=True
        )

        st.sidebar.info(
            "Authentication successful. Ready to scan."
        )

        # ==========================================
        # 2. SEARCH & FILTER PAGE
        # ==========================================

        st.markdown(
            "<h1 style='text-align:center'>"
            "🔎 Omni-Search & Enrichment"
            "</h1>",
            unsafe_allow_html=True
        )

        # --- Filters Sidebar ---

        with st.sidebar:

            st.header("🎛️ Filter Settings")

            # Store filters in session state
            if 'occupation_filter' not in st.session_state:
                st.session_state.occupation_filter = ""

            if 'location_filter' not in st.session_state:
                st.session_state.location_filter = ""

            if 'gender_filter' not in st.session_state:
                st.session_state.gender_filter = ""

            st.session_state.occupation_filter = st.text_input(
                "Occupation / Keywords (e.g. 'Photographer')",
                value=st.session_state.occupation_filter
            )

            st.session_state.location_filter = st.text_input(
                "Location Keywords (e.g. 'London')",
                value=st.session_state.location_filter
            )

            st.session_state.gender_filter = st.text_input(
                "Gender Keyword (e.g. 'Female')",
                value=st.session_state.gender_filter
            )

        st.markdown("---")

        # --- Search Inputs ---

        col1, col2 = st.columns(2)

        with col1:
            target_username = st.text_input(
                "Target Username",
                placeholder="username without @"
            )

        with col2:
            st.write("Search Mode:")

            search_mode = st.selectbox(
                " ",
                ["Direct Lookup", "Hashtag Scan (Mock)"]
            )

        if st.button(
            "Launch Analysis",
            use_container_width=True,
            type="primary"
        ):

            if not target_username:
                st.error("Please enter a target username.")

            else:
                st.session_state['search_target'] = (
                    target_username.strip().lstrip("@")
                )

                st.session_state['main_profile'] = None
                st.session_state['sub_results_data_frame'] = None

                st.rerun()

        # ==========================================
        # 3. RESULTS PAGE
        # ==========================================

        if st.session_state.get('search_target'):

            if st.session_state.get('main_profile') is None:

                with st.spinner("Initializing connection..."):

                    try:
                        # Fetch Target Profile
                        profile = instaloader.Profile.from_username(
                            st.session_state.session.context,
                            st.session_state['search_target']
                        )

                        target_email, target_phone = extract_data(
                            profile.biography
                        )

                        # Store main profile information
                        st.session_state['main_profile'] = {
                            "username": profile.username,
                            "name": profile.full_name,
                            "followers": profile.followers,
                            "following": profile.followees,
                            "is_verified": profile.is_verified,
                            "bio": profile.biography,
                            "emails": ", ".join(target_email),
                            "phones": ", ".join(target_phone),
                            "is_private": profile.is_private
                        }

                    except Exception as e:
                        st.error(f"Target not found or error: {e}")
                        st.session_state['search_target'] = None
                        st.session_state['main_profile'] = None

            # Display Main Profile

            profile_info = st.session_state.get('main_profile')

            if profile_info:

                st.success("Analysis Complete!")

                col1, col2 = st.columns([2, 1])

                with col1:

                    st.markdown(
                        f"### @{profile_info['username']}"
                    )

                    st.write(
                        f"**Full Name:** {profile_info['name']}"
                    )

                    st.write(
                        f"**Followers:** {profile_info['followers']:,}"
                    )

                    st.write(
                        f"**Following:** {profile_info['following']:,}"
                    )

                    st.write(
                        f"**Bio:** {profile_info['bio']}"
                    )

                    st.info(
                        f"**Emails:** {profile_info['emails']}"
                    )

                    st.info(
                        f"**Phone Numbers:** {profile_info['phones']}"
                    )

                with col2:

                    # --- Top Action Buttons ---

                    st.header("Quick Actions")

                    if st.button(
                        "📞 Pull Numbers from Following",
                        use_container_width=True,
                        disabled=profile_info['is_private']
                    ):
                        st.session_state['action_task'] = 'phones_following'

                    if st.button(
                        "📧 Pull Emails from Following",
                        use_container_width=True,
                        disabled=profile_info['is_private']
                    ):
                        st.session_state['action_task'] = 'emails_following'

                    if st.button(
                        "📞 Pull Numbers from Followers",
                        use_container_width=True,
                        disabled=profile_info['is_private']
                    ):
                        st.session_state['action_task'] = 'phones_followers'

                    if st.button(
                        "📧 Pull Emails from Followers",
                        use_container_width=True,
                        disabled=profile_info['is_private']
                    ):
                        st.session_state['action_task'] = 'emails_followers'

                st.markdown("---")

                # --- Media Download Buttons ---

                st.header("Media Archives")

                if st.button(
                    "📷 Download All Photos",
                    use_container_width=True
                ):
                    download_media(
                        st.session_state.session,
                        profile_info['username'],
                        'photos'
                    )

                if st.button(
                    "🎬 Download All Reels",
                    use_container_width=True
                ):
                    download_media(
                        st.session_state.session,
                        profile_info['username'],
                        'reels'
                    )

                # ==========================================
                # 4. SUB-RESULTS (Extracted Data)
                # ==========================================

                if st.session_state.get('sub_results_data_frame') is not None:

                    st.markdown("---")
                    st.subheader("📊 Scanned Contacts")

                    df_results = st.session_state[
                        'sub_results_data_frame'
                    ]

                    # Display Data
                    st.dataframe(
                        df_results,
                        use_container_width=True
                    )

                    # Export Options
                    st.header("📥 Export Results")

                    col1, col2 = st.columns(2)

                    with col1:

                        output = io.StringIO()

                        df_results.to_csv(
                            output,
                            index=False
                        )

                        st.download_button(
                            label="Download CSV",
                            data=output.getvalue(),
                            file_name=(
                                f"aether_extracted_"
                                f"{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
                            ),
                            mime="text/csv"
                        )

                    with col2:

                        file_str = df_results.to_string(
                            index=False
                        )

                        st.download_button(
                            label="Download TXT",
                            data=file_str,
                            file_name=(
                                f"aether_extracted_"
                                f"{datetime.now().strftime('%Y%m%d_%H%M%S')}.txt"
                            ),
                            mime="text/plain"
                        )

                    # Clear button
                    if st.button("Clear Results"):

                        st.session_state[
                            'sub_results_data_frame'
                        ] = None

                        st.rerun()


if __name__ == "__main__":
    main()

