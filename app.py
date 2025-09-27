import streamlit as st
import os
import face_recognition
import csv
import pandas as pd
from datetime import datetime

# --- Configuration ---
DATASET_PATH = "dataset"
VOTERS_CSV = "voters.csv"
VOTES_CSV = "votes.csv"
ADMIN_PASSWORD = "admin"

# --- Helper Functions ---

def initialize_files():
    """Ensure all necessary files and directories exist with correct headers."""
    if not os.path.exists(DATASET_PATH):
        os.makedirs(DATASET_PATH)

    for file, header in [(VOTERS_CSV, ["VoterID", "Name", "ImagePath"]), 
                         (VOTES_CSV, ["Timestamp", "VoterID", "Candidate"])]:
        if not os.path.exists(file) or os.path.getsize(file) == 0:
            with open(file, 'w', newline='') as f:
                writer = csv.writer(f)
                writer.writerow(header)

@st.cache_data
def load_known_faces():
    """Load all known faces from the dataset for recognition."""
    known_face_encodings, known_face_ids = [], []
    try:
        voters_df = pd.read_csv(VOTERS_CSV)
        for voter in voters_df.itertuples():
            if os.path.exists(voter.ImagePath):
                image = face_recognition.load_image_file(voter.ImagePath)
                encodings = face_recognition.face_encodings(image)
                if encodings:
                    known_face_encodings.append(encodings[0])
                    known_face_ids.append(voter.VoterID)
    except (FileNotFoundError, pd.errors.EmptyDataError):
        return [], []
    return known_face_encodings, known_face_ids

def has_voted(voter_id):
    """Check if a voter has already cast their vote."""
    try:
        votes_df = pd.read_csv(VOTES_CSV)
        return str(voter_id) in votes_df['VoterID'].astype(str).values
    except (FileNotFoundError, pd.errors.EmptyDataError):
        return False

# --- UI Rendering Functions ---

def home_page():
    st.title("Welcome to SecureVote 🗳️")
    st.image("https://placehold.co/800x250/93C5FD/FFFFFF?text=Your+Vote,+Your+Voice&font=inter", use_container_width=True)
    
    st.markdown("""
    ### A modern, secure, and accessible voting platform.
    SecureVote uses state-of-the-art facial recognition to ensure that every vote is cast by the right person, and only once. 
    Our mission is to make the democratic process more transparent and trustworthy.
    """)

    st.subheader("Features")
    col1, col2, col3 = st.columns(3)
    with col1:
        st.info("**Biometric Security**")
        st.write("One person, one vote. Guaranteed by facial verification.")
    with col2:
        st.info("**Simple & Fast**")
        st.write("A clean, intuitive interface makes voting easier than ever.")
    with col3:
        st.info("**Transparent Admin**")
        st.write("Admins can monitor registration and results in real-time.")

def register_page():
    st.header("👤 New Voter Registration")
    st.markdown("---")

    if 'reg_step' not in st.session_state:
        st.session_state.reg_step = 1

    if st.session_state.reg_step == 1:
        st.subheader("Step 1: Enter Your Details")
        with st.form("registration_form"):
            name = st.text_input("Full Name (as per Aadhar)")
            voter_id = st.text_input("Voter ID")
            submitted = st.form_submit_button("Proceed to Face Capture")

        if submitted:
            if not name or not voter_id:
                st.warning("Please fill in both Name and Voter ID.")
            else:
                try:
                    voters_df = pd.read_csv(VOTERS_CSV)
                    if str(voter_id) in voters_df['VoterID'].astype(str).values:
                        st.error("This Voter ID is already registered.")
                    else:
                        st.session_state.reg_details = {'name': name, 'voter_id': voter_id}
                        st.session_state.reg_step = 2
                        st.rerun()
                except (FileNotFoundError, pd.errors.EmptyDataError):
                    st.session_state.reg_details = {'name': name, 'voter_id': voter_id}
                    st.session_state.reg_step = 2
                    st.rerun()

    if st.session_state.reg_step == 2:
        reg_details = st.session_state.reg_details
        st.subheader("Step 2: Capture Your Photo")
        st.info(f"Registering: **{reg_details['name']}** (ID: {reg_details['voter_id']})")
        
        img_file_buffer = st.camera_input("Center your face in the frame and take a photo")

        if img_file_buffer:
            img_path = os.path.join(DATASET_PATH, f"{reg_details['voter_id']}.jpg")
            with open(img_path, "wb") as f:
                f.write(img_file_buffer.getbuffer())
            
            with open(VOTERS_CSV, 'a', newline='') as f:
                writer = csv.writer(f)
                writer.writerow([reg_details['voter_id'], reg_details['name'], img_path])

            st.success("Registration successful!")
            st.image(img_file_buffer, caption="Your registered photo.")
            st.cache_data.clear()
            st.session_state.reg_step = 1
            st.session_state.reg_details = {}
            if st.button("Register Another Voter"):
                st.rerun()

def vote_page():
    st.header("✅ Cast Your Vote")
    st.markdown("---")

    if 'recognized_voter' not in st.session_state:
        st.session_state.recognized_voter = None

    if st.session_state.recognized_voter:
        voter = st.session_state.recognized_voter
        col1, col2 = st.columns([1, 2])
        with col1:
            st.image(voter['ImagePath'], caption="Verified Voter", use_container_width=True)
        with col2:
            st.success(f"Welcome, **{voter['Name']}**!")
            st.write(f"**Voter ID:** {voter['VoterID']}")
        
        st.subheader("Select a Candidate to Cast Your Vote")
        
        # Candidate Cards
        candidates = {"Candidate A": "Party X", "Candidate B": "Party Y", "Candidate C": "Party Z"}
        cols = st.columns(len(candidates))
        
        for i, (name, party) in enumerate(candidates.items()):
            with cols[i]:
                st.image(f"https://placehold.co/300x300/E2E8F0/475569?text={name[0]}&font=inter")
                if st.button(f"Vote for {name} ({party})", use_container_width=True, type="primary"):
                    # Vote is cast immediately on button click
                    with open(VOTES_CSV, 'a', newline='') as f:
                        writer = csv.writer(f)
                        writer.writerow([datetime.now().strftime('%Y-%m-%d %H:%M:%S'), voter['VoterID'], name])
                    st.balloons()
                    st.success("Thank you! Your vote has been recorded.")
                    st.session_state.recognized_voter = None
                    st.rerun()

    else:
        st.info("Please verify your identity to proceed.")
        img_file_buffer = st.camera_input("Take photo for verification")

        if img_file_buffer:
            with st.spinner("Verifying your identity... please wait."):
                known_encodings, known_ids = load_known_faces()
                if not known_encodings:
                    st.error("No voters are registered. Please register first.")
                    return
                
                captured_image = face_recognition.load_image_file(img_file_buffer)
                captured_encodings = face_recognition.face_encodings(captured_image)

                if not captured_encodings:
                    st.error("No face detected. Please try again with better lighting.")
                else:
                    matches = face_recognition.compare_faces(known_encodings, captured_encodings[0])
                    if True in matches:
                        voter_id = known_ids[matches.index(True)]
                        if has_voted(voter_id):
                            st.error("This Voter ID has already cast a vote.")
                        else:
                            voters_df = pd.read_csv(VOTERS_CSV)
                            voter_info = voters_df[voters_df['VoterID'].astype(str) == str(voter_id)].iloc[0]
                            st.session_state.recognized_voter = voter_info.to_dict()
                            st.rerun()
                    else:
                        st.error("Voter not recognized. Please ensure you are registered.")

def admin_page():
    st.header("🔒 Admin Panel")
    password = st.text_input("Enter Admin Password", type="password")

    if password == ADMIN_PASSWORD:
        st.success("Access Granted")
        
        # Display key metrics
        try:
            voters_count = len(pd.read_csv(VOTERS_CSV))
            votes_count = len(pd.read_csv(VOTES_CSV))
        except (FileNotFoundError, pd.errors.EmptyDataError):
            voters_count = 0
            votes_count = 0
            
        col1, col2 = st.columns(2)
        col1.metric("Total Registered Voters", voters_count)
        col2.metric("Total Votes Cast", votes_count)
        st.markdown("---")

        tab1, tab2 = st.tabs(["📊 Voting Results", "👥 Registered Voters"])

        with tab1:
            st.subheader("Voting Results")
            try:
                votes_df = pd.read_csv(VOTES_CSV)
                voters_df = pd.read_csv(VOTERS_CSV)
                full_results = pd.merge(votes_df, voters_df[['VoterID', 'Name']], on='VoterID', how='left')
                
                if not full_results.empty:
                    st.dataframe(full_results)
                    st.subheader("Vote Distribution")
                    vote_counts = votes_df['Candidate'].value_counts()
                    st.bar_chart(vote_counts)
                else:
                    st.info("No votes have been cast yet.")
            except (FileNotFoundError, pd.errors.EmptyDataError):
                st.info("No votes have been cast yet.")
        
        with tab2:
            st.subheader("Registered Voter Details")
            try:
                voters_df = pd.read_csv(VOTERS_CSV)
                st.dataframe(voters_df)
            except (FileNotFoundError, pd.errors.EmptyDataError):
                st.info("No voters have registered yet.")

    elif password:
        st.error("Incorrect Password")

# --- Main App Router ---
def main():
    st.set_page_config(page_title="SecureVote", page_icon="🗳️", layout="centered")
    initialize_files()
    
    # Custom SVG logo in sidebar
    logo_svg = """
    <svg width="100" height="100" viewBox="0 0 128 128" fill="none" xmlns="http://www.w3.org/2000/svg">
        <circle cx="64" cy="64" r="60" fill="#BFDBFE" stroke="#60A5FA" stroke-width="8"/>
        <path d="M36 64L56 84L92 48" stroke="#2563EB" stroke-width="12" stroke-linecap="round" stroke-linejoin="round"/>
    </svg>
    """
    st.sidebar.markdown(f'<div style="text-align: center">{logo_svg}</div>', unsafe_allow_html=True)
        
    st.sidebar.title("Navigation")
    
    page_options = ["Home", "Register", "Cast Your Vote", "Admin Panel"]
    page = st.sidebar.radio("Go to", page_options)

    if page == "Home":
        home_page()
    elif page == "Register":
        register_page()
    elif page == "Cast Your Vote":
        vote_page()
    elif page == "Admin Panel":
        admin_page()

if __name__ == "__main__":
    main()

