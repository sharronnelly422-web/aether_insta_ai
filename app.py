
import streamlit as st
import instaloader
import pandas as pd
import random
from datetime import datetime


# ==================== SESSION ENGINE ====================

class IntelligentSession:

    def __init__(self):
        self.L = instaloader.Instaloader(
            download_geotags=False,
            download_comments=False,
            download_pictures=False,
            download_videos=False,
            compress_json=False,
            post_metadata_txt_pattern=""
        )

        self.request_log = []

    def get_smart_delay(self, current_count):
        """
        Calculates a delay between requests.
        This is for responsible request pacing,
        not bypassing Instagram restrictions.
        """

        delay = 1.5
        delay += random.uniform(0.0, 0.5)

        if current_count > 0 and current_count % 20 == 0:
            delay += 1.0

        return delay


# ==================== CORE LOGIC ====================

def main():

    st.set_page_config(
        layout="wide",
        page_title="AETHER // Smart Analyzer",
        page_icon="✨",
        initial_sidebar_state="expanded"
    )

    # UI STYLING
    st.markdown("""
    <style>
        .main {
            background-color: #0e1117;
            color: #ffffff;
        }

        blockquote {
            border-left: 4px solid #00b0ff;
            color: #a5d6ff;
            padding-left: 1rem;
        }

        .connected_box {
            background-color: #00b0ff20;
            border: 1px solid #00b0ff;
            padding: 1rem;
            border-radius: 10px;
        }
    </style>
    """, unsafe_allow_html=True)

    # INITIALIZATION
    if "session" not in st.session_state:
        st.session_state.session = IntelligentSession()

    session = st.session_state.session
    L = session.L

    hf = st.sidebar

    # ==================== LOGIN FRAME ====================

    hf.header("☁️ System Auth")

    user = hf.text_input("Instagram Username")

    login_btn = hf.button(
        "Initialize Session",
        type="primary"
    )

    if login_btn:
        try:
            if not user.strip():
                hf.error("Enter a username.")
            else:
                st.info(
                    "Session initialization requires "
                    "an authorized Instagram session."
                )

        except Exception as e:
            hf.error(f"Error: {e}")

    # ==================== MAIN APP ====================

    st.markdown(
        "<h1 style='text-align:center'>Welcome to Aether</h1>",
        unsafe_allow_html=True
    )

    st.caption(
        "Authorized Instagram profile analysis dashboard"
    )

    # SEARCH ENGINE

    st.title("🔎 Omni-Search Engine")

    search_col1, search_col2 = st.columns([2, 1])

    with search_col1:
        query = st.text_input(
            "Profile Identification",
            placeholder="Enter a public Instagram username"
        )

    with search_col2:
        search_filter = st.selectbox(
            "Modality",
            [
                "Profile Username",
                "Authorized Profile"
            ]
        )

    confirm_search = st.button(
        "Launch Profile Analysis",
        key="run_scan"
    )

    results_container = st.container()

    # ==================== PROFILE ANALYSIS ====================

    if confirm_search and query:

        with results_container:

            with st.spinner("Analyzing profile..."):

                try:

                    username = query.strip().lstrip("@")

                    profile = instaloader.Profile.from_username(
                        L.context,
                        username
                    )

                    profile_data = {
                        "Username": profile.username,
                        "Full Name": profile.full_name,
                        "Biography": profile.biography,
                        "Followers": profile.followers,
                        "Following": profile.followees,
                        "Verified": profile.is_verified,
                        "Business Account": profile.is_business_account,
                        "Private Account": profile.is_private
                    }

                    st.success("Profile analysis completed.")

                    df = pd.DataFrame(
                        [profile_data]
                    )

                    st.dataframe(
                        df,
                        use_container_width=True,
                        hide_index=True
                    )

                    # SAVE RESULTS

                    timestamp = datetime.now().strftime(
                        "%Y_%m_%d_%H_%M"
                    )

                    filename = (
                        f"aether_results_{timestamp}.csv"
                    )

                    csv_data = df.to_csv(index=False)

                    st.download_button(
                        label="Download Analysis CSV",
                        data=csv_data,
                        file_name=filename,
                        mime="text/csv"
                    )

                except instaloader.exceptions.ProfileNotExistsException:
                    st.error("Profile does not exist.")

                except instaloader.exceptions.PrivateProfileNotFollowedException:
                    st.error(
                        "This private profile is not accessible "
                        "through the current authorized session."
                    )

                except Exception as e:
                    st.error(f"Analysis ended: {e}")


# ==================== APPLICATION ENTRY ====================

if __name__ == "__main__":
    main()
