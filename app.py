import html
import json
import re
from pathlib import Path

import streamlit as st

from modules.database import (
    initialize_database,
    save_media,
    get_media_list,
    get_media_by_id,
    delete_media,
    save_demo_session,
    start_demo_access,
    get_demo_session,
    verify_demo_credentials,
    set_demo_session_logged_in,
    update_demo_dashboard_page,
)
from modules.media_handler import (
    save_uploaded_file,
    validate_media_url,
    download_media_from_url,
)
from modules.transcription import transcribe_media
from modules.chaptering import create_chapters, format_timestamp
from modules.search_engine import build_search_index, search_segments
from modules.study_tools import (
    generate_summary,
    generate_notes,
    generate_quiz,
    generate_flashcards,
)


# =========================================================
# PAGE CONFIGURATION
# =========================================================

st.set_page_config(
    page_title="ClipQuest | Media Intelligence Workspace",
    page_icon="🎬",
    layout="wide",
    initial_sidebar_state="auto",
)


@st.cache_resource(show_spinner=False)
def init_db_once():
    initialize_database()
    return True


init_db_once()

VIDEO_EXTENSIONS = {".mp4", ".mov", ".mkv", ".webm", ".mpeg"}
AUDIO_EXTENSIONS = {".mp3", ".wav", ".m4a", ".aac", ".flac", ".ogg"}


# =========================================================
# SESSION STATE
# =========================================================

DEFAULTS = {
    "page": "landing",
    "dashboard_page": "Home",
    "logged_in": False,
    "demo_email": "",
    "demo_password": "",
    "demo_name": "",
    "search_results": [],
    "search_status": "",
    "segment_view": None,
    "search_indexes": {},
    "library": [],
    "stats": {},
    "generated_output": None,
    "last_upload_result": None,
    "last_url_result": None,
    "quiz_answers": {},
    "quiz_submitted": False,
    "quiz_filter": "All",
    "media_source_tab": "upload",
}

for key, value in DEFAULTS.items():
    if key not in st.session_state:
        st.session_state[key] = value

if not st.session_state.get("_session_restored"):
    saved_session = get_demo_session()
    if saved_session:
        if saved_session.get("logged_in") and saved_session.get("is_demo"):
            st.session_state.demo_name = "Demo User"
            st.session_state.demo_email = "demo@clipquest.local"
            st.session_state.logged_in = True
            st.session_state.dashboard_page = saved_session.get("dashboard_page") or "Home"
            st.session_state.page = "dashboard"
        else:
            st.session_state.demo_name = saved_session.get("name") or ""
            st.session_state.demo_email = saved_session.get("email") or ""
            if saved_session.get("logged_in"):
                st.session_state.logged_in = True
                st.session_state.dashboard_page = saved_session.get("dashboard_page") or "Home"
                st.session_state.page = "dashboard"
    st.session_state._session_restored = True


# =========================================================
# NAVIGATION
# =========================================================

def go_to(destination):
    st.session_state.page = destination


def start_demo():
    start_demo_access(dashboard_page="Home")
    st.session_state.demo_name = "Demo User"
    st.session_state.demo_email = "demo@clipquest.local"
    st.session_state.demo_password = ""
    st.session_state.logged_in = True
    st.session_state.dashboard_page = "Home"
    st.session_state.page = "dashboard"


def open_dashboard(section="Home"):
    st.session_state.dashboard_page = section
    st.session_state.page = "dashboard"
    if st.session_state.logged_in:
        update_demo_dashboard_page(section)


def logout():
    set_demo_session_logged_in(False, is_demo=False)
    st.session_state.logged_in = False
    st.session_state.demo_password = ""
    st.session_state.search_results = []
    st.session_state.search_status = ""
    st.session_state.segment_view = None
    st.session_state.generated_output = None
    st.session_state.page = "landing"


def exit_app():
    set_demo_session_logged_in(False, is_demo=False)
    st.session_state.logged_in = False
    st.session_state.search_results = []
    st.session_state.search_status = ""
    st.session_state.segment_view = None
    st.session_state.page = "goodbye"


# =========================================================
# HTML HELPERS
# =========================================================

@st.cache_data(show_spinner=False, max_entries=256)
def clean_html(markup):
    return re.sub(r"\n\s*", "", markup.strip())


def render_html(markup):
    st.markdown(clean_html(markup), unsafe_allow_html=True)


def safe_json_list(value):
    try:
        result = json.loads(value or "[]")
        return result if isinstance(result, list) else []
    except (json.JSONDecodeError, TypeError):
        return []


def section_heading(eyebrow, title, description, icon="✦"):
    render_html(f"""
    <div class="section-heading">
      <div class="section-eyebrow"><span>{icon}</span>{html.escape(eyebrow)}</div>
      <div class="section-title">{title}</div>
      <div class="section-description">{description}</div>
    </div>
    """)


def mini_label(text):
    render_html(f'<div class="mini-label">{html.escape(text)}</div>')


# =========================================================
# COMPLETE VISUAL REDESIGN — NAVY / GLASS / EDITORIAL LAYOUT
# =========================================================

APP_CSS = """
@import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700&family=Manrope:wght@400;500;600;700;800&display=swap');

:root {
  --bg: #050b17;
  --panel: rgba(12, 27, 49, .78);
  --panel-strong: rgba(15, 35, 62, .94);
  --line: rgba(139, 190, 232, .17);
  --blue: #4f8cff;
  --cyan: #55d6ef;
  --white: #f4f8ff;
  --muted: #9db0c8;
}

html, body, [class*="css"], .stApp {
  font-family: 'DM Sans', sans-serif;
}
.stApp {
  color: var(--white);
  background:
    radial-gradient(ellipse at 14% 0%, rgba(36, 104, 190, .19), transparent 34%),
    radial-gradient(ellipse at 90% 22%, rgba(16, 166, 194, .10), transparent 28%),
    radial-gradient(ellipse at 55% 100%, rgba(31, 74, 143, .16), transparent 36%),
    linear-gradient(145deg, #040916 0%, #08162a 48%, #050d1b 100%);
}
.block-container {
  max-width: 1380px;
  padding: 1.55rem 2.2rem 3rem;
}
header[data-testid="stHeader"] { background: transparent; }
footer { visibility: hidden; }
[data-testid="stAppDeployButton"], [data-testid="stMainMenu"],
.stDeployButton, #MainMenu { display: none !important; }

h1, h2, h3, h4 { font-family: 'Manrope', sans-serif !important; color: var(--white) !important; }
p, label, .stMarkdown { color: #d7e3f2; }
small, [data-testid="stCaptionContainer"] { color: var(--muted) !important; }

/* Brand */
.brand-lockup { display:flex; align-items:center; gap:12px; padding:7px 0 20px; }
.brand-symbol {
  width:43px; height:43px; display:grid; place-items:center; border-radius:15px;
  color:white; font-size:19px; font-weight:900;
  background:linear-gradient(145deg,#56d8ef,#3978fa 70%);
  box-shadow:0 10px 28px rgba(40,124,238,.30);
}
.brand-name { font:800 24px 'Manrope',sans-serif; letter-spacing:-1px; color:#f7fbff; }
.brand-sub { color:#829bb8; font-size:10px; letter-spacing:2px; text-transform:uppercase; margin-top:1px; }

/* Landing */
.landing-shell { padding:26px 0 10px; }
.landing-kicker {
  display:inline-flex; align-items:center; gap:9px; padding:8px 13px;
  border:1px solid rgba(91,190,239,.26); border-radius:30px;
  background:rgba(20,60,96,.34); color:#9fe8ff; font-size:12px; font-weight:700;
  letter-spacing:.7px; text-transform:uppercase;
}
.kicker-dot { width:7px; height:7px; border-radius:50%; background:#53d7ec; box-shadow:0 0 12px #53d7ec; }
.landing-title {
  font:800 clamp(45px,6.3vw,82px)/1.02 'Manrope',sans-serif;
  letter-spacing:-4px; color:#f7fbff; margin:25px 0 20px;
}
.landing-title em { color:#62d8f0; font-style:normal; }
.landing-copy { max-width:550px; color:#aebfd3; font-size:17px; line-height:1.8; }
.landing-proof { display:flex; flex-wrap:wrap; gap:20px; margin-top:28px; color:#9db5cf; font-size:12px; }
.landing-proof span { display:flex; align-items:center; gap:7px; }
.landing-proof b { color:#62d8f0; font-size:15px; }
.product-stage {
  position:relative; min-height:490px; display:flex; align-items:center; justify-content:center;
}
.stage-glow {
  position:absolute; width:380px; height:380px; border-radius:50%;
  background:rgba(26,125,218,.17); filter:blur(65px);
}
.product-window {
  z-index:1; width:min(100%,520px); padding:17px; border-radius:28px;
  background:linear-gradient(145deg,rgba(28,58,91,.82),rgba(7,19,37,.94));
  border:1px solid rgba(126,196,239,.28);
  box-shadow:0 35px 100px rgba(0,0,0,.42), inset 0 1px rgba(255,255,255,.08);
  transform:rotate(1.3deg);
}
.window-bar { display:flex; align-items:center; justify-content:space-between; padding:2px 3px 15px; }
.window-dots { display:flex; gap:6px; }
.window-dots i { width:8px; height:8px; border-radius:50%; background:#4c8dc1; }
.window-status { color:#7fe0ee; font-size:10px; letter-spacing:1.5px; text-transform:uppercase; }
.preview-video {
  height:205px; border-radius:19px; display:grid; place-items:center;
  background:
    linear-gradient(135deg,rgba(8,28,52,.1),rgba(4,14,29,.45)),
    radial-gradient(circle at 50% 48%,rgba(64,177,230,.30),transparent 30%),
    linear-gradient(135deg,#1c4770,#0b1c34 65%,#102b4a);
  border:1px solid rgba(123,195,237,.18);
}
.preview-play {
  width:67px; height:67px; display:grid; place-items:center; padding-left:4px;
  border-radius:50%; color:white; font-size:23px;
  background:linear-gradient(145deg,#58d7ec,#3478f5);
  box-shadow:0 0 0 12px rgba(72,173,231,.10),0 12px 35px rgba(34,114,230,.42);
}
.preview-info { display:flex; justify-content:space-between; gap:12px; margin:15px 2px 9px; }
.preview-info strong { color:#f4f9ff; font-size:13px; }
.preview-info span { color:#8faac5; font-size:11px; }
.preview-track { height:5px; background:#1b3857; border-radius:10px; overflow:hidden; }
.preview-track i { display:block; width:64%; height:100%; background:linear-gradient(90deg,#3978fa,#5bd7eb); border-radius:10px; }
.preview-search {
  margin-top:15px; padding:13px 14px; border-radius:13px;
  background:rgba(3,14,28,.65); border:1px solid rgba(128,186,225,.15);
  color:#a9bfd4; font-size:12px;
}
.preview-search b { color:#63d9ed; margin-right:8px; }
.floating-chip {
  position:absolute; z-index:2; padding:12px 15px; border-radius:14px;
  background:rgba(14,38,65,.91); border:1px solid rgba(104,191,231,.27);
  box-shadow:0 15px 35px rgba(0,0,0,.25); color:#dff6ff; font-size:12px;
}
.chip-one { top:65px; right:-2px; }
.chip-two { bottom:65px; left:-10px; }
.landing-bottom { margin-top:35px; padding:23px 0 5px; border-top:1px solid rgba(133,180,220,.13); }
.landing-bottom-title { color:#f1f7ff; font:700 13px 'Manrope'; margin-bottom:7px; }
.landing-bottom-copy { color:#8fa7c1; font-size:12px; line-height:1.6; }

/* Common page composition */
.page-topline { display:flex; align-items:center; justify-content:space-between; gap:15px; margin:4px 0 23px; }
.breadcrumb { color:#829bb7; font-size:12px; letter-spacing:.4px; }
.section-heading { margin:7px 0 24px; }
.section-eyebrow { display:flex; align-items:center; gap:8px; color:#65d7ee; font-size:11px; font-weight:800; letter-spacing:1.8px; text-transform:uppercase; margin-bottom:9px; }
.section-title { color:#f4f8ff; font:800 clamp(27px,3vw,38px)/1.16 'Manrope',sans-serif; letter-spacing:-1.2px; }
.section-description { color:#9fb3ca; font-size:14px; line-height:1.65; margin-top:9px; max-width:760px; }
.mini-label { color:#6dd9ee; font-size:10px; font-weight:800; letter-spacing:1.6px; text-transform:uppercase; margin:4px 0 11px; }
.panel {
  background:linear-gradient(145deg,rgba(17,40,67,.88),rgba(8,22,41,.88));
  border:1px solid rgba(131,187,226,.17); border-radius:22px;
  padding:22px; box-shadow:0 18px 48px rgba(0,0,0,.15),inset 0 1px rgba(255,255,255,.035);
}
.panel-soft {
  background:rgba(11,29,51,.65); border:1px solid rgba(128,185,225,.14);
  border-radius:18px; padding:17px;
}
.panel-kicker { color:#68d8ed; font-size:10px; font-weight:800; letter-spacing:1.5px; text-transform:uppercase; }
.panel-title { color:#f5f9ff; font:750 18px 'Manrope'; margin:6px 0; }
.panel-copy { color:#9fb3c9; font-size:12px; line-height:1.65; }
.metric-card {
  min-height:137px; padding:19px; border-radius:19px; position:relative; overflow:hidden;
  background:linear-gradient(145deg,rgba(20,49,81,.92),rgba(8,24,44,.95));
  border:1px solid rgba(119,184,229,.18);
}
.metric-card:after { content:''; position:absolute; width:100px; height:100px; right:-38px; top:-38px; border-radius:50%; background:rgba(68,164,225,.11); }
.metric-icon { font-size:20px; margin-bottom:13px; }
.metric-value { color:#f5fbff; font:800 28px 'Manrope'; }
.metric-label { color:#91a9c3; font-size:11px; margin-top:4px; }
.action-tile {
  min-height:155px; padding:18px; border-radius:18px;
  background:linear-gradient(145deg,rgba(19,44,72,.84),rgba(8,23,42,.9));
  border:1px solid rgba(123,181,222,.16);
}
.action-icon { font-size:24px; margin-bottom:15px; }
.action-title { color:#f5f9ff; font:750 14px 'Manrope'; }
.action-copy { color:#94abc3; font-size:11px; line-height:1.55; margin-top:6px; }

/* Auth and welcome */
.auth-wrap { max-width:590px; margin:22px auto 0; }
.auth-top-art {
  height:95px; border-radius:18px; margin-bottom:21px;
  background:radial-gradient(circle at 50% 100%,rgba(70,184,230,.28),transparent 48%),linear-gradient(120deg,#14385d,#0a1a31);
  border:1px solid rgba(119,188,229,.16); display:grid; place-items:center;
  color:#7be3f0; font-size:30px;
}
.center-copy { text-align:center; }
.center-copy h1 { font:800 30px 'Manrope'; letter-spacing:-1px; margin-bottom:5px; }
.center-copy p { color:#9db2c9; font-size:13px; }
.auth-note { text-align:center; color:#7f98b4; font-size:11px; line-height:1.6; margin-top:14px; }
.welcome-banner {
  text-align:center; padding:45px 20px 30px; border-radius:28px;
  background:radial-gradient(ellipse at 50% 0%,rgba(41,137,209,.2),transparent 60%),rgba(11,28,49,.48);
  border:1px solid rgba(130,190,230,.16);
}
.welcome-star { font-size:54px; color:#65d9ee; margin-bottom:14px; }
.welcome-title { color:#f6fbff; font:800 clamp(32px,5vw,48px) 'Manrope'; letter-spacing:-1.8px; }
.welcome-title em { color:#69d9ed; font-style:normal; }
.welcome-sub { color:#9db2c9; font-size:15px; margin-top:9px; }
.welcome-feature {
  text-align:left; padding:17px; border-radius:16px; background:rgba(12,33,57,.78);
  border:1px solid rgba(117,184,226,.16);
}
.welcome-feature strong { display:block; color:#edf8ff; font-size:13px; margin:8px 0 3px; }
.welcome-feature span { color:#91a9c2; font-size:11px; }

/* Sidebar */
section[data-testid="stSidebar"] {
  background:linear-gradient(180deg,#071326 0%,#0a1d34 56%,#071426 100%);
  border-right:1px solid rgba(130,184,224,.15);
}
section[data-testid="stSidebar"] > div { padding:1.2rem .9rem; }
.profile-card {
  display:flex; align-items:center; gap:11px; padding:13px; margin:5px 0 21px;
  background:rgba(23,49,77,.67); border:1px solid rgba(130,187,226,.16); border-radius:16px;
}
.avatar {
  width:39px; height:39px; flex:none; display:grid; place-items:center; border-radius:13px;
  color:white; font-weight:800; background:linear-gradient(145deg,#59d8ed,#3978f5);
}
.profile-name { color:#f3f8ff; font-size:13px; font-weight:750; }
.profile-email { color:#8ea8c3; font-size:10px; overflow-wrap:anywhere; }
.sidebar-caption { color:#718ba8; font-size:10px; letter-spacing:1.5px; text-transform:uppercase; margin:10px 8px; }

/* Buttons and inputs */
.stButton > button {
  min-height:43px; border-radius:12px; color:#eaf5ff;
  border:1px solid rgba(118,180,222,.22);
  background:linear-gradient(145deg,rgba(24,52,83,.94),rgba(11,29,51,.96));
  font-weight:700; transition:all .18s ease;
}
.stButton > button:hover {
  color:white; border-color:rgba(88,204,239,.7);
  background:linear-gradient(145deg,rgba(32,76,116,.98),rgba(13,44,70,.98));
  box-shadow:0 8px 25px rgba(23,130,198,.15); transform:translateY(-1px);
}
.st-key-landing_get_started button, .st-key-enter_clipquest button,
.st-key-signin_submit button, .st-key-signup_submit button,
.st-key-process_media button, .st-key-deep_search_button button,
.st-key-study_generate button, .st-key-check_media_link button {
  color:white !important; border:1px solid rgba(100,218,239,.36) !important;
  background:linear-gradient(110deg,#326ff0,#087f9f) !important;
  box-shadow:0 9px 27px rgba(37,110,221,.22) !important;
}
.st-key-landing_get_started button, .st-key-enter_clipquest button { border-radius:30px !important; min-height:49px; padding:0 25px; }
.st-key-dashboard_logout button, .st-key-sidebar_exit button, .st-key-dashboard_exit button {
  border-color:rgba(236,116,126,.24) !important; background:rgba(112,35,49,.26) !important;
}
.stTextInput input, .stTextArea textarea, .stNumberInput input {
  background:rgba(4,16,31,.83) !important; color:#f3f8ff !important;
  border:1px solid rgba(121,180,222,.23) !important; border-radius:12px !important;
}
.stSelectbox div[data-baseweb="select"] > div {
  background:rgba(4,16,31,.83) !important; color:#f3f8ff !important;
  border:1px solid rgba(121,180,222,.23) !important; border-radius:12px !important;
}
[data-testid="stFileUploaderDropzone"] {
  border:1.5px dashed rgba(87,193,235,.48) !important; border-radius:18px !important;
  background:linear-gradient(145deg,rgba(13,43,70,.74),rgba(7,22,40,.8)) !important;
  padding:28px 16px !important;
}
[data-testid="stFileUploaderDropzone"] button {
  border-radius:10px !important; background:rgba(48,112,190,.28) !important;
  color:#eaf7ff !important; border:1px solid rgba(108,191,231,.24) !important;
}
div[data-testid="stAlert"] {
  background:rgba(17,48,75,.78); border:1px solid rgba(112,185,225,.22);
  border-radius:14px; color:#eaf5ff;
}
div[data-testid="stVerticalBlockBorderWrapper"] {
  background:linear-gradient(145deg,rgba(17,40,67,.86),rgba(8,22,41,.90));
  border:1px solid rgba(131,187,226,.17) !important; border-radius:20px !important;
  box-shadow:0 15px 40px rgba(0,0,0,.14),inset 0 1px rgba(255,255,255,.035);
}
details[data-testid="stExpander"] {
  background:rgba(11,29,51,.74); border:1px solid rgba(119,181,222,.16); border-radius:14px;
}
.stProgress > div > div > div > div { background:linear-gradient(90deg,#3478f5,#5bd9eb); }
hr { border-color:rgba(126,179,219,.14) !important; }


/* STRUCTURAL LAYOUT UPDATE — split authentication, onboarding journey, workspace grid */
.auth-layout { display:grid; grid-template-columns:1.05fr .95fr; gap:26px; max-width:1040px; margin:24px auto 0; align-items:stretch; }
.auth-story { min-height:530px; padding:38px; border-radius:28px; display:flex; flex-direction:column; justify-content:space-between; background:linear-gradient(145deg,#102f55,#09182e 72%); border:1px solid rgba(113,190,235,.2); position:relative; overflow:hidden; }
.auth-story:after { content:''; position:absolute; width:300px; height:300px; border-radius:50%; right:-100px; bottom:-100px; background:rgba(47,156,223,.18); filter:blur(8px); }
.auth-story-kicker { color:#72ddec; font-size:11px; font-weight:800; letter-spacing:2px; text-transform:uppercase; }
.auth-story-title { color:#f6fbff; font:800 clamp(34px,4vw,52px)/1.08 'Manrope'; letter-spacing:-2px; margin:22px 0 14px; }
.auth-story-copy { color:#a9bfd6; font-size:14px; line-height:1.8; max-width:390px; }
.auth-story-points { display:grid; gap:12px; margin-top:28px; position:relative; z-index:1; }
.auth-story-point { display:flex; gap:12px; align-items:center; color:#d9eafa; font-size:13px; padding:12px 14px; background:rgba(4,18,35,.48); border:1px solid rgba(132,193,231,.14); border-radius:13px; }
.auth-story-point b { color:#70dff0; font-size:17px; }
.auth-form-panel { min-height:530px; padding:34px; border-radius:28px; background:rgba(10,25,45,.82); border:1px solid rgba(132,190,229,.19); box-shadow:0 24px 65px rgba(0,0,0,.22); }
.auth-form-panel .auth-top-art { height:70px; margin-bottom:22px; }
.auth-form-panel [data-testid="stTextInput"] { margin-bottom:10px; }
.welcome-layout { display:grid; grid-template-columns:1.15fr .85fr; gap:22px; margin-top:24px; align-items:stretch; }
.welcome-main { min-height:410px; padding:42px; border-radius:28px; display:flex; flex-direction:column; justify-content:center; background:radial-gradient(circle at 85% 15%,rgba(52,165,222,.24),transparent 32%),linear-gradient(135deg,#12365f,#09182f 75%); border:1px solid rgba(130,194,235,.2); }
.welcome-main .welcome-title { font-size:clamp(35px,4vw,54px); line-height:1.1; }
.welcome-side { padding:27px; border-radius:26px; background:rgba(10,26,46,.75); border:1px solid rgba(130,190,230,.17); }
.welcome-step { display:grid; grid-template-columns:42px 1fr; gap:12px; padding:16px 0; border-bottom:1px solid rgba(130,190,230,.13); }
.welcome-step:last-child { border-bottom:0; }
.welcome-step-num { width:38px; height:38px; display:grid; place-items:center; border-radius:12px; background:rgba(60,143,211,.2); color:#7ce2ef; font-weight:800; }
.welcome-step strong { display:block; color:#f1f8ff; font-size:13px; margin:1px 0 4px; }
.welcome-step span { color:#91a9c2; font-size:11px; line-height:1.55; }
.workspace-intro { display:grid; grid-template-columns:1.4fr .8fr; gap:22px; align-items:end; margin-bottom:25px; }
.workspace-hero { padding:30px 32px; border-radius:25px; background:linear-gradient(120deg,#153e6b,#0a1b34 78%); border:1px solid rgba(124,191,235,.2); }
.workspace-hero h2 { font:800 clamp(30px,3.2vw,42px)/1.1 'Manrope'; letter-spacing:-1.6px; margin:8px 0; }
.workspace-hero p { color:#a9bfd6; max-width:630px; line-height:1.65; font-size:13px; }
.workspace-aside { padding:22px; border-radius:22px; background:rgba(10,27,47,.78); border:1px solid rgba(124,191,235,.16); }
.workspace-aside strong { color:#f4f9ff; display:block; font:750 18px 'Manrope'; margin:8px 0; }
.workspace-grid { display:grid; grid-template-columns:repeat(2,minmax(0,1fr)); gap:16px; }
.workspace-card { min-height:170px; padding:23px; border-radius:21px; background:linear-gradient(145deg,rgba(20,49,81,.94),rgba(7,22,41,.96)); border:1px solid rgba(125,186,228,.19); display:flex; flex-direction:column; justify-content:space-between; }
.workspace-card-top { display:flex; justify-content:space-between; align-items:flex-start; }
.workspace-card-icon { width:46px; height:46px; display:grid; place-items:center; border-radius:14px; background:rgba(76,160,221,.18); color:#79deef; font-size:22px; }
.workspace-card-tag { color:#79deef; font-size:9px; letter-spacing:1.4px; font-weight:800; }
.workspace-card h3 { font:750 18px 'Manrope'; margin:15px 0 5px; }
.workspace-card p { color:#9db3ca; font-size:12px; line-height:1.6; margin:0; }
@media(max-width:850px){ .auth-layout,.welcome-layout,.workspace-intro {grid-template-columns:1fr;} .auth-story {min-height:300px;} .auth-form-panel {min-height:auto;} .workspace-grid {grid-template-columns:1fr;} }

/* Search results and library */
.result-card {
  padding:20px; border-radius:20px; margin:12px 0;
  background:linear-gradient(145deg,rgba(17,42,70,.88),rgba(8,22,40,.94));
  border:1px solid rgba(126,185,226,.17);
}
.result-type {
  display:inline-block; color:#79e0ef; background:rgba(20,132,164,.14);
  border:1px solid rgba(75,198,224,.2); border-radius:8px; padding:4px 8px;
  font-size:10px; font-weight:800; letter-spacing:.8px; text-transform:uppercase;
}
.result-title { color:#f4f9ff; font:750 16px 'Manrope'; margin:10px 0 5px; overflow-wrap:anywhere; }
.result-time { color:#69d9ed; font:800 13px 'Manrope'; }
.result-body { color:#c6d6e7; font-size:13px; line-height:1.7; margin-top:10px; }
.result-meta { color:#819bb6; font-size:11px; margin-top:8px; }
.score-pill {
  display:inline-block; padding:5px 9px; margin:10px 6px 0 0; border-radius:8px;
  color:#bfe9ff; background:rgba(43,113,196,.17); border:1px solid rgba(77,156,221,.22);
  font-size:10px; font-weight:750;
}
.library-card {
  padding:18px; border-radius:18px; height:100%;
  background:linear-gradient(145deg,rgba(18,44,72,.9),rgba(8,22,40,.93));
  border:1px solid rgba(123,183,224,.17);
}
.library-icon {
  width:48px; height:48px; display:grid; place-items:center; border-radius:15px;
  background:linear-gradient(145deg,rgba(67,142,226,.28),rgba(30,188,203,.14));
  border:1px solid rgba(108,190,230,.2); font-size:22px; margin-bottom:13px;
}
.library-name { color:#f1f7ff; font:750 14px 'Manrope'; overflow-wrap:anywhere; }
.library-meta { color:#8ea8c1; font-size:11px; margin:7px 0 13px; }
.empty-state {
  text-align:center; padding:38px 20px; border-radius:20px;
  background:rgba(12,31,53,.62); border:1px dashed rgba(117,184,226,.25);
}
.empty-icon { font-size:34px; margin-bottom:10px; }
.empty-title { color:#eff7ff; font:750 17px 'Manrope'; }
.empty-copy { color:#91a9c2; font-size:12px; margin-top:7px; }

/* Footer */
.site-footer {
  margin-top:38px; padding:22px 24px; border-radius:20px;
  background:rgba(7,21,39,.78); border:1px solid rgba(120,178,218,.14);
}
.footer-grid { display:grid; grid-template-columns:1.2fr 1fr 1fr; gap:25px; }
.footer-head { color:#eaf5ff; font:750 12px 'Manrope'; margin-bottom:8px; }
.footer-text { color:#8fa7c0; font-size:11px; line-height:1.7; }
.footer-bottom { border-top:1px solid rgba(125,179,219,.13); padding-top:13px; margin-top:18px; text-align:center; color:#718ba7; font-size:10px; }

@media(max-width:850px) {
  .block-container { padding:1rem 1rem 2rem; }
  .landing-title { letter-spacing:-2px; }
  .product-stage { min-height:350px; margin-top:15px; }
  .chip-one { right:0; top:15px; }
  .chip-two { left:0; bottom:10px; }
  .footer-grid { grid-template-columns:1fr; gap:15px; }
}
"""

PREMIUM_CSS = ""


DARK_THEME_CSS = """
/* Clean premium palette: warm white, charcoal and vivid violet */
:root { --page:#f4f6fb; --ink:#20243a; --muted:#68718a; --primary:#6657e8; --primary2:#8a5cf6; --accent:#16a6a1; }
.stApp { background:linear-gradient(135deg,#f5f7fc 0%,#eef1f9 55%,#f8f8fc 100%) !important; color:#20243a !important; }
.block-container { max-width:1440px !important; padding-top:1.5rem !important; }
h1,h2,h3,h4,p,label,.stMarkdown { color:#20243a; }
[data-testid="stCaptionContainer"],small { color:#68718a !important; }

/* Brand */
.brand-name { color:#20243a !important; }
.brand-sub { color:#7c8499 !important; }
.brand-symbol { background:linear-gradient(135deg,#6657e8,#9b62f6) !important; box-shadow:0 8px 22px rgba(102,87,232,.25) !important; }

/* Hero sections and content cards */
.launch-hero { background:linear-gradient(120deg,#27264b 0%,#45418a 58%,#6956d9 100%) !important; border:1px solid rgba(255,255,255,.3) !important; box-shadow:0 22px 50px rgba(55,48,125,.18) !important; }
.launch-headline { color:#fff !important; }
.launch-description { color:#e7e7f7 !important; }
.launch-kicker,.launch-benefits { color:#ecebff !important; }
.launch-feature,.onboard-step,.auth-choice-card,.home-stat,.home-action-row,.home-recent-panel,.home-recent-empty {
  background:#fff !important; border:1px solid #e1e5f0 !important; box-shadow:0 9px 26px rgba(35,43,78,.07) !important;
}
.launch-feature h3,.onboard-step strong,.auth-choice-card h2,.home-action-row strong,.home-recent-item strong { color:#20243a !important; }
.launch-feature p,.onboard-step p,.auth-choice-card p,.auth-choice-heading p,.auth-choice-note,.home-action-row p,.home-recent-item small { color:#68718a !important; }
.launch-feature-top,.onboard-step-top,.auth-choice-tag { color:#6657e8 !important; }
.launch-feature-top b,.onboard-step-top b,.auth-choice-symbol,.home-stat-symbol,.home-action-icon,.home-recent-icon {
  background:#f0edff !important; color:#6657e8 !important;
}
.auth-choice-heading h1,.onboard-heading,.home-section-title { color:#20243a !important; }
.auth-choice-primary { background:linear-gradient(145deg,#f1efff,#fff) !important; border-color:#cfc8ff !important; }
.onboard-hero { background:linear-gradient(120deg,#eeecff,#fff 75%) !important; border:1px solid #ddd8ff !important; }
.onboard-hero h1 { color:#20243a !important; }
.onboard-hero h1 span { color:#6657e8 !important; }
.onboard-hero p { color:#68718a !important; }

/* Dashboard */
.home-hero { background:linear-gradient(120deg,#eeecff,#fafaff 78%) !important; border:1px solid #ddd8ff !important; box-shadow:0 12px 32px rgba(55,48,125,.08) !important; }
.home-hero h1 { color:#20243a !important; }
.home-hero p { color:#68718a !important; }
.home-hero-mark { background:#fff !important; border:1px solid #e1e5f0 !important; color:#6657e8 !important; }
.home-hero-mark span { background:linear-gradient(135deg,#6657e8,#9b62f6) !important; }
.home-hero-mark small { color:#68718a !important; }
.home-stat-value,.home-recent-empty strong { color:#20243a !important; }
.home-stat-label,.home-recent-empty p { color:#68718a !important; }
.home-recent-item { border-bottom-color:#edf0f6 !important; }

/* Authentication and welcome */
.auth-story,.auth-form-panel,.welcome-main,.welcome-side {
  background:linear-gradient(145deg,#292747,#39345f) !important; border:1px solid #514b83 !important;
}
.auth-story-title,.welcome-main .welcome-title,.auth-form-panel h1 { color:#fff !important; }
.auth-story-copy,.welcome-step span,.auth-form-panel p { color:#d6d4ea !important; }
.welcome-step strong { color:#fff !important; }
.welcome-step { border-bottom-color:rgba(255,255,255,.13) !important; }
.welcome-step-num { background:rgba(255,255,255,.13) !important; color:#d9d2ff !important; }

/* Sidebar styling without overriding Streamlit's responsive width */
section[data-testid="stSidebar"] {
  background:linear-gradient(180deg,#24233f 0%,#302d55 100%) !important;
  border-right:1px solid #45416f !important;
}
section[data-testid="stSidebar"] > div { padding:1.2rem .9rem !important; }
section[data-testid="stSidebar"] [data-testid="stMarkdownContainer"] p { color:#e6e4f5 !important; }
section[data-testid="stSidebar"] .stButton > button {
  min-height:45px !important; text-align:left !important; padding-left:14px !important;
  color:#e9e7f8 !important; background:rgba(255,255,255,.07) !important;
  border:1px solid rgba(255,255,255,.12) !important; box-shadow:none !important;
}
section[data-testid="stSidebar"] .stButton > button:hover {
  color:#fff !important; background:rgba(139,119,255,.28) !important;
  border-color:#a99bff !important;
}
.profile-card { background:rgba(255,255,255,.09) !important; border-color:rgba(255,255,255,.14) !important; }
.profile-name { color:#fff !important; }
.profile-email,.sidebar-caption { color:#c0bddb !important; }

/* Inputs and panels */
.stTextInput input,.stTextArea textarea,.stNumberInput input,.stSelectbox div[data-baseweb="select"] > div {
  background:#fff !important; color:#20243a !important; border:1px solid #d9deeb !important; border-radius:12px !important;
}
.stTextInput label,.stTextArea label,.stSelectbox label { color:#444b64 !important; }
[data-testid="stFileUploaderDropzone"] { background:#fafaff !important; border:1.5px dashed #aaa0f2 !important; }
[data-testid="stFileUploaderDropzone"] button { background:#f0edff !important; color:#5142c4 !important; border:1px solid #d8d1ff !important; }
div[data-testid="stVerticalBlockBorderWrapper"],.panel,.panel-soft,.metric-card,.action-tile,.result-card,.library-card {
  background:#fff !important; border:1px solid #e1e5f0 !important; box-shadow:0 8px 24px rgba(35,43,78,.055) !important;
}
.section-title,.panel-title,.metric-value,.action-title,.result-title,.library-name { color:#20243a !important; }
.section-description,.panel-copy,.metric-label,.action-copy,.result-meta,.library-meta { color:#68718a !important; }
div[data-testid="stAlert"] { background:#f1efff !important; border:1px solid #d9d3ff !important; color:#39335f !important; }
details[data-testid="stExpander"] { background:#fff !important; border:1px solid #e1e5f0 !important; }
.result-type,.score-pill { background:#f0edff !important; border:1px solid #d8d1ff !important; color:#5545cb !important; }
.result-time,.section-eyebrow,.mini-label,.panel-kicker,.home-kicker { color:#6657e8 !important; }
.result-body { color:#46506a !important; }
hr { border-color:#e1e5f0 !important; }

/* Clearly highlighted primary and navigation actions */
.st-key-landing_get_started button,
.st-key-auth_signin button,
.st-key-auth_signup button,
.st-key-auth_choice_back button,
.st-key-signup_back button,
.st-key-signin_back button,
.st-key-signup_back_landing button,
.st-key-signin_back_landing button,
.st-key-welcome_back button,
.st-key-enter_clipquest button,
.st-key-dashboard_back_home button,
.st-key-exit_restart button {
  min-height:50px !important;
  color:#fff !important;
  font-weight:800 !important;
  letter-spacing:.2px !important;
  border:1px solid rgba(255,255,255,.55) !important;
  background:linear-gradient(110deg,#6657e8 0%,#895cf4 55%,#a35cf0 100%) !important;
  box-shadow:0 9px 24px rgba(102,87,232,.28) !important;
}
.st-key-landing_get_started button:hover,
.st-key-auth_signin button:hover,
.st-key-auth_signup button:hover,
.st-key-auth_choice_back button:hover,
.st-key-signup_back button:hover,
.st-key-signin_back button:hover,
.st-key-signup_back_landing button:hover,
.st-key-signin_back_landing button:hover,
.st-key-welcome_back button:hover,
.st-key-enter_clipquest button:hover,
.st-key-dashboard_back_home button:hover,
.st-key-exit_restart button:hover {
  color:#fff !important;
  background:linear-gradient(110deg,#5142d1,#7544df 55%,#8d45dc) !important;
  border-color:#b9adff !important;
  box-shadow:0 12px 30px rgba(102,87,232,.38) !important;
  transform:translateY(-2px) !important;
}
.st-key-auth_choice_back,.st-key-signup_back,.st-key-signin_back,.st-key-welcome_back,.st-key-dashboard_back_home {
  max-width:245px !important;
}
.st-key-landing_get_started button,.st-key-enter_clipquest button { font-size:16px !important; }
.st-key-auth_signin button,.st-key-auth_signup button { font-size:15px !important; }

"""

REDESIGN_CSS = """
/* New structural layouts: editorial landing and split workspace dashboard */
.launch-hero {
  padding: 54px 6% 48px; margin: 20px 0 26px; text-align: center;
  border-radius: 30px; background: linear-gradient(135deg,#102f56 0%,#163f70 48%,#087e9f 100%);
  border: 1px solid #c9d9ec; box-shadow: 0 20px 48px rgba(26,57,97,.14);
}
.launch-eyebrow { display:inline-flex; align-items:center; gap:9px; padding:8px 13px; border-radius:30px; background:rgba(255,255,255,.12); color:#d9f6ff; font-size:10px; font-weight:800; letter-spacing:1.8px; }
.launch-dot { width:7px; height:7px; border-radius:50%; background:#69e2e8; }
.launch-headline { margin:24px 0 13px; color:#fff; font:800 clamp(36px,5.4vw,66px)/1.07 'Manrope',sans-serif; letter-spacing:-2.7px; }
.launch-headline span { color:#8de6ee; }
.launch-description { max-width:720px; margin:0 auto; color:#e0edf8 !important; font-size:15px; line-height:1.8; }
.launch-benefits { display:flex; flex-wrap:wrap; justify-content:center; gap:12px 25px; margin-top:25px; color:#e4f8ff; font-size:12px; }
.launch-feature { min-height:190px; padding:22px; border-radius:20px; background:#fff; border:1px solid #dce5ef; box-shadow:0 9px 25px rgba(31,57,89,.06); }
.launch-feature-top { display:flex; align-items:center; justify-content:space-between; color:#2563eb; font-size:11px; font-weight:800; letter-spacing:1px; }
.launch-feature-top b { width:42px; height:42px; display:grid; place-items:center; border-radius:13px; background:#edf4ff; color:#1763b5; font-size:21px; }
.launch-feature h3 { margin:22px 0 7px; color:#172b45 !important; font:750 17px 'Manrope',sans-serif; }
.launch-feature p { margin:0; color:#687b92 !important; font-size:12px; line-height:1.7; }
.launch-footnote { padding:12px 0; color:#718198; font-size:11px; }
.home-hero { display:flex; justify-content:space-between; align-items:center; gap:20px; padding:30px 34px; margin:8px 0 20px; border-radius:25px; background:linear-gradient(120deg,#e8f1ff,#f8fbff 72%); border:1px solid #d6e3f3; }
.home-kicker { color:#2563eb; font-size:10px; font-weight:800; letter-spacing:1.8px; }
.home-hero h1 { margin:8px 0 5px; color:#14243b !important; font:800 clamp(28px,3.4vw,40px)/1.1 'Manrope',sans-serif; letter-spacing:-1.4px; }
.home-hero p { margin:0; color:#60748c !important; font-size:13px; line-height:1.6; }
.home-hero-mark { display:flex; align-items:center; gap:10px; padding:13px 16px; border-radius:17px; background:#fff; border:1px solid #d6e3f3; color:#2563eb; }
.home-hero-mark span { display:grid; place-items:center; width:42px; height:42px; border-radius:13px; color:white; background:linear-gradient(135deg,#2563eb,#0891b2); font-size:18px; }
.home-hero-mark small { color:#52677f; font-size:9px; font-weight:800; letter-spacing:1.2px; }
.home-stat { display:flex; align-items:center; gap:12px; min-height:88px; padding:15px; border-radius:16px; background:#fff; border:1px solid #dce5ef; }
.home-stat-symbol { display:grid; place-items:center; width:38px; height:38px; flex:none; border-radius:12px; background:#edf4ff; color:#2563eb; font-size:19px; }
.home-stat-value { color:#14243b; font:800 24px 'Manrope',sans-serif; }
.home-stat-label { color:#718198; font-size:9px; font-weight:800; letter-spacing:1px; }
.home-section-title { margin:0 0 14px; color:#172b45; font:800 22px 'Manrope',sans-serif; }
.home-action-row { display:flex; align-items:center; gap:13px; min-height:76px; padding:12px 14px; margin-bottom:10px; border-radius:16px; background:#fff; border:1px solid #dce5ef; }
.home-action-icon { display:grid; place-items:center; width:42px; height:42px; flex:none; border-radius:13px; background:#edf4ff; color:#2563eb; font-size:20px; }
.home-action-row strong { color:#172b45; font-size:13px; }
.home-action-row p { margin:3px 0 0; color:#718198 !important; font-size:10px; line-height:1.5; }
.home-recent-panel { padding:7px 15px; border-radius:18px; background:#fff; border:1px solid #dce5ef; }
.home-recent-item { display:flex; align-items:center; gap:11px; padding:13px 0; border-bottom:1px solid #edf1f6; }
.home-recent-item:last-child { border-bottom:0; }
.home-recent-icon { display:grid; place-items:center; width:38px; height:38px; border-radius:12px; background:#edf4ff; font-size:18px; }
.home-recent-item strong { display:block; color:#263c58; font-size:11px; overflow-wrap:anywhere; }
.home-recent-item small { display:block; color:#7a8ba0; font-size:10px; margin-top:4px; }
.home-recent-empty { padding:28px 18px; text-align:center; border:1px dashed #cbd9e9; border-radius:18px; background:#fff; }
.home-empty-icon { color:#2563eb; font-size:28px; margin-bottom:10px; }
.home-recent-empty strong { color:#203a59; font-size:13px; }
.home-recent-empty p { color:#718198 !important; font-size:11px; line-height:1.6; }

.onboard-hero { padding:42px 24px 38px; margin:20px 0 30px; text-align:center; border-radius:28px; background:linear-gradient(135deg,#eaf2ff,#f9fbff 70%); border:1px solid #d6e3f3; }
.onboard-icon { display:grid; place-items:center; width:62px; height:62px; margin:0 auto 17px; border-radius:20px; color:#fff; font-size:27px; background:linear-gradient(135deg,#2563eb,#0891b2); box-shadow:0 10px 25px rgba(37,99,235,.2); }
.onboard-hero h1 { margin:12px 0 8px; color:#14243b !important; font:800 clamp(32px,4.5vw,48px)/1.1 'Manrope',sans-serif; letter-spacing:-1.8px; }
.onboard-hero h1 span { color:#2563eb; }
.onboard-hero p { margin:0 auto; max-width:580px; color:#687b92 !important; font-size:14px; line-height:1.7; }
.onboard-heading { margin:0 0 14px; color:#172b45; font:800 21px 'Manrope',sans-serif; }
.onboard-step { min-height:180px; padding:22px; border-radius:19px; background:#fff; border:1px solid #dce5ef; box-shadow:0 8px 24px rgba(31,57,89,.05); }
.onboard-step-top { display:flex; align-items:center; justify-content:space-between; margin-bottom:22px; color:#2563eb; font-size:11px; font-weight:800; }
.onboard-step-top b { display:grid; place-items:center; width:42px; height:42px; border-radius:13px; background:#edf4ff; font-size:20px; }
.onboard-step strong { display:block; color:#203a59; font-size:14px; margin-bottom:6px; }
.onboard-step p { color:#718198 !important; font-size:11px; line-height:1.6; margin:0; }


.auth-choice-heading { padding:36px 8px 28px; text-align:center; }
.auth-choice-heading h1 { margin:10px 0 7px; color:#14243b !important; font:800 clamp(30px,4vw,43px) 'Manrope',sans-serif; letter-spacing:-1.6px; }
.auth-choice-heading p { color:#687b92 !important; font-size:13px; }
.auth-choice-card { min-height:250px; padding:30px; border-radius:23px; background:#fff; border:1px solid #dce5ef; box-shadow:0 12px 32px rgba(31,57,89,.07); }
.auth-choice-primary { background:linear-gradient(145deg,#edf4ff,#fff); border-color:#cbdcf2; }
.auth-choice-symbol { display:grid; place-items:center; width:52px; height:52px; border-radius:16px; background:#edf4ff; color:#2563eb; font-size:25px; margin-bottom:24px; }
.auth-choice-tag { color:#2563eb; font-size:9px; font-weight:800; letter-spacing:1.5px; }
.auth-choice-card h2 { color:#172b45 !important; font:800 25px 'Manrope',sans-serif; margin:8px 0; }
.auth-choice-card p { max-width:360px; color:#687b92 !important; font-size:12px; line-height:1.7; }
.auth-choice-note { margin:22px 0; text-align:center; color:#718198; font-size:11px; }

@media(max-width:850px) {
  .launch-hero { padding:36px 18px; }
  .home-hero { padding:23px 20px; }
  .home-hero-mark { display:none; }
  .home-stat { flex-direction:column; align-items:flex-start; gap:6px; }
}
"""

FINAL_POLISH_CSS = """
/* Midnight navy + electric blue + aqua: one consistent palette */
.stApp { background:linear-gradient(135deg,#050d1b 0%,#0a1b30 55%,#071426 100%) !important; color:#f4f8ff !important; }
.block-container { max-width:1440px !important; }
h1,h2,h3,h4,h5,p,label,.stMarkdown,[data-testid="stMarkdownContainer"] { color:#eaf2fc !important; }
[data-testid="stCaptionContainer"] { color:#b3c2d5 !important; }
.brand-name,.section-title,.panel-title,.metric-value,.action-title,.result-title,.library-name,.home-section-title,.home-action-row strong,.home-recent-item strong,.home-stat-value,.home-recent-empty strong { color:#f4f8ff !important; }
.brand-sub,.section-description,.panel-copy,.metric-label,.action-copy,.result-meta,.library-meta,.home-action-row p,.home-recent-item small,.home-stat-label,.home-recent-empty p { color:#b3c2d5 !important; }
.launch-hero,.home-hero,.onboard-hero { background:linear-gradient(120deg,#102d50 0%,#164875 55%,#087f91 100%) !important; border:1px solid rgba(95,210,225,.35) !important; box-shadow:0 20px 48px rgba(0,0,0,.24) !important; }
.launch-headline,.home-hero h1,.onboard-hero h1,.onboard-hero h1 span { color:#ffffff !important; }
.launch-description,.home-hero p,.onboard-hero p { color:#d6e7f5 !important; }
.launch-feature,.onboard-step,.auth-choice-card,.home-stat,.home-action-row,.home-recent-panel,.home-recent-empty,div[data-testid="stVerticalBlockBorderWrapper"],.panel,.panel-soft,.metric-card,.action-tile,.result-card,.library-card { background:linear-gradient(145deg,#112943,#0b1d32) !important; border:1px solid rgba(125,190,225,.22) !important; box-shadow:0 10px 28px rgba(0,0,0,.18) !important; }
.launch-feature h3,.onboard-step strong,.auth-choice-card h2 { color:#f4f8ff !important; }
.launch-feature p,.onboard-step p,.auth-choice-card p,.auth-choice-heading p,.auth-choice-note { color:#b3c2d5 !important; }
.auth-choice-heading h1,.onboard-heading { color:#f4f8ff !important; }
.auth-choice-symbol,.home-stat-symbol,.home-action-icon,.home-recent-icon,.onboard-icon { background:rgba(54,201,213,.16) !important; color:#66e1e8 !important; }
.auth-story,.auth-form-panel,.welcome-main,.welcome-side { background:linear-gradient(145deg,#102d4d,#091a2e) !important; border:1px solid rgba(125,190,225,.25) !important; }
.auth-story-title,.welcome-main .welcome-title,.auth-form-panel h1,.welcome-step strong { color:#ffffff !important; }
.auth-story-copy,.welcome-step span,.auth-form-panel p { color:#c0d1e2 !important; }
.auth-choice-primary { background:linear-gradient(145deg,#123b5a,#0c2943) !important; border-color:rgba(83,204,218,.35) !important; }
.stTextInput input,.stTextArea textarea,.stNumberInput input,.stSelectbox div[data-baseweb="select"] > div { background:#07182b !important; color:#f4f8ff !important; border:1px solid rgba(125,190,225,.35) !important; }
.stTextInput label,.stTextArea label,.stSelectbox label { color:#d2e0ed !important; }
.stButton > button { min-height:46px !important; color:#ffffff !important; font-weight:800 !important; background:linear-gradient(110deg,#2869e8,#087f9b) !important; border:1px solid rgba(110,220,235,.45) !important; border-radius:12px !important; box-shadow:0 8px 22px rgba(28,105,207,.25) !important; }
.stButton > button p,.stButton > button span { color:#ffffff !important; }
.stButton > button:hover { background:linear-gradient(110deg,#1f55c8,#066579) !important; border-color:#8ceaf0 !important; transform:translateY(-1px) !important; }
.st-key-landing_try_demo button,.st-key-landing_get_started button,.st-key-auth_signin button,.st-key-auth_signup button,.st-key-auth_choice_back button,.st-key-signup_back button,.st-key-signin_back button,.st-key-signup_back_landing button,.st-key-signin_back_landing button,.st-key-welcome_back button,.st-key-enter_clipquest button,.st-key-dashboard_back_home button,.st-key-exit_restart button,.st-key-signup_submit button,.st-key-signin_submit button { min-height:52px !important; color:#ffffff !important; font-size:15px !important; font-weight:900 !important; background:linear-gradient(110deg,#2869e8,#087f9b) !important; border:1px solid rgba(125,232,239,.7) !important; box-shadow:0 10px 28px rgba(27,111,216,.35) !important; }
.st-key-landing_try_demo button { border-radius:30px !important; font-size:16px !important; background:linear-gradient(110deg,#06a3b5,#2563eb) !important; border-color:rgba(120,236,245,.9) !important; box-shadow:0 12px 32px rgba(6,163,181,.38) !important; }
.st-key-landing_get_started button { border-radius:30px !important; background:rgba(16,42,72,.88) !important; border-color:rgba(125,190,225,.42) !important; box-shadow:none !important; }
.st-key-landing_try_demo button p,.st-key-landing_get_started button p,.st-key-auth_signin button p,.st-key-auth_signup button p,.st-key-enter_clipquest button p { color:#ffffff !important; }
/* Preserve Streamlit's native sidebar open/close behavior, especially on phones. */
section[data-testid="stSidebar"] {
  background:linear-gradient(180deg,#061326 0%,#0b2340 100%) !important;
  border-right:1px solid rgba(110,200,225,.25) !important;
}
section[data-testid="stSidebar"] > div {
  padding:1.2rem .9rem !important;
}
/* Keep Streamlit's native sidebar controls available on desktop and mobile. */
[data-testid="stSidebarCollapsedControl"],
[data-testid="stExpandSidebarButton"],
[data-testid="stSidebarCollapseButton"],
header[data-testid="stHeader"] button[kind="header"],
header[data-testid="stHeader"] button[data-testid="stBaseButton-header"] {
  visibility:visible !important;
  opacity:1 !important;
  pointer-events:auto !important;
  z-index:100001 !important;
}
@media(max-width:850px) {
  .block-container { padding-left:1rem !important; padding-right:1rem !important; }
  section[data-testid="stSidebar"] { max-width:min(85vw, 320px) !important; }
}
section[data-testid="stSidebar"] .stButton > button { width:100% !important; min-height:47px !important; justify-content:flex-start !important; text-align:left !important; color:#eef7ff !important; background:rgba(255,255,255,.07) !important; border:1px solid rgba(135,195,225,.18) !important; box-shadow:none !important; }
section[data-testid="stSidebar"] .stButton > button p { color:#eef7ff !important; }
section[data-testid="stSidebar"] .stButton > button:hover { background:rgba(43,119,174,.35) !important; border-color:#57d3df !important; }
section[data-testid="stSidebar"] [data-testid="stMarkdownContainer"] p { color:#eaf2fc !important; }
.profile-card { background:rgba(255,255,255,.08) !important; border-color:rgba(135,195,225,.2) !important; }
.profile-name { color:#ffffff !important; }
.profile-email,.sidebar-caption { color:#b3c2d5 !important; }
[data-testid="stFileUploaderDropzone"] { background:#102943 !important; border:1.5px dashed #43b9cb !important; }
[data-testid="stFileUploaderDropzone"] button { color:#ffffff !important; background:#185078 !important; }
div[data-testid="stAlert"] { background:#102b43 !important; border:1px solid rgba(102,190,213,.3) !important; color:#eff8ff !important; }
details[data-testid="stExpander"] { background:#0c2138 !important; border:1px solid rgba(118,183,216,.2) !important; }
hr { border-color:rgba(125,190,225,.2) !important; }
"""

QUIZ_INLINE_CSS = """
.cq-quiz-subtitle { color:#6dd9ee; font-size:10px; font-weight:800; letter-spacing:1.6px; text-transform:uppercase; margin:2px 0 12px; }
.cq-quiz-question { color:#f1f5f9; font-size:16px; font-weight:600; line-height:1.5; margin:22px 0 10px; }
.cq-quiz-question-first { margin-top:4px !important; }
div[class*="st-key-cq_opt_unsel_"] .stButton > button {
  width:100% !important; min-height:50px !important; justify-content:flex-start !important; text-align:left !important;
  padding:12px 18px !important; border-radius:10px !important; background:#172235 !important;
  border:1px solid rgba(148,163,184,.24) !important; color:#cbd5e1 !important;
  font-weight:450 !important; font-size:14.5px !important; line-height:1.45 !important;
  box-shadow:none !important; transform:none !important; transition:background .14s ease, border-color .14s ease !important;
}
div[class*="st-key-cq_opt_unsel_"] .stButton > button:hover {
  background:#1f2e47 !important; border-color:rgba(96,165,250,.5) !important; transform:none !important; box-shadow:none !important;
}
div[class*="st-key-cq_opt_sel_"] .stButton > button {
  width:100% !important; min-height:50px !important; justify-content:flex-start !important; text-align:left !important;
  padding:12px 18px !important; border-radius:10px !important; background:#1a3a6e !important;
  border:1px solid #3b82f6 !important; color:#f8fafc !important;
  font-weight:500 !important; font-size:14.5px !important; line-height:1.45 !important;
  box-shadow:0 0 0 1px rgba(59,130,246,.22) !important; transform:none !important;
}
div[class*="st-key-cq_opt_sel_"] .stButton > button:hover {
  background:#1e4380 !important; border-color:#60a5fa !important; transform:none !important;
}
div[class*="st-key-cq_opt_unsel_"] .stButton > button p,
div[class*="st-key-cq_opt_unsel_"] .stButton > button span {
  color:#cbd5e1 !important; font-weight:450 !important; font-size:14.5px !important; text-align:left !important; width:100% !important;
}
div[class*="st-key-cq_opt_sel_"] .stButton > button p,
div[class*="st-key-cq_opt_sel_"] .stButton > button span {
  color:#f8fafc !important; font-weight:500 !important; font-size:14.5px !important; text-align:left !important; width:100% !important;
}
div[class*="st-key-cq_opt_unsel_"] .stButton > button > div,
div[class*="st-key-cq_opt_sel_"] .stButton > button > div,
div[class*="st-key-cq_opt_unsel_"] .stButton > button [data-testid="stMarkdownContainer"],
div[class*="st-key-cq_opt_sel_"] .stButton > button [data-testid="stMarkdownContainer"] {
  justify-content:flex-start !important; text-align:left !important; width:100% !important;
}
.cq-quiz-status-done { color:#22c55e; font-size:15px; font-weight:700; text-align:center; padding-top:10px; }
.cq-quiz-status-pending { color:#93c5fd; font-size:14px; font-weight:600; text-align:center; padding-top:10px; }
div[class*="st-key-cq_submit_test"] .stButton > button {
  min-height:44px !important; border-radius:10px !important; background:#2563eb !important;
  border:1px solid #60a5fa !important; color:#ffffff !important; font-weight:700 !important; font-size:14.5px !important;
  box-shadow:0 6px 18px rgba(37,99,235,.28) !important; transform:none !important;
}
div[class*="st-key-cq_submit_test"] .stButton > button:hover {
  background:#1d4ed8 !important; border-color:#93c5fd !important; transform:none !important;
}
div[class*="st-key-cq_submit_test"] .stButton > button p,
div[class*="st-key-cq_submit_test"] .stButton > button span { color:#ffffff !important; font-weight:700 !important; }
div[class*="st-key-cq_retry_quiz"] .stButton > button {
  min-height:42px !important; border-radius:10px !important; background:rgba(30,58,138,.45) !important;
  border:1px solid rgba(96,165,250,.5) !important; color:#dbeafe !important; font-weight:700 !important; font-size:13.5px !important;
  box-shadow:none !important; transform:none !important;
}
div[class*="st-key-cq_retry_quiz"] .stButton > button:hover {
  background:rgba(37,99,235,.7) !important; border-color:#93c5fd !important; transform:none !important;
}
div[class*="st-key-cq_retry_quiz"] .stButton > button p,
div[class*="st-key-cq_retry_quiz"] .stButton > button span { color:#dbeafe !important; font-weight:700 !important; }
.cq-score-strip {
  display:flex; flex-wrap:wrap; gap:14px; align-items:center; padding:14px 18px; margin-bottom:16px;
  border-radius:12px; background:rgba(15,29,52,.85); border:1px solid rgba(148,163,184,.18);
}
.cq-score-badge { font-size:19px; font-weight:800; color:#f8fafc; }
.cq-score-stat { font-size:13.5px; font-weight:600; padding:4px 10px; border-radius:999px; }
.cq-stat-correct { background:rgba(34,197,94,.14); color:#4ade80; border:1px solid rgba(34,197,94,.35); }
.cq-stat-incorrect { background:rgba(239,68,68,.14); color:#f87171; border:1px solid rgba(239,68,68,.35); }
.cq-stat-unanswered { background:rgba(148,163,184,.14); color:#cbd5e1; border:1px solid rgba(148,163,184,.35); }
.cq-results-title { color:#f1f5f9; font-size:19px; font-weight:700; display:flex; align-items:center; gap:8px; padding-top:5px; }
div[class*="st-key-cq_flt_idle_"] .stButton > button {
  min-height:36px !important; border-radius:999px !important; background:rgba(30,41,59,.85) !important;
  border:1px solid rgba(148,163,184,.25) !important; color:#cbd5e1 !important; font-size:13px !important; font-weight:600 !important;
  box-shadow:none !important; transform:none !important; padding:0 12px !important;
}
div[class*="st-key-cq_flt_idle_"] .stButton > button:hover {
  background:rgba(51,65,85,.92) !important; border-color:rgba(148,163,184,.48) !important; transform:none !important;
}
div[class*="st-key-cq_flt_idle_"] .stButton > button p,
div[class*="st-key-cq_flt_idle_"] .stButton > button span { color:#cbd5e1 !important; font-size:13px !important; font-weight:600 !important; }
div[class*="st-key-cq_flt_active_"] .stButton > button {
  min-height:36px !important; border-radius:999px !important; background:rgba(29,78,216,.32) !important;
  border:1px solid #3b82f6 !important; color:#93c5fd !important; font-size:13px !important; font-weight:700 !important;
  box-shadow:none !important; transform:none !important; padding:0 12px !important;
}
div[class*="st-key-cq_flt_active_"] .stButton > button:hover {
  background:rgba(37,99,235,.40) !important; border-color:#60a5fa !important; transform:none !important;
}
div[class*="st-key-cq_flt_active_"] .stButton > button p,
div[class*="st-key-cq_flt_active_"] .stButton > button span { color:#93c5fd !important; font-size:13px !important; font-weight:700 !important; }
.cq-res-opt {
  border-radius:10px; padding:13px 18px; margin-bottom:8px; font-size:14.5px; line-height:1.45;
  border:1px solid rgba(148,163,184,.18); background:#141e30; color:#cbd5e1;
}
.cq-res-correct { background:rgba(20,83,45,.58) !important; border:1px solid #22c55e !important; color:#86efac !important; }
.cq-res-wrong { background:rgba(127,29,29,.50) !important; border:1px solid #ef4444 !important; color:#fca5a5 !important; }
.cq-res-note { margin-top:6px; font-size:13px; font-weight:600; }
.cq-unanswered-tag {
  display:inline-block; margin-left:10px; padding:2px 9px; border-radius:999px; font-size:11.5px; font-weight:700;
  background:rgba(245,158,11,.16); border:1px solid rgba(245,158,11,.42); color:#fcd34d; vertical-align:middle;
}
.cq-exp-box {
  margin-top:12px; margin-bottom:18px; padding:15px 18px; border-radius:11px;
  background:#151f30; border:1px solid rgba(148,163,184,.18);
}
.cq-exp-title { font-size:13.5px; font-weight:700; color:#f1f5f9; margin-bottom:6px; }
.cq-exp-body { font-size:13.5px; color:#cbd5e1; line-height:1.55; }
"""

_UPLOAD_ICON_ACTIVE = (
    "data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='15' height='15' "
    "viewBox='0 0 24 24' fill='none' stroke='%233b82f6' stroke-width='2' "
    "stroke-linecap='round' stroke-linejoin='round'%3E"
    "%3Cpath d='M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4'/%3E"
    "%3Cpolyline points='17 8 12 3 7 8'/%3E"
    "%3Cline x1='12' y1='3' x2='12' y2='15'/%3E%3C/svg%3E"
)
_UPLOAD_ICON_IDLE = _UPLOAD_ICON_ACTIVE.replace("%233b82f6", "%2394a3b8")

_YOUTUBE_ICON_ACTIVE = (
    "data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='16' height='16' "
    "viewBox='0 0 24 24' fill='none' stroke='%233b82f6' stroke-width='2' "
    "stroke-linecap='round' stroke-linejoin='round'%3E"
    "%3Crect x='2' y='5' width='20' height='14' rx='4'/%3E"
    "%3Cpolygon points='10 9 15 12 10 15 10 9'/%3E%3C/svg%3E"
)
_YOUTUBE_ICON_IDLE = _YOUTUBE_ICON_ACTIVE.replace("%233b82f6", "%2394a3b8")

MEDIA_TABS_CSS = f"""
.st-key-media_glass_tabbar {{
  display:inline-flex !important; flex-direction:row !important; align-items:center !important; gap:4px !important;
  width:fit-content !important; max-width:100% !important; padding:4px !important; margin:0 0 14px 0 !important;
  border-radius:11px !important; background:rgba(16,28,48,.72) !important;
  backdrop-filter:blur(12px) !important; -webkit-backdrop-filter:blur(12px) !important;
  border:1px solid rgba(148,163,184,.16) !important;
  box-shadow:0 6px 20px rgba(0,0,0,.24), inset 0 1px 0 rgba(255,255,255,.04) !important;
}}
.st-key-media_glass_tabbar > div {{ width:auto !important; flex:0 0 auto !important; }}
.st-key-media_glass_tabbar .stElementContainer,
.st-key-media_glass_tabbar .stButton {{ width:auto !important; margin:0 !important; }}
div[class*="st-key-media_tab_"] .stButton > button {{
  min-height:34px !important; height:34px !important; padding:0 14px !important; border-radius:8px !important;
  box-shadow:none !important; transform:none !important; font-size:13px !important; line-height:1 !important;
  white-space:nowrap !important; display:inline-flex !important; align-items:center !important;
  justify-content:center !important; gap:7px !important;
  transition:background .14s ease, color .14s ease, border-color .14s ease !important;
}}
div[class*="st-key-media_tab_"] .stButton > button::before {{
  content:"" !important; display:inline-block !important; width:15px !important; height:15px !important;
  flex:0 0 15px !important; background-repeat:no-repeat !important; background-position:center !important;
  background-size:contain !important;
}}
div[class*="st-key-media_tab_"] .stButton > button > div,
div[class*="st-key-media_tab_"] .stButton > button [data-testid="stMarkdownContainer"] {{
  display:inline-flex !important; align-items:center !important; width:auto !important; margin:0 !important;
}}
div[class*="st-key-media_tab_"] .stButton > button p {{
  margin:0 !important; font-size:13px !important; line-height:1 !important; white-space:nowrap !important;
}}
div[class*="st-key-media_tab_active_"] .stButton > button {{
  background:rgba(7,15,29,.88) !important; border:1px solid rgba(59,130,246,.42) !important;
  color:#3b82f6 !important; font-weight:600 !important;
}}
div[class*="st-key-media_tab_active_"] .stButton > button p,
div[class*="st-key-media_tab_active_"] .stButton > button span {{ color:#3b82f6 !important; font-weight:600 !important; }}
div[class*="st-key-media_tab_active_"] .stButton > button:hover {{
  background:rgba(9,20,38,.96) !important; border-color:rgba(96,165,250,.58) !important; transform:none !important;
}}
div[class*="st-key-media_tab_idle_"] .stButton > button {{
  background:transparent !important; border:1px solid transparent !important;
  color:#94a3b8 !important; font-weight:500 !important;
}}
div[class*="st-key-media_tab_idle_"] .stButton > button p,
div[class*="st-key-media_tab_idle_"] .stButton > button span {{ color:#94a3b8 !important; font-weight:500 !important; }}
div[class*="st-key-media_tab_idle_"] .stButton > button:hover {{
  background:rgba(255,255,255,.05) !important; border-color:transparent !important; transform:none !important;
}}
div[class*="st-key-media_tab_idle_"] .stButton > button:hover p,
div[class*="st-key-media_tab_idle_"] .stButton > button:hover span {{ color:#e2e8f0 !important; }}
.st-key-media_tab_active_upload .stButton > button::before {{ background-image:url("{_UPLOAD_ICON_ACTIVE}") !important; }}
.st-key-media_tab_idle_upload .stButton > button::before {{ background-image:url("{_UPLOAD_ICON_IDLE}") !important; }}
.st-key-media_tab_active_youtube .stButton > button::before {{ background-image:url("{_YOUTUBE_ICON_ACTIVE}") !important; }}
.st-key-media_tab_idle_youtube .stButton > button::before {{ background-image:url("{_YOUTUBE_ICON_IDLE}") !important; }}
"""

AUTH_THREE_CARDS_CSS = """
.st-key-auth_card_guest,
.st-key-auth_card_signin,
.st-key-auth_card_signup {
  height:100% !important; min-height:365px !important; padding:28px 26px 26px !important;
  border-radius:23px !important; display:flex !important; flex-direction:column !important;
  background:linear-gradient(145deg,rgba(16,38,63,.92),rgba(9,24,43,.94)) !important;
  box-shadow:0 16px 40px rgba(0,0,0,.22), inset 0 1px rgba(255,255,255,.04) !important;
  box-sizing:border-box !important;
}
.st-key-auth_card_guest {
  border:1px solid rgba(64,210,224,.58) !important;
  box-shadow:0 0 0 1px rgba(64,210,224,.14), 0 16px 44px rgba(0,0,0,.28), inset 0 1px rgba(100,235,245,.08) !important;
}
.st-key-auth_card_signin,
.st-key-auth_card_signup {
  border:1px solid rgba(131,187,226,.20) !important;
}
.auth-choice-card-body {
  min-height:192px;
}
.auth-choice-card-body .auth-choice-symbol {
  margin-bottom:14px;
}
.auth-choice-card-body h2 {
  color:#f4f8ff !important; font:800 22px/1.22 'Manrope',sans-serif !important; margin:8px 0 10px !important;
}
.auth-choice-card-body p {
  color:#b3c2d5 !important; font-size:13px !important; line-height:1.65 !important; margin:0 !important;
}
.auth-guest-notice {
  margin-top:12px; display:flex; align-items:flex-start; gap:8px;
  color:#9fb3ca; font-size:12px; line-height:1.5;
}
.auth-guest-notice span.auth-info-icon {
  color:#79deef; font-size:13px; line-height:1.35; flex:0 0 auto;
}
.st-key-auth_guest button,
.st-key-auth_card_signin .st-key-auth_signin button,
.st-key-auth_card_signup .st-key-auth_signup button {
  min-height:50px !important; color:#ffffff !important; font-size:15px !important; font-weight:800 !important;
  background:linear-gradient(110deg,#2563eb,#0891b2) !important;
  border:1px solid rgba(125,232,239,.65) !important; border-radius:12px !important;
  box-shadow:0 10px 26px rgba(27,111,216,.32) !important;
}
.st-key-auth_guest button p,
.st-key-auth_guest button span,
.st-key-auth_card_signin .st-key-auth_signin button p,
.st-key-auth_card_signup .st-key-auth_signup button p {
  color:#ffffff !important;
}
@media(max-width:900px) {
  [data-testid="stHorizontalBlock"]:has(.st-key-auth_card_guest) {
    flex-direction:column !important;
  }
  [data-testid="stHorizontalBlock"]:has(.st-key-auth_card_guest) > [data-testid="stColumn"] {
    width:100% !important; flex:1 1 100% !important; min-width:100% !important;
  }
  .st-key-auth_card_guest,
  .st-key-auth_card_signin,
  .st-key-auth_card_signup {
    min-height:auto !important; margin-bottom:14px !important;
  }
  .auth-choice-card-body { min-height:auto !important; margin-bottom:14px !important; }
}
"""

st.markdown(f"<style>{APP_CSS}{PREMIUM_CSS}{REDESIGN_CSS}{DARK_THEME_CSS}{FINAL_POLISH_CSS}{QUIZ_INLINE_CSS}{MEDIA_TABS_CSS}{AUTH_THREE_CARDS_CSS}</style>", unsafe_allow_html=True)


# =========================================================
# BRAND AND FOOTER
# =========================================================

def show_brand():
    render_html("""
    <div class="brand-lockup">
      <div class="brand-symbol">▶</div>
      <div><div class="brand-name">ClipQuest</div><div class="brand-sub">Your media, understood</div></div>
    </div>
    """)


def show_footer():
    render_html("""
    <div class="site-footer">
      <div class="footer-grid">
        <div><div class="footer-head">🎬 ClipQuest</div><div class="footer-text">Turn long videos and audio recordings into searchable chapters. Find the exact moment that answers your question.</div></div>
        <div><div class="footer-head">EXPLORE</div><div class="footer-text">Upload media, transcribe speech, create chapters, search by meaning, and generate summaries, notes, flashcards and quizzes.</div></div>
        <div><div class="footer-head">LOCAL WORKSPACE</div><div class="footer-text">Your media and database records remain in your project folders. Google sign-in and direct media-link downloading are not configured in this version.</div></div>
      </div>
      <div class="footer-bottom">© 2026 ClipQuest · Every video has the answer.</div>
    </div>
    """)


def page_top(label):
    render_html(f'<div class="page-topline"><div class="breadcrumb">CLIPQUEST <span style="color:#4c8cbb;">/</span> {html.escape(label.upper())}</div><div class="breadcrumb">MEDIA INTELLIGENCE WORKSPACE</div></div>')


# =========================================================
# MEDIA LIBRARY AND STATS
# =========================================================

def load_saved_media():
    library = []
    for item in get_media_list():
        library.append({
            "id": item["id"],
            "name": item["name"],
            "path": item["file_path"],
            "language": item.get("language") or "Unknown",
            "chapters": safe_json_list(item.get("chapters")),
        })
    return library


def compute_stats(library):
    videos = sum(1 for item in library if Path(item["path"]).suffix.lower() in VIDEO_EXTENSIONS)
    chapter_count = sum(len(item.get("chapters", [])) for item in library)
    return {
        "total": len(library),
        "videos": videos,
        "audio": len(library) - videos,
        "chapters": chapter_count,
        "duration": "—",
    }


def refresh_library():
    st.session_state.library = load_saved_media()
    st.session_state.stats = compute_stats(st.session_state.library)


def load_full_media(media_id):
    item = get_media_by_id(media_id)
    if not item:
        return None
    item["segments_list"] = safe_json_list(item.get("segments"))
    item["chapters_list"] = safe_json_list(item.get("chapters"))
    item["transcript_text"] = item.get("transcript") or ""
    return item


if not st.session_state.library:
    refresh_library()
elif not st.session_state.stats:
    st.session_state.stats = compute_stats(st.session_state.library)


# =========================================================
# LANDING PAGE — PRODUCT INTRODUCTION
# =========================================================

# Keep a safe dashboard-page value available during Streamlit reruns.
page = st.session_state.get("dashboard_page", "Home")

if st.session_state.page == "landing":
    show_brand()

    render_html("""
    <section class="launch-hero">
      <div class="launch-eyebrow"><span class="launch-dot"></span> YOUR PERSONAL MEDIA WORKSPACE</div>
      <div class="launch-headline">Find the <span>important moment.</span><br>Skip the hours of searching.</div>
      <p class="launch-description">ClipQuest turns long video and audio recordings into organized chapters, searchable ideas and useful study material — all in one workspace.</p>
      <div class="launch-benefits">
        <span>✓ Timestamped chapters</span><span>✓ Meaning-based search</span><span>✓ Study tools</span>
      </div>
    </section>
    """)

    c1, c2, c3 = st.columns(3, gap="large")
    feature_cards = [
        ("01", "Organize recordings", "Upload video or audio and turn the transcript into clear chapters.", "📁"),
        ("02", "Find exact moments", "Search a question or topic and jump to the matching timestamp.", "⌕"),
        ("03", "Learn from content", "Create summaries, notes, flashcards and quizzes from your media.", "✦"),
    ]
    for col, (number, title, description, symbol) in zip((c1, c2, c3), feature_cards):
        with col:
            render_html(f'<div class="launch-feature"><div class="launch-feature-top"><span>{number}</span><b>{symbol}</b></div><h3>{title}</h3><p>{description}</p></div>')

    st.write("")
    action_col, _, _ = st.columns(3, gap="large")
    with action_col:
        st.button("Get Started  →", key="landing_get_started", use_container_width=True, on_click=go_to, args=("auth_choice",))

    show_footer()


# =========================================================
# AUTH CHOICE — THREE CLEAR ENTRY PATHS
# =========================================================

elif st.session_state.page == "auth_choice":
    show_brand()
    st.button("←  Back to landing", key="auth_choice_back", on_click=go_to, args=("landing",))
    render_html("""
    <section class="auth-choice-heading">
      <div class="home-kicker">CONTINUE TO CLIPQUEST</div>
      <h1>Your workspace starts here.</h1>
      <p>Choose how you want to use ClipQuest.</p>
    </section>
    """)
    guest_col, sign_col, create_col = st.columns(3, gap="medium")
    with guest_col:
        with st.container(key="auth_card_guest"):
            render_html(
                '<div class="auth-choice-card-body">'
                '<div class="auth-choice-symbol">⚡</div>'
                '<div class="auth-choice-tag">JUST WANT TO EXPLORE?</div>'
                '<h2>Explore without an account</h2>'
                '<p>Try ClipQuest features immediately without signing in or creating an account.</p>'
                '</div>'
            )
            st.button("Continue as Guest  →", key="auth_guest", use_container_width=True, on_click=start_demo)
            render_html(
                '<div class="auth-guest-notice">'
                '<span class="auth-info-icon">ⓘ</span>'
                "<span>Guest activity is temporary. Your data won't be saved permanently.</span>"
                '</div>'
            )
    with sign_col:
        with st.container(key="auth_card_signin"):
            render_html(
                '<div class="auth-choice-card-body">'
                '<div class="auth-choice-symbol">↗</div>'
                '<div class="auth-choice-tag">ALREADY HAVE AN ACCOUNT?</div>'
                '<h2>Welcome back.</h2>'
                '<p>Continue exploring your saved media, chapters and study material.</p>'
                '</div>'
            )
            st.button("Sign In  →", key="auth_signin", use_container_width=True, on_click=go_to, args=("signin",))
    with create_col:
        with st.container(key="auth_card_signup"):
            render_html(
                '<div class="auth-choice-card-body">'
                '<div class="auth-choice-symbol">✦</div>'
                '<div class="auth-choice-tag">NEW TO CLIPQUEST?</div>'
                '<h2>Create your space.</h2>'
                '<p>Set up your demo profile and start building your searchable media library.</p>'
                '</div>'
            )
            st.button("Create an Account  →", key="auth_signup", use_container_width=True, on_click=go_to, args=("signup",))
    render_html('<div class="auth-choice-note">Your demo account is temporary and stays active only for the current Streamlit session. Google OAuth is not configured in this build.</div>')
    show_footer()


# =========================================================
# SIGN UP
# =========================================================

elif st.session_state.page == "signup":
    show_brand()
    st.button("←  Back", key="signup_back", on_click=go_to, args=("auth_choice",))
    st.button("⌂  Back to Landing", key="signup_back_landing", on_click=go_to, args=("landing",))
    story_col, form_col = st.columns([1.05, .95], gap="large")
    with story_col:
        render_html("""<div class="auth-story"><div><div class="auth-story-kicker">START YOUR WORKSPACE</div><div class="auth-story-title">Make every recording easier to revisit.</div><div class="auth-story-copy">Create your local demo profile and bring your learning workspace together.</div></div><div class="auth-story-points"><div class="auth-story-point"><b>✦</b> Your searchable media library</div><div class="auth-story-point"><b>◷</b> Chapters with timestamps</div><div class="auth-story-point"><b>▤</b> Study material when you need it</div></div></div>""")
    with form_col:
        with st.container(border=True):
            render_html('<div class="auth-top-art">✦</div><div class="center-copy"><h1>Create your account</h1><p>Set up your ClipQuest workspace.</p></div>')
            name = st.text_input("Full Name", key="signup_name", placeholder="Enter your name")
            email = st.text_input("Email Address", key="signup_email", placeholder="you@example.com")
            password = st.text_input("Password", type="password", key="signup_password", placeholder="At least 6 characters")
            confirm_password = st.text_input("Confirm Password", type="password", key="signup_confirm_password", placeholder="Enter password again")
            if st.button("Create Account  →", key="signup_submit", use_container_width=True):
                if not name.strip() or not email.strip() or not password:
                    st.error("Please fill in all fields.")
                elif not re.match(r"^[^@\s]+@[^@\s]+\.[^@\s]+$", email.strip()):
                    st.error("Please enter a valid email address.")
                elif len(password) < 6:
                    st.error("Password must contain at least 6 characters.")
                elif password != confirm_password:
                    st.error("Passwords do not match.")
                else:
                    st.session_state.demo_name = name.strip()
                    st.session_state.demo_email = email.strip().lower()
                    st.session_state.demo_password = ""
                    st.session_state.logged_in = True
                    save_demo_session(
                        name=name.strip(),
                        email=email.strip().lower(),
                        password=password,
                        logged_in=True,
                        dashboard_page="Home",
                    )
                    go_to("welcome")
                    st.rerun()
            render_html('<div class="auth-note">Demo account details are held only for the current Streamlit session.</div>')
    show_footer()

# =========================================================
# SIGN IN
# =========================================================

elif st.session_state.page == "signin":
    show_brand()
    st.button("←  Back", key="signin_back", on_click=go_to, args=("auth_choice",))
    st.button("⌂  Back to Landing", key="signin_back_landing", on_click=go_to, args=("landing",))
    story_col, form_col = st.columns([1.05, .95], gap="large")
    with story_col:
        render_html("""<div class="auth-story"><div><div class="auth-story-kicker">WELCOME BACK</div><div class="auth-story-title">Pick up right where your ideas left off.</div><div class="auth-story-copy">Return to your recordings, revisit important moments and continue building your study materials.</div></div><div class="auth-story-points"><div class="auth-story-point"><b>⌕</b> Search across your recordings</div><div class="auth-story-point"><b>▶</b> Jump to matching moments</div><div class="auth-story-point"><b>✎</b> Continue your study tools</div></div></div>""")
    with form_col:
        with st.container(border=True):
            render_html('<div class="auth-top-art">↗</div><div class="center-copy"><h1>Good to see you</h1><p>Sign in to continue to your workspace.</p></div>')
            email = st.text_input("Email Address", key="signin_email", placeholder="you@example.com")
            password = st.text_input("Password", type="password", key="signin_password", placeholder="Enter your password")
            if st.button("Sign In  →", key="signin_submit", use_container_width=True):
                if not email.strip() or not password:
                    st.error("Please enter your email and password.")
                else:
                    matched = verify_demo_credentials(email, password)
                    if matched:
                        st.session_state.demo_name = matched.get("name") or ""
                        st.session_state.demo_email = matched.get("email") or ""
                        st.session_state.demo_password = ""
                        st.session_state.logged_in = True
                        set_demo_session_logged_in(True, "Home", is_demo=False)
                        open_dashboard("Home")
                        st.rerun()
                    else:
                        st.error("Account not found. Create an account first, then sign in.")
            render_html('<div class="auth-note">This version uses temporary demo authentication.</div>')
    show_footer()

# =========================================================
# WELCOME PAGE — ONBOARDING
# =========================================================

elif st.session_state.page == "welcome":
    show_brand()
    st.button("←  Back", key="welcome_back", on_click=go_to, args=("auth_choice",))
    first_name = (st.session_state.demo_name.split() or ["there"])[0]
    safe_first_name = html.escape(first_name)

    render_html(f"""
    <section class="onboard-hero">
      <div class="onboard-icon">✦</div>
      <div class="home-kicker">YOUR WORKSPACE IS READY</div>
      <h1>Welcome to ClipQuest,<br><span>{safe_first_name}.</span></h1>
      <p>Everything you need to revisit, understand and learn from your recordings starts here.</p>
    </section>
    """)

    render_html('<div class="onboard-heading">Your first three steps</div>')
    step_columns = st.columns(3, gap="large")
    onboarding_steps = [
        ("01", "Upload a recording", "Choose a video or audio file from your device.", "📤"),
        ("02", "Explore key moments", "Review chapters and search for the ideas you need.", "⌕"),
        ("03", "Create study material", "Generate summaries, notes, flashcards and quizzes.", "✦"),
    ]
    for col, (number, title, description, symbol) in zip(step_columns, onboarding_steps):
        with col:
            render_html(f'<div class="onboard-step"><div class="onboard-step-top"><span>{number}</span><b>{symbol}</b></div><strong>{title}</strong><p>{description}</p></div>')

    st.write("")
    _, middle, _ = st.columns([1, 1.2, 1])
    with middle:
        st.button("Open My Workspace  →", key="enter_clipquest", use_container_width=True, on_click=open_dashboard, args=("Home",))
    show_footer()


# =========================================================
# GOODBYE PAGE
# =========================================================

elif st.session_state.page == "goodbye":
    show_brand()
    render_html("""
    <div class="welcome-banner" style="margin-top:25px;padding:65px 20px;">
      <div class="welcome-star">↗</div>
      <div class="welcome-title">Until next time.</div>
      <div class="welcome-sub">Thanks for exploring with ClipQuest. Your saved media and database records remain in your project.</div>
    </div>
    """)
    _, middle, _ = st.columns([1.2, 1, 1.2])
    with middle:
        st.button("Back to Start  →", key="exit_restart", use_container_width=True, on_click=go_to, args=("landing",))
    show_footer()


# =========================================================
# MAIN DASHBOARD
# =========================================================

elif st.session_state.page == "dashboard":

    if not st.session_state.logged_in:
        go_to("landing")
        st.rerun()

    current_page = st.session_state.get("dashboard_page", "Home")
    menu_items = [
        ("🏠", "Home"),
        ("📤", "Add Media"),
        ("⌕", "Deep Search"),
        ("▤", "Video Library"),
        ("✎", "Study Tools"),
        ("⚙", "Settings"),
    ]

    with st.sidebar:
        show_brand()
        user_name = st.session_state.demo_name or "ClipQuest User"
        user_email = st.session_state.demo_email or "-"
        render_html(f"""
        <div class="profile-card">
          <div class="avatar">{html.escape(user_name[:1].upper())}</div>
          <div style="min-width:0;"><div class="profile-name">{html.escape(user_name)}</div><div class="profile-email">{html.escape(user_email)}</div></div>
        </div>
        <div class="sidebar-caption">WORKSPACE MENU</div>
        """)
        for icon, section in menu_items:
            key = "sidebar_" + section.replace(" ", "_")
            if section == current_page:
                render_html(f'<style>.st-key-{key} button{{background:linear-gradient(110deg,rgba(48,111,231,.8),rgba(7,137,160,.55))!important;border-color:rgba(94,208,238,.42)!important;color:white!important;}}</style>')
            st.button(
                f"{icon}   {section}",
                key=key,
                use_container_width=True,
                on_click=open_dashboard,
                args=(section,),
            )
        st.divider()
        st.button("↪  Logout", key="dashboard_logout", use_container_width=True, on_click=logout)
        st.button("⏻  Exit", key="sidebar_exit", use_container_width=True, on_click=exit_app)

    page = current_page
    if page != "Home":
        st.button("←  Back to Home", key="dashboard_back_home", on_click=open_dashboard, args=("Home",))
    page_top(page)

    # -----------------------------------------------------
    # HOME — OVERVIEW DASHBOARD
    # -----------------------------------------------------

    if page == "Home":
        stats = st.session_state.stats

        render_html(f"""
        <section class="home-hero">
          <div>
            <div class="home-kicker">CLIPQUEST WORKSPACE</div>
            <h1>Welcome back, {html.escape((st.session_state.demo_name or 'there').split()[0])}.</h1>
            <p>Your recordings, key moments and learning materials — together in one place.</p>
          </div>
          <div class="home-hero-mark"><span>▶</span><small>MEDIA<br>WORKSPACE</small></div>
        </section>
        """)

        stat_data = [
            ("{0}".format(stats["total"]), "TOTAL MEDIA", "▤"),
            ("{0}".format(stats["videos"]), "VIDEOS", "▶"),
            ("{0}".format(stats["audio"]), "AUDIO FILES", "♫"),
            ("{0}".format(stats["chapters"]), "CHAPTERS", "⌑"),
        ]
        stat_cols = st.columns(4, gap="small")
        for col, (value, label, symbol) in zip(stat_cols, stat_data):
            with col:
                render_html(f'<div class="home-stat"><div class="home-stat-symbol">{symbol}</div><div class="home-stat-value">{value}</div><div class="home-stat-label">{label}</div></div>')

        st.write("")
        left, right = st.columns([1.55, 1], gap="large")
        with left:
            mini_label("YOUR WORKSPACE")
            render_html('<div class="home-section-title">What would you like to do?</div>')
            action_data = [
                ("📤", "Add Media", "Import and process a new video or audio recording.", "Add Media"),
                ("⌕", "Deep Search", "Ask a question and find matching moments.", "Deep Search"),
                ("▤", "Video Library", "Browse your saved recordings and chapters.", "Video Library"),
                ("✦", "Study Tools", "Create summaries, notes, flashcards and quizzes.", "Study Tools"),
            ]
            for icon, title, description, target in action_data:
                action_col, button_col = st.columns([4, 1.2], gap="small")
                with action_col:
                    render_html(f'<div class="home-action-row"><div class="home-action-icon">{icon}</div><div><strong>{title}</strong><p>{description}</p></div></div>')
                with button_col:
                    st.button("Open  →", key=f"home_action_{target.replace(' ', '_')}", use_container_width=True, on_click=open_dashboard, args=(target,))

        with right:
            mini_label("RECENTLY ADDED")
            if not st.session_state.library:
                render_html('<div class="home-recent-empty"><div class="home-empty-icon">▤</div><strong>Your library is empty</strong><p>Add your first recording to start building your searchable workspace.</p></div>')
                st.button("＋ Add your first media", key="home_add_media", use_container_width=True, on_click=open_dashboard, args=("Add Media",))
            else:
                render_html('<div class="home-recent-panel">')
                for item in st.session_state.library[:6]:
                    suffix = Path(item["path"]).suffix.lower()
                    icon = "🎬" if suffix in VIDEO_EXTENSIONS else "🎧"
                    render_html(f'<div class="home-recent-item"><span class="home-recent-icon">{icon}</span><div><strong>{html.escape(item["name"])}</strong><small>{html.escape(item["language"])} · {len(item["chapters"])} chapters</small></div></div>')
                render_html('</div>')
                st.button("View full library  →", key="home_view_library", use_container_width=True, on_click=open_dashboard, args=("Video Library",))

    # -----------------------------------------------------
    # ADD MEDIA — UPLOAD WORKSPACE
    # -----------------------------------------------------

    elif page == "Add Media":
        def _set_media_source_tab(tab_name):
            st.session_state.media_source_tab = tab_name

        section_heading("MEDIA INGESTION", "Bring your media <span style='color:#64d9ed'>into focus.</span>", "Upload a supported recording. ClipQuest will transcribe speech, identify chapters and prepare it for semantic search.", "＋")
        left, right = st.columns([1.35, .75], gap="large")
        with left:
            active_tab = st.session_state.media_source_tab
            with st.container(key="media_glass_tabbar", horizontal=True, width="content", gap="small"):
                upload_tab_key = "media_tab_active_upload" if active_tab == "upload" else "media_tab_idle_upload"
                youtube_tab_key = "media_tab_active_youtube" if active_tab == "youtube" else "media_tab_idle_youtube"
                st.button(
                    "Upload a recording",
                    key=upload_tab_key,
                    on_click=_set_media_source_tab,
                    args=("upload",),
                )
                st.button(
                    "YouTube URL",
                    key=youtube_tab_key,
                    on_click=_set_media_source_tab,
                    args=("youtube",),
                )

            with st.container(border=True):
                if active_tab == "upload":
                    mini_label("01 / SELECT YOUR FILE")
                    render_html('<div class="panel-title">Upload a recording</div><div class="panel-copy">Choose a video or audio file from your device. Your original file is saved in the project uploads folder.</div>')
                    uploaded_file = st.file_uploader(
                        "Choose a video or audio file",
                        type=["mp4", "mov", "mkv", "webm", "mpeg", "mp3", "wav", "m4a", "aac", "flac", "ogg"],
                        key="media_uploader",
                    )
                    st.caption("MP4 · MOV · MKV · WEBM · MPEG · MP3 · WAV · M4A · AAC · FLAC · OGG")
                    language_choice = st.selectbox(
                        "Spoken language",
                        ["Auto-detect", "English", "Kannada", "Hindi", "Telugu", "Tamil", "Other"],
                        key="media_language",
                    )
                    language_codes = {"English": "en", "Kannada": "kn", "Hindi": "hi", "Telugu": "te", "Tamil": "ta"}
                    language = language_codes.get(language_choice)
                    if st.button("Upload and Process  →", key="process_media", use_container_width=True, disabled=uploaded_file is None):
                        saved_path = None
                        saved_to_database = False
                        try:
                            with st.spinner("Saving your file..."):
                                saved_path = save_uploaded_file(uploaded_file)
                            with st.spinner("Transcribing speech. The first run may take longer..."):
                                result = transcribe_media(saved_path, language=language)
                            segments = result.get("segments", [])
                            chapters = create_chapters(segments)
                            save_media(
                                name=uploaded_file.name,
                                file_path=str(saved_path),
                                language=result.get("language", "Unknown"),
                                transcript=result.get("text", ""),
                                chapters=chapters,
                                segments=segments,
                            )
                            saved_to_database = True
                            refresh_library()
                            st.session_state.search_indexes.clear()
                            st.session_state.last_upload_result = {
                                "name": uploaded_file.name,
                                "path": str(saved_path),
                                "language": result.get("language", "Unknown"),
                                "language_probability": result.get("language_probability"),
                                "language_auto_detected": bool(result.get("language_auto_detected")),
                                "low_confidence": bool(result.get("low_confidence")),
                                "model": result.get("model"),
                                "processing_time": result.get("processing_time"),
                                "transcript": result.get("text", ""),
                                "chapters": chapters,
                            }
                            st.success("Processing complete!")
                        except Exception as error:
                            st.error(f"Processing failed: {error}")
                            st.caption("Check the terminal for details and try a short supported file.")
                            if saved_path is not None and not saved_to_database:
                                try:
                                    Path(saved_path).unlink(missing_ok=True)
                                except OSError:
                                    pass
                    upload_info = st.session_state.last_upload_result
                    if upload_info:
                        a, b, c, d = st.columns(4)
                        a.metric("Language", upload_info["language"])
                        prob = upload_info.get("language_probability")
                        b.metric(
                            "Confidence",
                            f"{prob * 100:.1f}%" if isinstance(prob, (int, float)) else "—",
                        )
                        c.metric("Transcript chars", len(upload_info["transcript"]))
                        d.metric("Chapters", len(upload_info["chapters"]))
                        meta_parts = []
                        if upload_info.get("model"):
                            meta_parts.append(f"Model: {upload_info['model']}")
                        if isinstance(upload_info.get("processing_time"), (int, float)):
                            meta_parts.append(f"Processing time: {upload_info['processing_time']:.1f} s")
                        meta_parts.append(
                            "Auto-detected" if upload_info.get("language_auto_detected") else "Selected manually"
                        )
                        st.caption(" · ".join(meta_parts))
                        if upload_info.get("low_confidence"):
                            st.warning(
                                "Low language-detection confidence (< 80%). Auto-detect may choose the wrong "
                                "language for Indian scripts. Select the spoken language explicitly and re-process "
                                "for accurate native-script transcription."
                            )
                        st.subheader("Transcript")
                        st.write(upload_info["transcript"] or "No speech detected.")
                        st.subheader("Automatic chapters")
                        if upload_info["chapters"]:
                            for chapter in upload_info["chapters"]:
                                st.markdown(f"**{format_timestamp(chapter['start'])} — {chapter.get('title', 'Chapter')}**")
                                st.write(chapter.get("text", ""))
                        else:
                            st.info("No chapters were created for this media.")
                else:
                    mini_label("OPTIONAL / MEDIA LINK")
                    st.markdown("**Download and process a media URL**")

                    media_url = st.text_input(
                        "Media URL",
                        placeholder="Paste a supported public video or audio URL",
                        key="media_url",
                    )

                    url_language_choice = st.selectbox(
                        "Spoken language",
                        ["Auto-detect", "English", "Kannada", "Hindi", "Telugu", "Tamil", "Other"],
                        key="url_media_language",
                    )

                    language_codes = {
                        "English": "en",
                        "Kannada": "kn",
                        "Hindi": "hi",
                        "Telugu": "te",
                        "Tamil": "ta",
                    }
                    url_language = language_codes.get(url_language_choice)

                    if st.button(
                        "Download and Process  →",
                        key="process_media_url",
                        use_container_width=True,
                    ):
                        downloaded_path = None
                        saved_to_database = False

                        try:
                            if not validate_media_url(media_url):
                                st.error("Please enter a valid HTTP or HTTPS URL.")
                            else:
                                with st.spinner("Downloading media..."):
                                    downloaded_path = download_media_from_url(media_url)

                                with st.spinner("Transcribing speech..."):
                                    result = transcribe_media(
                                        downloaded_path,
                                        language=url_language,
                                    )

                                segments = result.get("segments", [])
                                chapters = create_chapters(segments)

                                save_media(
                                    name=downloaded_path.name,
                                    file_path=str(downloaded_path),
                                    language=result.get("language", "Unknown"),
                                    transcript=result.get("text", ""),
                                    chapters=chapters,
                                    segments=segments,
                                )

                                saved_to_database = True
                                refresh_library()
                                st.session_state.search_indexes.clear()
                                st.session_state.last_url_result = {
                                    "name": downloaded_path.name,
                                    "path": str(downloaded_path),
                                    "language": result.get("language", "Unknown"),
                                    "language_probability": result.get("language_probability"),
                                    "language_auto_detected": bool(result.get("language_auto_detected")),
                                    "low_confidence": bool(result.get("low_confidence")),
                                    "model": result.get("model"),
                                    "processing_time": result.get("processing_time"),
                                    "transcript": result.get("text", ""),
                                    "chapters": chapters,
                                }
                                st.success("URL media processed successfully!")

                        except Exception as error:
                            st.error(f"URL processing failed: {error}")

                            if downloaded_path is not None and not saved_to_database:
                                downloaded_path.unlink(missing_ok=True)

                    url_info = st.session_state.last_url_result
                    if url_info:
                        a, b, c, d = st.columns(4)
                        a.metric("Language", url_info["language"])
                        url_prob = url_info.get("language_probability")
                        b.metric(
                            "Confidence",
                            f"{url_prob * 100:.1f}%" if isinstance(url_prob, (int, float)) else "—",
                        )
                        c.metric("Transcript chars", len(url_info["transcript"]))
                        d.metric("Chapters", len(url_info["chapters"]))
                        url_meta_parts = []
                        if url_info.get("model"):
                            url_meta_parts.append(f"Model: {url_info['model']}")
                        if isinstance(url_info.get("processing_time"), (int, float)):
                            url_meta_parts.append(f"Processing time: {url_info['processing_time']:.1f} s")
                        url_meta_parts.append(
                            "Auto-detected" if url_info.get("language_auto_detected") else "Selected manually"
                        )
                        st.caption(" · ".join(url_meta_parts))
                        if url_info.get("low_confidence"):
                            st.warning(
                                "Low language-detection confidence (< 80%). Auto-detect may choose the wrong "
                                "language for Indian scripts. Select the spoken language explicitly and re-process "
                                "for accurate native-script transcription."
                            )
                        st.subheader("Transcript")
                        st.write(url_info["transcript"] or "No speech detected.")
        with right:
            render_html("""
            <div class="panel" style="margin-bottom:16px;">
              <div class="panel-kicker">WHAT HAPPENS NEXT</div>
              <div class="panel-title">Your media workflow</div>
              <div class="panel-soft" style="margin-top:14px;"><b style="color:#69d9ed;">01</b><div class="panel-title" style="font-size:14px;">Save media</div><div class="panel-copy">Keep the original file in your project.</div></div>
              <div class="panel-soft" style="margin-top:10px;"><b style="color:#69d9ed;">02</b><div class="panel-title" style="font-size:14px;">Transcribe speech</div><div class="panel-copy">Convert spoken content into searchable text.</div></div>
              <div class="panel-soft" style="margin-top:10px;"><b style="color:#69d9ed;">03</b><div class="panel-title" style="font-size:14px;">Create chapters</div><div class="panel-copy">Organize the recording into meaningful sections.</div></div>
            </div>
            <div class="panel">
              <div class="panel-kicker">SUPPORTED INPUT</div><div class="panel-title">Video + audio</div>
              <div class="panel-copy">The upload flow supports common video and audio formats. Processing time depends on file length and your computer.</div>
            </div>
            """)

    # -----------------------------------------------------
    # DEEP SEARCH — QUERY + MATCH CARDS
    # -----------------------------------------------------

    elif page == "Deep Search":
        section_heading("DISCOVER BY MEANING", "Find the moment <span style='color:#64d9ed'>that matters.</span>", "Search across your saved media using a question, phrase or topic. Results include timestamps so you can jump straight to the relevant section.", "⌕")
        with st.container(border=True):
            mini_label("ASK YOUR MEDIA")
            query_col, button_col = st.columns([5, 1])
            with query_col:
                query = st.text_input("Ask a question", placeholder="e.g. What are the stages of the writing process?", key="deep_search_query", label_visibility="collapsed")
            with button_col:
                search_clicked = st.button("Search  ↗", key="deep_search_button", use_container_width=True)
            render_html('<div class="panel-copy">Tip: ask a complete question or search for a specific concept discussed in your recording.</div>')

        if search_clicked:
            st.session_state.segment_view = None
            st.session_state.search_results = []
            if not query.strip():
                st.session_state.search_status = "empty_query"
            elif not st.session_state.library:
                st.session_state.search_status = "empty_library"
            else:
                all_results = []
                indexes = st.session_state.search_indexes
                with st.spinner("Searching your library..."):
                    for item in st.session_state.library:
                        media_id = item["id"]
                        if media_id not in indexes:
                            full_item = load_full_media(media_id)
                            if not full_item:
                                continue
                            segments = full_item["segments_list"] or full_item["chapters_list"]
                            if not segments and full_item["transcript_text"].strip():
                                segments = [{"start": 0, "end": 0, "text": full_item["transcript_text"]}]
                            if not segments:
                                continue
                            indexes[media_id] = build_search_index(segments)
                        results = search_segments(query, indexes[media_id], top_k=5)
                        for result in results:
                            all_results.append((item, result))

                all_results.sort(key=lambda pair: pair[1].get("score", 0), reverse=True)
                relevant = []
                for item, result in all_results:
                    semantic = result.get("semantic_score", 0)
                    score = result.get("score", 0)
                    if semantic >= 0.82 and score >= 0.73:
                        relevant.append({
                            "name": item["name"], "path": item["path"],
                            "language": item["language"], "start": result.get("start", 0),
                            "text": result.get("text", ""), "score": score, "semantic": semantic,
                        })
                st.session_state.search_results = relevant[:10]
                st.session_state.search_status = "ok" if relevant else "none"

        status = st.session_state.search_status
        if status == "empty_query":
            st.warning("Enter a question or search phrase first.")
        elif status == "empty_library":
            st.info("Your library is empty. Process a media file first.")
        elif status == "none":
            st.warning("No sufficiently relevant passages found. This topic may not be covered in the uploaded media.")
        elif status == "ok":
            st.write("")
            mini_label(f"{len(st.session_state.search_results)} RELEVANT PASSAGES")
            st.markdown("**Search results**")
        for index, result in enumerate(st.session_state.search_results):
            suffix = Path(result["path"]).suffix.lower()
            media_icon = "🎬" if suffix in VIDEO_EXTENSIONS else "🎧"
            with st.container(border=True):
                top_a, top_b = st.columns([4, 1])
                with top_a:
                    render_html(f'<div class="result-type">{media_icon} {"VIDEO" if suffix in VIDEO_EXTENSIONS else "AUDIO"} MATCH</div><div class="result-title">{html.escape(result["name"])}</div><div class="result-meta">Language: {html.escape(str(result["language"]))}</div>')
                with top_b:
                    render_html(f'<div style="text-align:right;padding-top:8px;"><div class="result-time">{format_timestamp(result["start"])}</div><div class="result-meta">TIMESTAMP</div></div>')
                render_html(f'<div class="result-body">{html.escape(result["text"])}</div><span class="score-pill">Match {result["score"]:.2f}</span><span class="score-pill">Semantic {result["semantic"]:.2f}</span>')
                if st.button("Open this moment  →", key=f"view_segment_{index}"):
                    st.session_state.segment_view = index
                if st.session_state.segment_view == index:
                    media_path = Path(result["path"])
                    if not media_path.exists():
                        st.warning("The saved media file could not be found.")
                    elif media_path.suffix.lower() in VIDEO_EXTENSIONS:
                        st.video(str(media_path), start_time=int(result["start"]))
                    else:
                        st.audio(str(media_path), start_time=int(result["start"]))

    # -----------------------------------------------------
    # VIDEO LIBRARY — GRID OF MEDIA CARDS
    # -----------------------------------------------------

    elif page == "Video Library":
        section_heading("YOUR COLLECTION", "A library built around <span style='color:#64d9ed'>your learning.</span>", "Browse your saved recordings, inspect transcripts and chapters, or remove a media record from the library.", "▤")
        if not st.session_state.library:
            render_html('<div class="empty-state"><div class="empty-icon">▤</div><div class="empty-title">Nothing in your library yet</div><div class="empty-copy">Add your first video or audio recording to see it here.</div></div>')
            st.button("＋  Add your first media", key="library_empty_add", on_click=open_dashboard, args=("Add Media",))
        else:
            count_col, search_col = st.columns([1, 2])
            with count_col:
                render_html(f'<div class="panel-soft"><div class="panel-kicker">COLLECTION SIZE</div><div class="metric-value">{len(st.session_state.library)}</div><div class="metric-label">Saved media items</div></div>')
            with search_col:
                library_filter = st.text_input("Filter library", placeholder="Search by file name...", key="library_filter")
            filtered_items = [
                item for item in st.session_state.library
                if library_filter.strip().lower() in item["name"].lower()
            ]
            st.write("")
            if not filtered_items:
                st.info("No media items match that name.")
            for start in range(0, len(filtered_items), 2):
                cols = st.columns(2, gap="medium")
                for col, item in zip(cols, filtered_items[start:start + 2]):
                    with col:
                        suffix = Path(item["path"]).suffix.lower()
                        icon = "🎬" if suffix in VIDEO_EXTENSIONS else "🎧"
                        render_html(f'<div class="library-card"><div class="library-icon">{icon}</div><div class="library-name">{html.escape(item["name"])}</div><div class="library-meta">{html.escape(item["language"])} &nbsp;·&nbsp; {len(item["chapters"])} chapters</div></div>')
                        with st.expander("Explore media details"):
                            st.caption(f"Saved path: {item['path']}")
                            st.markdown(f"**Chapters:** {len(item['chapters'])}")
                            if item["chapters"]:
                                for chapter in item["chapters"][:8]:
                                    st.markdown(f"- **{format_timestamp(chapter.get('start', 0))}** — {chapter.get('title', 'Chapter')}")
                            if st.button("Load transcript", key=f"transcript_{item['id']}", use_container_width=True):
                                full_item = load_full_media(item["id"])
                                transcript = full_item["transcript_text"] if full_item else ""
                                if transcript.strip():
                                    st.text_area("Transcript", transcript, height=220, key=f"transcript_text_{item['id']}")
                                else:
                                    st.info("No transcript is available for this media.")
                            if st.button("Delete media record", key=f"delete_{item['id']}", use_container_width=True):
                                try:
                                    existing = get_media_by_id(item["id"])
                                    if existing:
                                        delete_media(item["id"])
                                        st.session_state.search_indexes.pop(item["id"], None)
                                        st.session_state.search_results = []
                                        refresh_library()
                                        st.success("Media record removed. The original uploaded file has been kept.")
                                        st.rerun()
                                    else:
                                        st.warning("Media record was not found.")
                                except Exception as error:
                                    st.error(f"Could not delete media: {error}")

    # -----------------------------------------------------
    # STUDY TOOLS — SELECTOR + OUTPUT WORKSPACE
    # -----------------------------------------------------

    elif page == "Study Tools":
        section_heading("LEARNING STUDIO", "Turn information into <span style='color:#64d9ed'>understanding.</span>", "Choose a recording and create learning material from its transcript. Your generated output appears below the controls.", "✎")
        if not st.session_state.library:
            render_html('<div class="empty-state"><div class="empty-icon">✦</div><div class="empty-title">Your learning studio is waiting</div><div class="empty-copy">Process a video or audio file first. Its transcript will become the source for your study tools.</div></div>')
            st.button("＋  Add media", key="study_empty_add", on_click=open_dashboard, args=("Add Media",))
        else:
            left, right = st.columns([1, 1], gap="large")
            options = {f"{item['name']} (ID: {item['id']})": item for item in st.session_state.library}
            with left:
                with st.container(border=True):
                    mini_label("01 / SOURCE")
                    selected_label = st.selectbox("Choose a media file", list(options.keys()), key="study_media_choice")
                    selected_item = options[selected_label]
                    mini_label("02 / LEARNING FORMAT")
                    tool_choice = st.selectbox("Choose a tool", ["Summary", "Notes", "Flashcards", "Quiz"], key="study_tool_choice")
                    descriptions = {
                        "Summary": "A concise overview of the main ideas.",
                        "Notes": "Organized points for revision.",
                        "Flashcards": "Question-and-answer cards for recall.",
                        "Quiz": "Questions to test your understanding.",
                    }
                    render_html(f'<div class="panel-soft" style="margin-top:12px;"><div class="panel-kicker">SELECTED FORMAT</div><div class="panel-title">{tool_choice}</div><div class="panel-copy">{descriptions[tool_choice]}</div></div>')
                    if st.button("Generate learning material  →", key="study_generate", use_container_width=True):
                        full_item = load_full_media(selected_item["id"])
                        transcript = full_item["transcript_text"] if full_item else ""
                        if not transcript.strip():
                            st.warning("No transcript is available for this media.")
                        else:
                            with st.spinner(f"Generating {tool_choice.lower()}..."):
                                if tool_choice == "Summary":
                                    output = generate_summary(transcript)
                                elif tool_choice == "Notes":
                                    output = generate_notes(transcript)
                                elif tool_choice == "Flashcards":
                                    output = generate_flashcards(transcript)
                                else:
                                    output = generate_quiz(transcript)
                                    st.session_state.quiz_answers = {}
                                    st.session_state.quiz_submitted = False
                                    st.session_state.quiz_filter = "All"
                            st.session_state.generated_output = {
                                "media_id": selected_item["id"], "tool": tool_choice, "output": output,
                            }
            with right:
                render_html("""
                <div class="panel" style="height:100%;">
                  <div class="panel-kicker">STUDY WORKFLOW</div>
                  <div class="panel-title">Learn actively, not passively.</div>
                  <div class="panel-copy">Use a generated summary to review the big picture, notes to revise key details, flashcards to practice recall and quizzes to check understanding.</div>
                  <div class="panel-soft" style="margin-top:18px;"><div style="color:#68d9ed;font-size:12px;font-weight:800;">✦ TIP</div><div class="panel-copy" style="margin-top:6px;">Choose a clear recording with a useful transcript for better study results.</div></div>
                </div>
                """)
            generated = st.session_state.generated_output
            if generated and generated["media_id"] == selected_item["id"] and generated["tool"] == tool_choice:
                st.write("")
                with st.container(border=True):
                    mini_label("GENERATED OUTPUT")
                    st.markdown(f"### {tool_choice}")
                    output = generated["output"]
                    if tool_choice == "Summary":
                        st.write(output if output else "No summary could be generated.")
                    elif tool_choice == "Notes":
                        if not output:
                            st.info("No notes could be generated.")
                        elif isinstance(output, (list, tuple)):
                            for note in output:
                                st.markdown(f"- {note}")
                        else:
                            st.write(output)
                    elif tool_choice == "Flashcards":
                        if not output:
                            st.info("Not enough text to create flashcards.")
                        else:
                            for number, card in enumerate(output, start=1):
                                with st.expander(f"Card {number}: {card.get('question', 'Question')}"):
                                    st.write(card.get("answer", ""))
                    else:
                        if not output:
                            st.info(
                                "This transcript is too short to generate four distinct options per question. "
                                "Please select a longer recording with more varied content."
                            )
                        else:
                            quiz_media_id = selected_item["id"]
                            total_q = len(output)
                            quiz_answers = st.session_state.quiz_answers

                            if not st.session_state.quiz_submitted:
                                render_html(
                                    f'<div class="cq-quiz-subtitle">'
                                    f'INLINE QUIZ · {total_q} QUESTIONS · CHOOSE ONE OPTION PER QUESTION</div>'
                                )

                                def _pick_quiz_option(question_idx, chosen_letter):
                                    if st.session_state.quiz_answers.get(question_idx) == chosen_letter:
                                        st.session_state.quiz_answers.pop(question_idx, None)
                                    else:
                                        st.session_state.quiz_answers[question_idx] = chosen_letter

                                for q_idx, question in enumerate(output):
                                    selected_letter = quiz_answers.get(q_idx)
                                    first_cls = " cq-quiz-question-first" if q_idx == 0 else ""
                                    render_html(
                                        f'<div class="cq-quiz-question{first_cls}">'
                                        f'{q_idx + 1}. {html.escape(question.get("question", ""))}'
                                        f'</div>'
                                    )
                                    options = question.get("options", {})
                                    for letter in ("A", "B", "C", "D"):
                                        if letter not in options:
                                            continue
                                        is_selected = selected_letter == letter
                                        key_prefix = "cq_opt_sel_" if is_selected else "cq_opt_unsel_"
                                        st.button(
                                            f"{letter}. {options[letter]}",
                                            key=f"{key_prefix}{quiz_media_id}_{q_idx}_{letter}",
                                            use_container_width=True,
                                            on_click=_pick_quiz_option,
                                            args=(q_idx, letter),
                                        )

                                answered_count = len(quiz_answers)
                                unanswered_count = total_q - answered_count
                                st.write("")
                                with st.container(border=True):
                                    left_c, mid_c, right_c = st.columns([1.2, 2.2, 1.0])
                                    with left_c:
                                        render_html(
                                            f'<div style="color:#94a3b8;font-size:13px;padding-top:11px;">'
                                            f'{answered_count}/{total_q} answered</div>'
                                        )
                                    with mid_c:
                                        if unanswered_count == 0:
                                            render_html('<div class="cq-quiz-status-done">Done!</div>')
                                        else:
                                            render_html(
                                                f'<div class="cq-quiz-status-pending">'
                                                f'{unanswered_count} unanswered · You can submit anytime</div>'
                                            )
                                    with right_c:
                                        if st.button("Submit Test", key="cq_submit_test", use_container_width=True):
                                            st.session_state.quiz_submitted = True
                                            st.session_state.quiz_filter = "All"
                                            st.rerun()
                            else:
                                correct_indices = []
                                incorrect_indices = []
                                unanswered_indices = []
                                for q_idx, question in enumerate(output):
                                    user_ans = quiz_answers.get(q_idx)
                                    correct_ans = question.get("correct")
                                    if user_ans is None:
                                        unanswered_indices.append(q_idx)
                                    elif user_ans == correct_ans:
                                        correct_indices.append(q_idx)
                                    else:
                                        incorrect_indices.append(q_idx)

                                score = len(correct_indices)
                                pct = round((score / total_q) * 100)
                                s_col, r_col = st.columns([4.2, 1.0])
                                with s_col:
                                    render_html(
                                        f'<div class="cq-score-strip">'
                                        f'<span class="cq-score-badge">Score: {score}/{total_q} ({pct}%)</span>'
                                        f'<span class="cq-score-stat cq-stat-correct">✓ {len(correct_indices)} Correct</span>'
                                        f'<span class="cq-score-stat cq-stat-incorrect">✕ {len(incorrect_indices)} Incorrect</span>'
                                        f'<span class="cq-score-stat cq-stat-unanswered">− {len(unanswered_indices)} Unanswered</span>'
                                        f'</div>'
                                    )
                                with r_col:
                                    if st.button("↻ Retry Quiz", key="cq_retry_quiz", use_container_width=True):
                                        st.session_state.quiz_answers = {}
                                        st.session_state.quiz_submitted = False
                                        st.session_state.quiz_filter = "All"
                                        st.rerun()

                                title_c, fa_c, fc_c, fi_c, fu_c = st.columns(
                                    [1.8, 0.9, 1.05, 1.15, 1.25], gap="small"
                                )
                                with title_c:
                                    render_html('<div class="cq-results-title">📋 My Test</div>')
                                filter_defs = [
                                    (fa_c, "All", f"All ({total_q})"),
                                    (fc_c, "Correct", f"Correct ({len(correct_indices)})"),
                                    (fi_c, "Incorrect", f"Incorrect ({len(incorrect_indices)})"),
                                    (fu_c, "Unanswered", f"Unanswered ({len(unanswered_indices)})"),
                                ]
                                for col, fname, flabel in filter_defs:
                                    with col:
                                        fprefix = "cq_flt_active_" if st.session_state.quiz_filter == fname else "cq_flt_idle_"
                                        if st.button(flabel, key=f"{fprefix}{fname}", use_container_width=True):
                                            st.session_state.quiz_filter = fname
                                            st.rerun()

                                active_filter = st.session_state.quiz_filter
                                if active_filter == "Correct":
                                    visible = [(i, output[i]) for i in correct_indices]
                                elif active_filter == "Incorrect":
                                    visible = [(i, output[i]) for i in incorrect_indices]
                                elif active_filter == "Unanswered":
                                    visible = [(i, output[i]) for i in unanswered_indices]
                                else:
                                    visible = list(enumerate(output))

                                if not visible:
                                    st.info(f"No questions in the **{active_filter}** category.")
                                else:
                                    for pos, (q_idx, question) in enumerate(visible):
                                        user_ans = quiz_answers.get(q_idx)
                                        correct_ans = question.get("correct")
                                        unanswered_tag = (
                                            '<span class="cq-unanswered-tag">Not answered</span>'
                                            if user_ans is None
                                            else ""
                                        )
                                        first_cls = " cq-quiz-question-first" if pos == 0 else ""
                                        render_html(
                                            f'<div class="cq-quiz-question{first_cls}">'
                                            f'{q_idx + 1}. {html.escape(question.get("question", ""))}{unanswered_tag}'
                                            f'</div>'
                                        )
                                        options = question.get("options", {})
                                        for letter in ("A", "B", "C", "D"):
                                            if letter not in options:
                                                continue
                                            opt_text = html.escape(options[letter])
                                            if letter == correct_ans:
                                                note = (
                                                    "✓ Correct answer (Your answer)"
                                                    if user_ans == letter
                                                    else "✓ Correct answer"
                                                )
                                                render_html(
                                                    f'<div class="cq-res-opt cq-res-correct">'
                                                    f'<div>{letter}. {opt_text}</div>'
                                                    f'<div class="cq-res-note">{note}</div></div>'
                                                )
                                            elif letter == user_ans and user_ans != correct_ans:
                                                render_html(
                                                    f'<div class="cq-res-opt cq-res-wrong">'
                                                    f'<div>{letter}. {opt_text}</div>'
                                                    f'<div class="cq-res-note">✕ Your answer</div></div>'
                                                )
                                            else:
                                                render_html(f'<div class="cq-res-opt">{letter}. {opt_text}</div>')

    # -----------------------------------------------------
    # SETTINGS — ORGANIZED SETTINGS PANELS
    # -----------------------------------------------------

    elif page == "Settings":
        section_heading("WORKSPACE PREFERENCES", "Your ClipQuest <span style='color:#64d9ed'>workspace.</span>", "Review where your media is stored and manage the current demo account.", "⚙")
        left, right = st.columns([1, 1], gap="large")
        with left:
            with st.container(border=True):
                mini_label("STORAGE")
                st.markdown("**Local project storage**")
                render_html('<div class="panel-copy">Your uploaded media files are saved inside the project’s <b style="color:#d9efff;">data/uploads</b> folder.</div>')
                st.code("data/uploads", language="text")
                st.markdown("**Media database**")
                render_html('<div class="panel-copy">Media details, transcripts, chapters and segments are stored in the local SQLite database.</div>')
                st.code("data/clipquest.db", language="text")
                st.caption("Deleting a library record does not automatically delete the original uploaded file.")
        with right:
            with st.container(border=True):
                mini_label("ACCOUNT")
                render_html(f'<div class="profile-card"><div class="avatar">{html.escape((st.session_state.demo_name or "C")[:1].upper())}</div><div><div class="profile-name">{html.escape(st.session_state.demo_name or "ClipQuest User")}</div><div class="profile-email">{html.escape(st.session_state.demo_email or "-")}</div></div></div>')
                st.markdown("**Authentication status**")
                st.caption("This version uses temporary demo authentication. Accounts do not persist after the Streamlit session ends.")
                st.button("Logout from ClipQuest", key="settings_logout", use_container_width=True, on_click=logout)
        with st.container(border=True):
            mini_label("CURRENT BUILD")
            st.markdown("**ClipQuest · Local development version**")
            st.caption("Google OAuth sign-in and direct downloading from media URLs are not configured. The media URL field currently validates URL format only.")

    # Dashboard footer and exit action
    st.write("")
    exit_col, _ = st.columns([1, 4])
    with exit_col:
        st.button("⏻  Exit ClipQuest", key="dashboard_exit", use_container_width=True, on_click=exit_app)
    show_footer()

