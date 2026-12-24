import html
import streamlit as st

from sample_data import SAMPLE_MEDIA, SAMPLE_SEARCH_RESULTS

st.set_page_config(
    page_title="ClipQuest | Mobile UI Preview",
    page_icon="▶",
    layout="centered",
    initial_sidebar_state="collapsed",
)

# =========================================================
# SESSION STATE (IN-MEMORY ONLY — NO DATABASE / NO AUTH)
# =========================================================

DEFAULTS = {
    "screen": "landing",  # landing | auth_choice | signin | signup | dashboard
    "tab": "Home",        # Home | Add Media | Your Media | Transcript | Deep Search | Study Tools | Settings | About
    "nav_history": [],
    "menu_open": False,
    "media_source_tab": "upload",
    "selected_media_id": 1,
    "transcript_view": "transcript",
    "mock_upload_done": False,
    "mock_url_done": False,
    "search_query": "",
    "study_media_id": 1,
    "study_tool": "Quiz",
    "study_generated": False,
    "quiz_answers": {},
    "quiz_submitted": False,
    "quiz_filter": "All",
    "user_name": "Demo",
}

for k, v in DEFAULTS.items():
    if k not in st.session_state:
        st.session_state[k] = v


def _record_current():
    """Push current (screen, tab) onto nav_history if different from top."""
    entry = (st.session_state.screen, st.session_state.tab)
    hist = st.session_state.nav_history
    if not hist or hist[-1] != entry:
        hist.append(entry)
        if len(hist) > 20:
            del hist[0]


def go_screen(name):
    st.session_state.menu_open = False
    if st.session_state.screen != name:
        _record_current()
    st.session_state.screen = name


def go_tab(name, record=True):
    st.session_state.menu_open = False
    if record and (st.session_state.screen != "dashboard" or st.session_state.tab != name):
        _record_current()
    st.session_state.screen = "dashboard"
    st.session_state.tab = name


def go_logo():
    """Return to Home when in dashboard, or landing on pre-auth pages."""
    st.session_state.menu_open = False
    if st.session_state.screen == "dashboard":
        go_tab("Home")
    else:
        st.session_state.nav_history = []
        st.session_state.screen = "landing"


def go_back(default_screen="dashboard", default_tab="Home"):
    """Pop previous location from nav_history; fallback safely to Home."""
    st.session_state.menu_open = False
    hist = st.session_state.nav_history
    cur = (st.session_state.screen, st.session_state.tab)
    while hist:
        prev_screen, prev_tab = hist.pop()
        if (prev_screen, prev_tab) != cur:
            st.session_state.screen = prev_screen
            st.session_state.tab = prev_tab
            return
    st.session_state.screen = default_screen
    st.session_state.tab = default_tab


def toggle_menu():
    st.session_state.menu_open = not st.session_state.menu_open


def close_menu():
    st.session_state.menu_open = False


def open_media_detail(media_id, subview="transcript"):
    st.session_state.menu_open = False
    _record_current()
    st.session_state.selected_media_id = media_id
    st.session_state.transcript_view = subview
    st.session_state.screen = "dashboard"
    st.session_state.tab = "Transcript"


def get_media(media_id):
    return next((m for m in SAMPLE_MEDIA if m["id"] == media_id), SAMPLE_MEDIA[0])


def render_html(markup):
    cleaned = "\n".join(line.strip() for line in markup.splitlines() if line.strip())
    st.markdown(cleaned, unsafe_allow_html=True)


# =========================================================
# MOBILE-FIRST CLIPQUEST DESIGN SYSTEM
# =========================================================

UPLOAD_ICON_ACTIVE = (
    "data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='14' height='14' "
    "viewBox='0 0 24 24' fill='none' stroke='%233b82f6' stroke-width='2' "
    "stroke-linecap='round' stroke-linejoin='round'%3E"
    "%3Cpath d='M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4'/%3E"
    "%3Cpolyline points='17 8 12 3 7 8'/%3E"
    "%3Cline x1='12' y1='3' x2='12' y2='15'/%3E%3C/svg%3E"
)
UPLOAD_ICON_IDLE = UPLOAD_ICON_ACTIVE.replace("%233b82f6", "%2394a3b8")

YOUTUBE_ICON_ACTIVE = (
    "data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='15' height='15' "
    "viewBox='0 0 24 24' fill='none' stroke='%233b82f6' stroke-width='2' "
    "stroke-linecap='round' stroke-linejoin='round'%3E"
    "%3Crect x='2' y='5' width='20' height='14' rx='4'/%3E"
    "%3Cpolygon points='10 9 15 12 10 15 10 9'/%3E%3C/svg%3E"
)
YOUTUBE_ICON_IDLE = YOUTUBE_ICON_ACTIVE.replace("%233b82f6", "%2394a3b8")

def _nav_icon(path_svg, color_hex):
    c = color_hex.replace("#", "%23")
    return (
        "data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='20' height='20' "
        f"viewBox='0 0 24 24' fill='none' stroke='{c}' stroke-width='2.1' "
        f"stroke-linecap='round' stroke-linejoin='round'%3E{path_svg}%3C/svg%3E"
    )

NAV_ICON_PATHS = {
    "Home": "%3Cpath d='M3 10.5L12 3l9 7.5'/%3E%3Cpath d='M5 9.5V20h14V9.5'/%3E",
    "Add_Media": "%3Crect x='3' y='3' width='18' height='18' rx='5'/%3E%3Cline x1='12' y1='8' x2='12' y2='16'/%3E%3Cline x1='8' y1='12' x2='16' y2='12'/%3E",
    "Your_Media": "%3Crect x='3' y='4' width='18' height='16' rx='3'/%3E%3Cline x1='7' y1='9' x2='17' y2='9'/%3E%3Cline x1='7' y1='13' x2='13' y2='13'/%3E",
    "Deep_Search": "%3Ccircle cx='11' cy='11' r='7'/%3E%3Cline x1='20' y1='20' x2='16.2' y2='16.2'/%3E",
    "Study_Tools": "%3Cpath d='M12 3l1.9 5.1L19 10l-5.1 1.9L12 17l-1.9-5.1L5 10l5.1-1.9z'/%3E",
}
NAV_ICON_CSS = "\n".join(
    f"div.st-key-mnav_active_{k} button::before {{ background-image: url(\"{_nav_icon(svg, '#a5f3fc')}\") !important; filter: drop-shadow(0 0 6px rgba(103, 232, 249, 0.55)) !important; }}\n"
    f"div.st-key-mnav_idle_{k} button::before {{ background-image: url(\"{_nav_icon(svg, '#dcecff')}\") !important; }}"
    for k, svg in NAV_ICON_PATHS.items()
)

MOBILE_CSS = f"""
<style>
@import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700&family=Manrope:wght@600;700;800&display=swap');

html, body, .stApp {{
  background: radial-gradient(circle at 80% 5%, rgba(28, 125, 210, .18), transparent 40%),
              radial-gradient(circle at 12% 18%, rgba(20, 148, 178, .12), transparent 36%),
              linear-gradient(160deg, #050d1a 0%, #09172b 50%, #06101f 100%) !important;
  color: #edf4fc !important;
  font-family: 'DM Sans', system-ui, -apple-system, sans-serif !important;
}}

header[data-testid="stHeader"] {{ background: transparent !important; height: 0 !important; }}
section[data-testid="stSidebar"] {{ display: none !important; }}

/* Keep desktop browser looking like a crisp mobile viewport (360–430px) */
.block-container {{
  max-width: 430px !important;
  padding: 0.9rem 0.95rem 6.6rem !important;
  margin: 0 auto !important;
}}

@media (max-width: 460px) {{
  .block-container {{
    max-width: 100% !important;
    padding: 0.7rem 0.8rem 6.8rem !important;
  }}
}}

/* Preview pill */
.m-preview-pill {{
  display: inline-flex; align-items: center; gap: 6px;
  font-size: 9.5px; font-weight: 800; letter-spacing: 1.2px; text-transform: uppercase;
  color: #79e0f0; padding: 4px 10px; border-radius: 999px;
  background: rgba(54, 201, 213, .10); border: 1px solid rgba(54, 201, 213, .28);
  margin-bottom: 10px;
}}

/* Brand lockup */
.m-brand-row {{
  display: flex; align-items: center; justify-content: space-between;
  padding: 4px 2px 12px;
  border-bottom: 1px solid rgba(131, 187, 226, .13);
  margin-bottom: 14px;
}}
.m-brand {{ display: flex; align-items: center; gap: 10px; }}
.m-brand-icon {{
  width: 36px; height: 36px; border-radius: 11px; display: grid; place-items: center;
  background: linear-gradient(135deg, #2563eb, #0891b2); color: #fff; font-size: 14px;
  box-shadow: 0 6px 18px rgba(37, 99, 235, .32);
}}
.m-brand-name {{ font: 800 17px 'Manrope', sans-serif; color: #f5f9ff; line-height: 1.05; }}
.m-brand-sub {{ font-size: 10px; color: #8da7c2; letter-spacing: 0.3px; }}
.m-page-chip {{
  font-size: 10px; font-weight: 700; letter-spacing: 1px; text-transform: uppercase;
  color: #7ce2ef; background: rgba(15, 36, 62, .85);
  border: 1px solid rgba(100, 217, 237, .24); border-radius: 999px; padding: 4px 9px;
}}

/* Typography & cards */
.m-eyebrow {{
  display: inline-flex; align-items: center; gap: 6px;
  font-size: 10px; font-weight: 800; letter-spacing: 1.5px; text-transform: uppercase;
  color: #65d7ee; margin-bottom: 7px;
}}
.m-dot {{ width: 6px; height: 6px; border-radius: 50%; background: #53d7ec; box-shadow: 0 0 10px #53d7ec; }}
.m-h1 {{
  font: 800 28px/1.15 'Manrope', sans-serif; letter-spacing: -0.9px;
  color: #f6fbff; margin: 0 0 10px;
}}
.m-h1 span {{ color: #62d8f0; }}
.m-h2 {{
  font: 800 22px/1.2 'Manrope', sans-serif; letter-spacing: -0.6px;
  color: #f4f8ff; margin: 0 0 6px;
}}
.m-h2 span {{ color: #64d9ed; }}
.m-lead {{ font-size: 13.5px; line-height: 1.6; color: #a8bbd1; margin: 0 0 14px; }}
.m-mini {{
  font-size: 9.5px; font-weight: 800; letter-spacing: 1.4px; text-transform: uppercase;
  color: #6dd9ee; margin: 4px 0 8px;
}}

.m-benefits {{
  display: flex; flex-wrap: wrap; gap: 7px; margin: 10px 0 16px;
}}
.m-benefits span {{
  font-size: 11px; color: #cfe6f7; padding: 4px 9px; border-radius: 999px;
  background: rgba(15, 38, 66, .75); border: 1px solid rgba(100, 195, 230, .2);
}}

.m-card {{
  background: linear-gradient(145deg, rgba(16, 38, 63, .90), rgba(8, 22, 41, .94));
  border: 1px solid rgba(131, 187, 226, .18);
  border-radius: 18px; padding: 15px 16px; margin-bottom: 11px;
  box-shadow: 0 12px 28px rgba(0, 0, 0, .2);
}}
.m-card-accent {{
  border-color: rgba(64, 210, 224, .58) !important;
  box-shadow: 0 0 0 1px rgba(64, 210, 224, .14), 0 12px 32px rgba(0, 0, 0, .26) !important;
}}
.m-card-top {{
  display: flex; align-items: center; justify-content: space-between;
  font-size: 10px; font-weight: 800; letter-spacing: 1.2px; color: #64d9ed; margin-bottom: 8px;
}}
.m-symbol {{
  width: 34px; height: 34px; border-radius: 11px; display: grid; place-items: center;
  background: rgba(54, 201, 213, .16); color: #6be2f2; font-size: 15px;
}}
.m-card h3 {{ font: 800 16px/1.25 'Manrope', sans-serif; color: #f4f8ff; margin: 0 0 4px; }}
.m-card p {{ font-size: 12.5px; line-height: 1.55; color: #a7bcd2; margin: 0; }}

/* 2x2 KPI grid */
.m-kpi-grid {{
  display: grid; grid-template-columns: 1fr 1fr; gap: 10px; margin: 10px 0 14px;
}}
.m-kpi {{
  background: linear-gradient(145deg, rgba(16, 40, 68, .92), rgba(9, 24, 44, .94));
  border: 1px solid rgba(131, 187, 226, .18); border-radius: 16px; padding: 13px 14px;
}}
.m-kpi-label {{ font-size: 9.5px; font-weight: 800; letter-spacing: 1.2px; color: #79d8ec; }}
.m-kpi-val {{ font: 800 24px/1.15 'Manrope', sans-serif; color: #f6fbff; margin-top: 4px; }}

/* Action rows & recent items */
.m-row {{
  display: flex; align-items: center; gap: 11px;
  background: rgba(13, 31, 55, .82); border: 1px solid rgba(131, 187, 226, .16);
  border-radius: 14px; padding: 11px 12px; margin-bottom: 8px;
}}
.m-row-icon {{
  width: 36px; height: 36px; border-radius: 11px; flex: 0 0 36px; display: grid; place-items: center;
  background: rgba(54, 201, 213, .16); color: #71e0f0; font-size: 16px;
}}
.m-row strong {{ display: block; color: #f4f8ff; font-size: 13.5px; font-weight: 700; }}
.m-row small {{ display: block; color: #9cb2c9; font-size: 11.5px; line-height: 1.4; }}

/* Auth notice */
.m-guest-note {{
  margin-top: 9px; font-size: 11.5px; color: #9fb3ca; line-height: 1.45;
  display: flex; gap: 6px; align-items: flex-start;
}}
.m-guest-note b {{ color: #79deef; }}

/* Streamlit buttons defaults */
.stButton > button {{
  min-height: 44px !important; border-radius: 12px !important;
  background: linear-gradient(110deg, #2563eb, #0891b2) !important;
  border: 1px solid rgba(125, 232, 239, .55) !important;
  color: #ffffff !important; font-weight: 700 !important; font-size: 13.5px !important;
  box-shadow: 0 6px 18px rgba(27, 111, 216, .25) !important;
}}
.stButton > button p, .stButton > button span {{ color: #ffffff !important; }}

/* Compact back / ghost buttons */
div[class*="st-key-m_back_"] .stButton > button {{
  min-height: 36px !important; background: rgba(15, 34, 58, .85) !important;
  border: 1px solid rgba(128, 185, 225, .24) !important; box-shadow: none !important;
  font-size: 12.5px !important; font-weight: 600 !important;
}}

/* Clean top header (Hamburger on left + Logo right next to it, no center pill) */
.st-key-m_header_row {{
  display: flex !important; flex-direction: row !important; align-items: center !important;
  justify-content: flex-start !important; gap: 12px !important;
  width: 100% !important;
  padding: 2px 0 11px !important; margin-bottom: 12px !important;
  border-bottom: 1px solid rgba(131, 187, 226, .14) !important;
}}
.st-key-m_header_row > div {{ width: auto !important; flex: 0 0 auto !important; }}
.st-key-m_header_row .stButton {{ margin: 0 !important; width: auto !important; }}

/* Borderless, background-free clickable ClipQuest branding */
.st-key-m_logo_btn,
.st-key-m_logo_btn div,
.st-key-m_logo_btn button,
.st-key-m_logo_btn button[data-testid="stBaseButton-secondary"],
.st-key-m_logo_btn button:hover,
.st-key-m_logo_btn button:focus,
.st-key-m_logo_btn button:active {{
  background: transparent !important;
  background-color: transparent !important;
  background-image: none !important;
  border: none !important;
  outline: none !important;
  box-shadow: none !important;
  transform: none !important;
}}
.st-key-m_logo_btn button,
.st-key-m_logo_btn button[data-testid="stBaseButton-secondary"] {{
  min-height: 36px !important; height: 36px !important;
  padding: 0 4px 0 0 !important;
  display: inline-flex !important; flex-direction: row !important;
  align-items: center !important; justify-content: flex-start !important; gap: 9px !important;
  cursor: pointer !important;
}}
.st-key-m_logo_btn button::before {{
  content: "▶" !important; display: inline-flex !important;
  align-items: center !important; justify-content: center !important;
  width: 32px !important; height: 32px !important; border-radius: 10px !important;
  background: linear-gradient(135deg, #2563eb, #0891b2) !important;
  color: #ffffff !important; font-size: 12px !important; line-height: 1 !important;
  box-shadow: 0 4px 14px rgba(37, 99, 235, .34) !important;
  flex: 0 0 32px !important;
}}
.st-key-m_logo_btn button p,
.st-key-m_logo_btn button span {{
  color: #f5f9ff !important; font: 800 17px 'Manrope', sans-serif !important;
  margin: 0 !important; letter-spacing: -0.3px !important; line-height: 1 !important;
}}

/* Simple aligned right-side hamburger button */
.st-key-m_menu_toggle button,
.st-key-m_menu_toggle button[data-testid="stBaseButton-secondary"],
.st-key-m_menu_toggle button:hover,
.st-key-m_menu_toggle button:focus {{
  min-height: 38px !important; height: 38px !important; width: 40px !important; min-width: 40px !important;
  padding: 0 !important; border-radius: 10px !important; box-shadow: none !important;
  background: rgba(12, 31, 56, .78) !important;
  background-color: rgba(12, 31, 56, .78) !important;
  background-image: none !important;
  border: 1px solid rgba(100, 217, 237, .28) !important;
  transform: none !important;
}}
.st-key-m_menu_toggle button p,
.st-key-m_menu_toggle button span {{
  color: #7ee3f5 !important; font-size: 18px !important; font-weight: 600 !important;
  line-height: 1 !important; margin: 0 !important;
}}
.st-key-m_menu_toggle button:hover {{
  background: rgba(54, 201, 213, .16) !important;
  border-color: rgba(100, 217, 237, .55) !important;
}}

/* Full-screen dark backdrop behind left-side overlay drawer */
.st-key-m_drawer_backdrop {{
  position: fixed !important;
  inset: 0 !important;
  width: 100vw !important; height: 100dvh !important;
  margin: 0 !important; padding: 0 !important;
  z-index: 10000 !important;
}}
.st-key-m_drawer_backdrop .stButton,
.st-key-m_drawer_backdrop .stButton > button,
.st-key-m_drawer_backdrop .stButton > button:hover,
.st-key-m_drawer_backdrop .stButton > button:focus {{
  position: fixed !important; inset: 0 !important;
  width: 100vw !important; height: 100dvh !important; min-height: 100dvh !important;
  margin: 0 !important; padding: 0 !important; border-radius: 0 !important;
  background: rgba(3, 8, 18, 0.72) !important;
  background-image: none !important;
  backdrop-filter: blur(4px) !important; -webkit-backdrop-filter: blur(4px) !important;
  border: none !important; box-shadow: none !important; transform: none !important;
  cursor: pointer !important;
}}

/* Fixed left-side overlay drawer */
@keyframes mDrawerSlideIn {{
  from {{ transform: translateX(-100%); opacity: 0.92; }}
  to {{ transform: translateX(0); opacity: 1; }}
}}
.st-key-m_drawer {{
  position: fixed !important;
  top: 0 !important;
  bottom: 0 !important;
  left: max(0px, calc(50% - 215px)) !important;
  width: min(292px, 82vw) !important;
  height: 100dvh !important;
  overflow-y: auto !important;
  z-index: 10001 !important;
  margin: 0 !important;
  padding: 16px 14px 24px !important;
  background: linear-gradient(180deg, #061326 0%, #0b2340 100%) !important;
  border-right: 1px solid rgba(100, 217, 237, .28) !important;
  border-top: none !important; border-left: none !important; border-bottom: none !important;
  border-radius: 0 20px 20px 0 !important;
  box-shadow: 18px 0 48px rgba(0, 0, 0, .58) !important;
  animation: mDrawerSlideIn 0.2s ease-out !important;
}}
.st-key-m_drawer_head {{
  display: flex !important; flex-direction: row !important; align-items: center !important;
  justify-content: space-between !important; gap: 8px !important;
  padding-bottom: 12px !important; margin-bottom: 8px !important;
  border-bottom: 1px solid rgba(131, 187, 226, .16) !important;
}}
.st-key-m_drawer_head > div {{ width: auto !important; flex: 0 0 auto !important; }}
.m-drawer-brand {{
  display: flex; align-items: center; gap: 9px;
  font: 800 16px 'Manrope', sans-serif; color: #f5f9ff;
}}
.m-drawer-brand span {{
  width: 28px; height: 28px; border-radius: 9px; display: inline-grid; place-items: center;
  background: linear-gradient(135deg, #2563eb, #0891b2); color: #fff; font-size: 11px;
}}
.st-key-m_drawer_close button,
.st-key-m_drawer_close button[data-testid="stBaseButton-secondary"],
.st-key-m_drawer_close button:hover {{
  min-height: 32px !important; height: 32px !important; width: 32px !important; min-width: 32px !important;
  padding: 0 !important; border-radius: 9px !important; box-shadow: none !important;
  background: rgba(255, 255, 255, .07) !important;
  background-color: rgba(255, 255, 255, .07) !important;
  background-image: none !important;
  border: 1px solid rgba(135, 195, 225, .24) !important; transform: none !important;
}}
.st-key-m_drawer_close button p,
.st-key-m_drawer_close button span {{ color: #d8e9fa !important; font-size: 14px !important; margin: 0 !important; }}
.m-drawer-profile {{
  display: flex; align-items: center; gap: 10px; padding: 8px 10px 12px; margin-bottom: 10px;
  border-bottom: 1px solid rgba(131, 187, 226, .14);
}}
.m-drawer-avatar {{
  width: 34px; height: 34px; border-radius: 50%; display: grid; place-items: center;
  background: linear-gradient(135deg, #2563eb, #0891b2); color: #fff; font: 800 14px 'Manrope', sans-serif;
}}
.m-drawer-profile strong {{ display: block; color: #f4f8ff; font-size: 13px; }}
.m-drawer-profile small {{ display: block; color: #9cb2c9; font-size: 11px; }}
div[class*="st-key-mdraw_"] .stButton > button {{
  min-height: 40px !important; justify-content: flex-start !important; text-align: left !important;
  padding: 7px 12px !important; border-radius: 10px !important; box-shadow: none !important;
  background: rgba(255, 255, 255, .04) !important; background-image: none !important;
  border: 1px solid rgba(135, 195, 225, .12) !important;
  margin-bottom: 4px !important; transform: none !important;
}}
div[class*="st-key-mdraw_"] .stButton > button p {{
  color: #e6f2fc !important; font-size: 13px !important; font-weight: 600 !important; text-align: left !important;
}}
div[class*="st-key-mdraw_active_"] .stButton > button {{
  background: rgba(54, 201, 213, .16) !important; border-color: rgba(100, 217, 237, .48) !important;
}}
div[class*="st-key-mdraw_active_"] .stButton > button p {{ color: #7ce2ef !important; font-weight: 700 !important; }}
div[class*="st-key-mdraw_danger_"] .stButton > button {{
  background: rgba(239, 68, 68, .10) !important; border-color: rgba(239, 68, 68, .30) !important;
}}
div[class*="st-key-mdraw_danger_"] .stButton > button p {{ color: #fca5a5 !important; }}

/* Compact secondary-screen nav bar (Back + Home) */
.st-key-m_sec_nav {{
  display: flex !important; flex-direction: row !important; align-items: center !important;
  justify-content: space-between !important; gap: 8px !important; margin-bottom: 8px !important;
}}
.st-key-m_sec_nav > div {{ width: auto !important; flex: 0 0 auto !important; }}
div[class*="st-key-m_quickhome_"] .stButton > button {{
  min-height: 36px !important; background: rgba(15, 34, 58, .72) !important;
  border: 1px solid rgba(100, 217, 237, .24) !important; box-shadow: none !important;
  font-size: 12px !important; font-weight: 600 !important; padding: 0 12px !important;
}}
div[class*="st-key-m_quickhome_"] .stButton > button p {{ color: #8de6f3 !important; }}

/* Glass tab bar (Add Media & Transcript/Chapters) */
.st-key-m_glass_tabs,
.st-key-m_tc_tabs {{
  display: inline-flex !important; flex-direction: row !important; align-items: center !important;
  gap: 4px !important; width: fit-content !important; max-width: 100% !important;
  padding: 4px !important; margin: 2px 0 12px !important; border-radius: 11px !important;
  background: rgba(16, 28, 48, .76) !important;
  backdrop-filter: blur(12px) !important; -webkit-backdrop-filter: blur(12px) !important;
  border: 1px solid rgba(148, 163, 184, .18) !important;
}}
.st-key-m_glass_tabs > div, .st-key-m_tc_tabs > div {{ width: auto !important; flex: 0 0 auto !important; }}
.st-key-m_glass_tabs .stButton, .st-key-m_tc_tabs .stButton {{ width: auto !important; margin: 0 !important; }}

div[class*="st-key-mg_"] .stButton > button {{
  min-height: 33px !important; height: 33px !important; padding: 0 12px !important;
  border-radius: 8px !important; box-shadow: none !important; transform: none !important;
  font-size: 12.5px !important; white-space: nowrap !important;
  display: inline-flex !important; align-items: center !important; gap: 6px !important;
}}
div[class*="st-key-mg_active_"] .stButton > button {{
  background: rgba(7, 15, 29, .92) !important; border: 1px solid rgba(59, 130, 246, .45) !important;
}}
div[class*="st-key-mg_active_"] .stButton > button p {{ color: #3b82f6 !important; font-weight: 600 !important; }}
div[class*="st-key-mg_idle_"] .stButton > button {{
  background: transparent !important; border: 1px solid transparent !important;
}}
div[class*="st-key-mg_idle_"] .stButton > button p {{ color: #94a3b8 !important; font-weight: 500 !important; }}

div[class*="st-key-mg_active_upload"] .stButton > button::before,
div[class*="st-key-mg_idle_upload"] .stButton > button::before,
div[class*="st-key-mg_active_youtube"] .stButton > button::before,
div[class*="st-key-mg_idle_youtube"] .stButton > button::before {{
  content: "" !important; width: 14px !important; height: 14px !important; flex: 0 0 14px !important;
  background-repeat: no-repeat !important; background-size: contain !important; background-position: center !important;
}}
div[class*="st-key-mg_active_upload"] .stButton > button::before {{ background-image: url("{UPLOAD_ICON_ACTIVE}") !important; }}
div[class*="st-key-mg_idle_upload"] .stButton > button::before {{ background-image: url("{UPLOAD_ICON_IDLE}") !important; }}
div[class*="st-key-mg_active_youtube"] .stButton > button::before {{ background-image: url("{YOUTUBE_ICON_ACTIVE}") !important; }}
div[class*="st-key-mg_idle_youtube"] .stButton > button::before {{ background-image: url("{YOUTUBE_ICON_IDLE}") !important; }}

/* Chapter cards & search results */
.m-chapter {{
  background: rgba(13, 30, 52, .85); border: 1px solid rgba(131, 187, 226, .16);
  border-radius: 13px; padding: 11px 13px; margin-bottom: 8px;
}}
.m-time-pill {{
  display: inline-block; font-size: 10.5px; font-weight: 700; color: #6ee2f2;
  background: rgba(54, 201, 213, .14); border: 1px solid rgba(54, 201, 213, .28);
  border-radius: 7px; padding: 2px 7px; margin-bottom: 5px;
}}
.m-score-pill {{
  display: inline-block; font-size: 10.5px; font-weight: 700; color: #b7d7f4;
  background: rgba(37, 99, 235, .18); border: 1px solid rgba(96, 165, 250, .30);
  border-radius: 999px; padding: 2px 8px; margin: 6px 5px 0 0;
}}
.m-transcript-box {{
  background: rgba(10, 23, 42, .9); border: 1px solid rgba(131, 187, 226, .16);
  border-radius: 14px; padding: 14px; font-size: 13.5px; line-height: 1.72; color: #d6e4f4;
}}

/* Mobile Quiz options */
.mq-q {{ color: #f1f5f9; font-size: 14.5px; font-weight: 600; line-height: 1.48; margin: 14px 0 8px; }}
div[class*="st-key-mq_unsel_"] .stButton > button {{
  min-height: 44px !important; background: #172235 !important; border: 1px solid rgba(148, 163, 184, .24) !important;
  border-radius: 10px !important; box-shadow: none !important; justify-content: flex-start !important;
  padding: 9px 13px !important; text-align: left !important;
}}
div[class*="st-key-mq_unsel_"] .stButton > button p {{ color: #cbd5e1 !important; font-size: 13px !important; font-weight: 450 !important; text-align: left !important; width: 100% !important; }}
div[class*="st-key-mq_sel_"] .stButton > button {{
  min-height: 44px !important; background: #1a3a6e !important; border: 1px solid #3b82f6 !important;
  border-radius: 10px !important; box-shadow: 0 0 0 1px rgba(59, 130, 246, .22) !important; justify-content: flex-start !important;
  padding: 9px 13px !important; text-align: left !important;
}}
div[class*="st-key-mq_sel_"] .stButton > button p {{ color: #f8fafc !important; font-size: 13px !important; font-weight: 500 !important; text-align: left !important; width: 100% !important; }}

.mq-res {{
  border-radius: 10px; padding: 10px 13px; margin-bottom: 6px; font-size: 13px; line-height: 1.42;
  background: #141e30; border: 1px solid rgba(148, 163, 184, .18); color: #cbd5e1;
}}
.mq-ok {{ background: rgba(20, 83, 45, .58); border-color: #22c55e; color: #86efac; }}
.mq-bad {{ background: rgba(127, 29, 29, .50); border-color: #ef4444; color: #fca5a5; }}
.mq-score {{
  background: rgba(15, 29, 52, .88); border: 1px solid rgba(148, 163, 184, .2);
  border-radius: 12px; padding: 11px 13px; margin: 10px 0;
  display: flex; flex-wrap: wrap; gap: 7px; align-items: center;
}}
.mq-score b {{ color: #f8fafc; font-size: 15px; margin-right: 4px; }}
.mq-pill {{ font-size: 11px; font-weight: 700; padding: 2px 8px; border-radius: 999px; }}
.mq-p-ok {{ background: rgba(34, 197, 94, .14); color: #4ade80; border: 1px solid rgba(34, 197, 94, .35); }}
.mq-p-bad {{ background: rgba(239, 68, 68, .14); color: #f87171; border: 1px solid rgba(239, 68, 68, .35); }}
.mq-p-un {{ background: rgba(148, 163, 184, .14); color: #cbd5e1; border: 1px solid rgba(148, 163, 184, .35); }}

div[class*="st-key-mqf_idle_"] .stButton > button {{
  min-height: 32px !important; padding: 0 6px !important; border-radius: 999px !important;
  background: rgba(30, 41, 59, .85) !important; border: 1px solid rgba(148, 163, 184, .25) !important;
  box-shadow: none !important;
}}
div[class*="st-key-mqf_idle_"] .stButton > button p {{ color: #cbd5e1 !important; font-size: 11px !important; font-weight: 600 !important; }}
div[class*="st-key-mqf_active_"] .stButton > button {{
  min-height: 32px !important; padding: 0 6px !important; border-radius: 999px !important;
  background: rgba(29, 78, 216, .34) !important; border: 1px solid #3b82f6 !important;
  box-shadow: none !important;
}}
div[class*="st-key-mqf_active_"] .stButton > button p {{ color: #93c5fd !important; font-size: 11px !important; font-weight: 700 !important; }}

/* Full-capsule floating navy-to-cyan glass pill bottom navigation bar */
.st-key-m_bottom_nav {{
  position: fixed !important;
  bottom: 14px !important; left: 50% !important; transform: translateX(-50%) !important;
  width: min(404px, calc(100% - 22px)) !important; z-index: 999 !important;
  background: linear-gradient(100deg, rgba(10, 26, 74, .76) 0%, rgba(16, 62, 134, .68) 54%, rgba(20, 148, 184, .66) 100%) !important;
  backdrop-filter: blur(18px) saturate(140%) !important;
  -webkit-backdrop-filter: blur(18px) saturate(140%) !important;
  border: 1px solid rgba(165, 228, 248, .42) !important;
  border-radius: 999px !important;
  box-shadow: 0 12px 32px rgba(0, 0, 0, .42), 0 0 22px rgba(34, 180, 220, .16), inset 0 1px 0 rgba(255, 255, 255, .24), inset 0 -1px 0 rgba(255, 255, 255, .08) !important;
  padding: 6px 10px !important;
  display: flex !important; flex-direction: row !important; align-items: center !important; justify-content: space-between !important; gap: 2px !important;
}}
.st-key-m_bottom_nav > div {{
  flex: 1 1 0 !important; width: 20% !important; min-width: 0 !important; margin: 0 !important;
  display: flex !important; justify-content: center !important;
}}
.st-key-m_bottom_nav .stButton,
.st-key-m_bottom_nav .stElementContainer {{
  width: 100% !important; margin: 0 !important;
  display: flex !important; justify-content: center !important;
}}
.st-key-m_bottom_nav button,
.st-key-m_bottom_nav button[data-testid="stBaseButton-secondary"] {{
  width: auto !important; min-width: 58px !important; max-width: 70px !important;
  min-height: 48px !important; height: 48px !important;
  padding: 6px 10px 5px !important; border-radius: 999px !important;
  box-shadow: none !important; transform: none !important;
  background-image: none !important;
  display: flex !important; flex-direction: column !important;
  align-items: center !important; justify-content: center !important; gap: 4px !important;
  transition: background 0.16s ease, border-color 0.16s ease, box-shadow 0.16s ease !important;
}}
.st-key-m_bottom_nav button::before {{
  content: "" !important; display: block !important;
  width: 20px !important; height: 20px !important; flex: 0 0 20px !important;
  background-repeat: no-repeat !important; background-position: center !important; background-size: contain !important;
}}
.st-key-m_bottom_nav button > div,
.st-key-m_bottom_nav button [data-testid="stMarkdownContainer"] {{
  width: auto !important; margin: 0 !important; line-height: 1 !important;
}}
.st-key-m_bottom_nav button p,
.st-key-m_bottom_nav button span {{
  margin: 0 !important; font-size: 10.5px !important; line-height: 1.05 !important;
  letter-spacing: 0.15px !important; white-space: nowrap !important;
}}
div[class*="st-key-mnav_active_"] button,
div[class*="st-key-mnav_active_"] button:hover {{
  background: rgba(255, 255, 255, .16) !important;
  background-color: rgba(255, 255, 255, .16) !important;
  border: 1px solid rgba(165, 243, 252, .44) !important;
  box-shadow: 0 0 12px rgba(103, 232, 249, .24), inset 0 1px 0 rgba(255, 255, 255, .24) !important;
}}
div[class*="st-key-mnav_active_"] button p,
div[class*="st-key-mnav_active_"] button span {{
  color: #a5f3fc !important; font-weight: 700 !important;
  text-shadow: 0 0 10px rgba(103, 232, 249, .45) !important;
}}
div[class*="st-key-mnav_idle_"] button {{
  background: transparent !important; background-color: transparent !important;
  border: 1px solid transparent !important;
}}
div[class*="st-key-mnav_idle_"] button:hover {{
  background: rgba(255, 255, 255, .09) !important;
  border-color: rgba(255, 255, 255, .18) !important;
}}
div[class*="st-key-mnav_idle_"] button p,
div[class*="st-key-mnav_idle_"] button span {{ color: rgba(226, 241, 255, .88) !important; font-weight: 500 !important; }}
div[class*="st-key-mnav_idle_"] button:hover p,
div[class*="st-key-mnav_idle_"] button:hover span {{ color: #ffffff !important; }}
{NAV_ICON_CSS}

/* Compact footer */
.m-footer {{
  margin-top: 22px; padding: 14px 15px; border-radius: 15px;
  background: rgba(7, 21, 39, .78); border: 1px solid rgba(120, 178, 218, .14);
  font-size: 11px; color: #8fa7c0; line-height: 1.55; text-align: center;
}}
.m-footer b {{ color: #eaf5ff; }}

/* Bordered containers & inputs */
div[data-testid="stVerticalBlockBorderWrapper"] {{
  background: rgba(11, 26, 48, .86) !important;
  border: 1px solid rgba(131, 187, 226, .18) !important;
  border-radius: 18px !important;
}}
[data-testid="stFileUploaderDropzone"] {{
  background: #102943 !important; border: 1.5px dashed #43b9cb !important; border-radius: 14px !important;
}}
</style>
"""

st.markdown(MOBILE_CSS, unsafe_allow_html=True)


def render_brand_bar(chip_label, show_menu=True):
    with st.container(key="m_header_row", horizontal=True, vertical_alignment="center", gap="small"):
        if show_menu:
            st.button("☰", key="m_menu_toggle", on_click=toggle_menu, help="Open menu")
        st.button("ClipQuest", key="m_logo_btn", on_click=go_logo, help="Return to Home")


def render_drawer_overlay():
    """Render backdrop + fixed left-side drawer at end of DOM so Home never shifts."""
    if not st.session_state.menu_open:
        return
    # Full-viewport dark blurred backdrop (tap outside to close)
    st.button(" ", key="m_drawer_backdrop", on_click=close_menu)

    in_dashboard = st.session_state.screen == "dashboard"
    cur_tab = st.session_state.tab
    with st.container(key="m_drawer"):
        with st.container(key="m_drawer_head", horizontal=True, vertical_alignment="center", gap="small"):
            render_html('<div class="m-drawer-brand"><span>▶</span>ClipQuest</div>')
            st.button("✕", key="m_drawer_close", on_click=close_menu, help="Close menu")
        render_html(
            '<div class="m-drawer-profile">'
            '<div class="m-drawer-avatar">D</div>'
            '<div><strong>Demo User</strong><small>Guest preview · sample data</small></div>'
            '</div>'
            '<div class="m-mini" style="margin:2px 0 6px;">NAVIGATE</div>'
        )
        for target, label in [
            ("Home", "⌂  Home"),
            ("Add Media", "＋  Add Media"),
            ("Your Media", "▤  Your Media"),
            ("Deep Search", "⌕  Deep Search"),
            ("Study Tools", "✦  Study Tools"),
        ]:
            is_active = in_dashboard and (cur_tab == target or (cur_tab == "Transcript" and target == "Your Media"))
            pref = "mdraw_active_" if is_active else "mdraw_"
            st.button(
                label,
                key=f"{pref}{target.replace(' ', '_')}",
                use_container_width=True,
                on_click=go_tab,
                args=(target,),
            )
        render_html('<div class="m-mini" style="margin:12px 0 6px;">MORE &amp; ACCOUNT</div>')
        for target, label in [
            ("Settings", "⚙  Settings"),
            ("About", "ⓘ  About ClipQuest"),
        ]:
            is_active = in_dashboard and cur_tab == target
            pref = "mdraw_active_" if is_active else "mdraw_"
            st.button(
                label,
                key=f"{pref}{target}",
                use_container_width=True,
                on_click=go_tab,
                args=(target,),
            )
        st.button(
            "↪  Account Selection",
            key="mdraw_switch_account",
            use_container_width=True,
            on_click=go_screen,
            args=("auth_choice",),
        )
        st.button(
            "⏻  Exit to Landing",
            key="mdraw_danger_exit",
            use_container_width=True,
            on_click=go_screen,
            args=("landing",),
        )


def render_secondary_nav(back_label="←  Back", back_key="sec"):
    """Visible Back + quick Home controls on secondary screens."""
    with st.container(key="m_sec_nav", horizontal=True, vertical_alignment="center", gap="small"):
        st.button(back_label, key=f"m_back_{back_key}", on_click=go_back)
        st.button("⌂  Home", key=f"m_quickhome_{back_key}", on_click=go_tab, args=("Home",))


def render_footer():
    render_html(
        '<div class="m-footer"><b>🎬 ClipQuest</b> · Local mobile UI preview<br>'
        '© 2026 ClipQuest · Every video has the answer.</div>'
    )


def render_bottom_nav():
    nav_items = [
        ("Home", "Home"),
        ("Add Media", "Add"),
        ("Your Media", "Media"),
        ("Deep Search", "Search"),
        ("Study Tools", "Study"),
    ]
    current = st.session_state.tab
    with st.container(key="m_bottom_nav", horizontal=True, gap="small"):
        for target, label in nav_items:
            active = current == target or (current == "Transcript" and target == "Your Media")
            prefix = "mnav_active_" if active else "mnav_idle_"
            st.button(
                label,
                key=f"{prefix}{target.replace(' ', '_')}",
                use_container_width=True,
                on_click=go_tab,
                args=(target,),
            )


# =========================================================
# 1. LANDING PAGE
# =========================================================

screen = st.session_state.screen

if screen == "landing":
    render_brand_bar("LANDING", show_menu=False)
    render_html(
        """
        <div class="m-eyebrow"><span class="m-dot"></span> YOUR PERSONAL MEDIA WORKSPACE</div>
        <div class="m-h1">Find the <span>important moment.</span><br>Skip the hours of searching.</div>
        <p class="m-lead">ClipQuest turns long video and audio recordings into organized chapters, searchable ideas and useful study material — all in one workspace.</p>
        <div class="m-benefits">
          <span>✓ Timestamped chapters</span>
          <span>✓ Meaning-based search</span>
          <span>✓ Study tools</span>
        </div>
        """
    )

    for num, title, desc, icon in [
        ("01", "Organize recordings", "Upload video or audio and turn the transcript into clear chapters.", "📁"),
        ("02", "Find exact moments", "Search a question or topic and jump to the matching timestamp.", "⌕"),
        ("03", "Learn from content", "Create summaries, notes, flashcards and quizzes from your media.", "✦"),
    ]:
        render_html(
            f'<div class="m-card">'
            f'<div class="m-card-top"><span>{num}</span><div class="m-symbol">{icon}</div></div>'
            f'<h3>{title}</h3><p>{desc}</p></div>'
        )

    st.write("")
    st.button("Get Started  →", key="m_landing_start", use_container_width=True, on_click=go_screen, args=("auth_choice",))
    render_footer()

# =========================================================
# 2. ACCOUNT SELECTION (3 STACKED CARDS)
# =========================================================

elif screen == "auth_choice":
    render_brand_bar("ACCESS", show_menu=False)
    st.button("←  Back to landing", key="m_back_landing", on_click=go_screen, args=("landing",))
    render_html(
        """
        <div style="text-align:center;margin:8px 0 16px;">
          <div class="m-eyebrow" style="justify-content:center;">CONTINUE TO CLIPQUEST</div>
          <div class="m-h2">Your workspace starts here.</div>
          <p class="m-lead" style="margin-bottom:0;">Choose how you want to use ClipQuest.</p>
        </div>
        """
    )

    with st.container(border=True):
        render_html(
            '<div class="m-card-top"><div class="m-symbol">⚡</div><span>JUST WANT TO EXPLORE?</span></div>'
            '<h3 style="margin:0 0 4px;font:800 18px Manrope,sans-serif;color:#f4f8ff;">Explore without an account</h3>'
            '<p style="font-size:12.5px;color:#a7bcd2;margin:0 0 10px;">Try ClipQuest features immediately without signing in or creating an account.</p>'
        )
        st.button("Continue as Guest  →", key="m_auth_guest", use_container_width=True, on_click=go_tab, args=("Home",))
        render_html('<div class="m-guest-note"><b>ⓘ</b><span>Guest activity is temporary. Your data won\'t be saved permanently.</span></div>')

    st.write("")
    with st.container(border=True):
        render_html(
            '<div class="m-card-top"><div class="m-symbol">↗</div><span>ALREADY HAVE AN ACCOUNT?</span></div>'
            '<h3 style="margin:0 0 4px;font:800 18px Manrope,sans-serif;color:#f4f8ff;">Welcome back.</h3>'
            '<p style="font-size:12.5px;color:#a7bcd2;margin:0 0 10px;">Continue exploring your saved media, chapters and study material.</p>'
        )
        st.button("Sign In  →", key="m_auth_signin", use_container_width=True, on_click=go_screen, args=("signin",))

    st.write("")
    with st.container(border=True):
        render_html(
            '<div class="m-card-top"><div class="m-symbol">✦</div><span>NEW TO CLIPQUEST?</span></div>'
            '<h3 style="margin:0 0 4px;font:800 18px Manrope,sans-serif;color:#f4f8ff;">Create your space.</h3>'
            '<p style="font-size:12.5px;color:#a7bcd2;margin:0 0 10px;">Set up your demo profile and start building your searchable media library.</p>'
        )
        st.button("Create an Account  →", key="m_auth_signup", use_container_width=True, on_click=go_screen, args=("signup",))

    render_footer()

elif screen in ("signin", "signup"):
    is_signup = screen == "signup"
    render_brand_bar("SIGN UP" if is_signup else "SIGN IN", show_menu=False)
    st.button("←  Back", key="m_back_auth", on_click=go_screen, args=("auth_choice",))
    with st.container(border=True):
        render_html(
            f'<div class="m-mini">{"CREATE DEMO PROFILE" if is_signup else "DEMO SIGN IN"}</div>'
            f'<div class="m-h2">{"Create your space." if is_signup else "Welcome back."}</div>'
            '<p class="m-lead">Visual preview only — no real account or database is touched.</p>'
        )
        if is_signup:
            st.text_input("Full name", value="Demo User", key="m_su_name")
        st.text_input("Email", value="demo@clipquest.local", key="m_auth_email")
        st.text_input("Password", type="password", value="••••••••", key="m_auth_pw")
        st.button(
            "Create Account  →" if is_signup else "Sign In  →",
            key="m_auth_submit",
            use_container_width=True,
            on_click=go_tab,
            args=("Home",),
        )
    render_footer()

# =========================================================
# 3. DASHBOARD SCREENS
# =========================================================

else:
    tab = st.session_state.tab

    if tab == "Home":
        render_brand_bar("HOME")
        render_html(
            """
            <div class="m-card m-card-accent">
              <div class="m-mini">CLIPQUEST WORKSPACE</div>
              <div class="m-h2" style="margin-bottom:4px;">Welcome back, <span>Demo.</span></div>
              <p>Your recordings, key moments and learning materials — together in one place.</p>
            </div>
            <div class="m-kpi-grid">
              <div class="m-kpi"><div class="m-kpi-label">TOTAL MEDIA</div><div class="m-kpi-val">3</div></div>
              <div class="m-kpi"><div class="m-kpi-label">VIDEOS</div><div class="m-kpi-val">2</div></div>
              <div class="m-kpi"><div class="m-kpi-label">CHAPTERS</div><div class="m-kpi-val">9</div></div>
              <div class="m-kpi"><div class="m-kpi-label">LANGUAGES</div><div class="m-kpi-val">2</div></div>
            </div>
            <div class="m-mini">QUICK ACTIONS</div>
            """
        )
        for icon, title, desc, target in [
            ("📤", "Add Media", "Upload a recording or paste a YouTube URL.", "Add Media"),
            ("⌕", "Deep Search", "Ask a question and jump to matching moments.", "Deep Search"),
            ("▤", "Your Media", "Browse transcripts and timestamped chapters.", "Your Media"),
            ("✦", "Study Tools", "Summaries, notes, flashcards and quizzes.", "Study Tools"),
        ]:
            c1, c2 = st.columns([3.3, 1.1])
            with c1:
                render_html(f'<div class="m-row"><div class="m-row-icon">{icon}</div><div><strong>{title}</strong><small>{desc}</small></div></div>')
            with c2:
                st.button("Open", key=f"m_home_{target.replace(' ', '_')}", use_container_width=True, on_click=go_tab, args=(target,))

        render_html('<div class="m-mini" style="margin-top:10px;">RECENTLY ADDED</div>')
        for item in SAMPLE_MEDIA:
            c1, c2 = st.columns([3.3, 1.1])
            with c1:
                render_html(
                    f'<div class="m-row"><div class="m-row-icon">{item["icon"]}</div>'
                    f'<div><strong>{html.escape(item["title"])}</strong>'
                    f'<small>{item["language_label"]} · {len(item["chapters"])} chapters · {item["duration"]}</small></div></div>'
                )
            with c2:
                st.button("View", key=f"m_rec_{item['id']}", use_container_width=True, on_click=open_media_detail, args=(item["id"], "transcript"))

        st.write("")
        st.button("←  Exit to Account Choice", key="m_back_exit", use_container_width=True, on_click=go_screen, args=("auth_choice",))

    elif tab == "Add Media":
        render_brand_bar("ADD MEDIA")
        render_secondary_nav("←  Back", "add_media")
        render_html(
            '<div class="m-eyebrow">＋ MEDIA INGESTION</div>'
            '<div class="m-h2">Bring your media <span>into focus.</span></div>'
            '<p class="m-lead">Upload a supported recording or paste a YouTube URL.</p>'
        )
        src_tab = st.session_state.media_source_tab
        with st.container(key="m_glass_tabs", horizontal=True, width="content", gap="small"):
            st.button(
                "Upload a recording",
                key="mg_active_upload" if src_tab == "upload" else "mg_idle_upload",
                on_click=lambda: st.session_state.update(media_source_tab="upload"),
            )
            st.button(
                "YouTube URL",
                key="mg_active_youtube" if src_tab == "youtube" else "mg_idle_youtube",
                on_click=lambda: st.session_state.update(media_source_tab="youtube"),
            )

        with st.container(border=True):
            if src_tab == "upload":
                render_html(
                    '<div class="m-mini">01 / SELECT YOUR FILE</div>'
                    '<h3 style="margin:0 0 4px;font:800 16px Manrope,sans-serif;color:#f4f8ff;">Upload a recording</h3>'
                    '<p style="font-size:12px;color:#9fb3ca;margin:0 0 8px;">MP4 · MOV · MKV · WEBM · MP3 · WAV · M4A</p>'
                )
                st.file_uploader("Choose a video or audio file", type=["mp4", "mp3", "wav", "m4a"], key="m_uploader")
                lang = st.selectbox("Spoken language", ["Auto-detect", "English", "Kannada", "Hindi", "Telugu", "Tamil"], key="m_up_lang")
                if st.button("Upload and Process  →", key="m_up_btn", use_container_width=True):
                    st.session_state.mock_upload_done = True
                if st.session_state.mock_upload_done:
                    st.success("Sample processing complete!")
                    sample = SAMPLE_MEDIA[1] if lang == "Kannada" else SAMPLE_MEDIA[0]
                    c1, c2 = st.columns(2)
                    c1.metric("Language", sample["language"])
                    c2.metric("Confidence", sample["confidence"])
                    if lang == "Auto-detect":
                        st.warning("Low confidence preview (< 80%): select the spoken language explicitly for Indian scripts.")
                    render_html(f'<div class="m-mini">TRANSCRIPT PREVIEW</div><div class="m-transcript-box">{html.escape(sample["transcript"])}</div>')
            else:
                render_html(
                    '<div class="m-mini">OPTIONAL / MEDIA LINK</div>'
                    '<h3 style="margin:0 0 4px;font:800 16px Manrope,sans-serif;color:#f4f8ff;">Download and process a media URL</h3>'
                )
                st.text_input("Media URL", placeholder="https://youtube.com/watch?v=...", key="m_url_in")
                st.selectbox("Spoken language", ["Auto-detect", "English", "Kannada", "Hindi", "Telugu", "Tamil"], key="m_url_lang")
                if st.button("Download and Process  →", key="m_url_btn", use_container_width=True):
                    st.session_state.mock_url_done = True
                if st.session_state.mock_url_done:
                    sample = SAMPLE_MEDIA[2]
                    st.success("Sample URL processed!")
                    c1, c2 = st.columns(2)
                    c1.metric("Language", sample["language"])
                    c2.metric("Chapters", len(sample["chapters"]))
                    render_html(f'<div class="m-mini">TRANSCRIPT PREVIEW</div><div class="m-transcript-box">{html.escape(sample["transcript"])}</div>')

        render_html(
            """
            <div class="m-card" style="margin-top:12px;">
              <div class="m-mini">WHAT HAPPENS NEXT · WORKFLOW</div>
              <p><b style="color:#69d9ed;">01</b> Save media &nbsp;·&nbsp; <b style="color:#69d9ed;">02</b> Transcribe &nbsp;·&nbsp; <b style="color:#69d9ed;">03</b> Create chapters</p>
            </div>
            """
        )

    elif tab == "Your Media":
        render_brand_bar("YOUR MEDIA")
        render_secondary_nav("←  Back", "your_media")
        render_html(
            '<div class="m-eyebrow">▤ YOUR COLLECTION</div>'
            '<div class="m-h2">Your saved <span>recordings.</span></div>'
            '<p class="m-lead">Tap any recording to inspect its full transcript and chapters.</p>'
        )
        flt = st.text_input("Filter library", placeholder="Search by title or language...", key="m_lib_flt")
        items = [
            m for m in SAMPLE_MEDIA
            if not flt.strip() or flt.lower() in m["title"].lower() or flt.lower() in m["language_label"].lower()
        ]
        for item in items:
            render_html(
                f'<div class="m-card">'
                f'<div class="m-card-top"><span>{item["kind"]} · {item["language_label"].upper()}</span><div class="m-symbol">{item["icon"]}</div></div>'
                f'<h3>{html.escape(item["title"])}</h3>'
                f'<p>{len(item["chapters"])} chapters · {item["duration"]} · Added {item["added"]}</p></div>'
            )
            c1, c2 = st.columns(2, gap="small")
            with c1:
                st.button("Transcript", key=f"m_open_tr_{item['id']}", use_container_width=True, on_click=open_media_detail, args=(item["id"], "transcript"))
            with c2:
                st.button("Chapters", key=f"m_open_ch_{item['id']}", use_container_width=True, on_click=open_media_detail, args=(item["id"], "chapters"))

    elif tab == "Transcript":
        item = get_media(st.session_state.selected_media_id)
        render_brand_bar("TRANSCRIPT")
        render_secondary_nav("←  Back", "transcript")
        render_html(
            f'<div class="m-mini">{item["kind"]} · {item["language_label"].upper()} · {item["duration"]}</div>'
            f'<div class="m-h2" style="font-size:19px;">{html.escape(item["title"])}</div>'
        )
        view = st.session_state.transcript_view
        with st.container(key="m_tc_tabs", horizontal=True, width="content", gap="small"):
            st.button(
                "Transcript",
                key="mg_active_tr" if view == "transcript" else "mg_idle_tr",
                on_click=lambda: st.session_state.update(transcript_view="transcript"),
            )
            st.button(
                f"Chapters ({len(item['chapters'])})",
                key="mg_active_ch" if view == "chapters" else "mg_idle_ch",
                on_click=lambda: st.session_state.update(transcript_view="chapters"),
            )

        if view == "transcript":
            c1, c2 = st.columns(2)
            c1.metric("Detected", item["language"])
            c2.metric("Confidence", item["confidence"])
            render_html(f'<div class="m-transcript-box">{html.escape(item["transcript"])}</div>')
        else:
            for ch in item["chapters"]:
                render_html(
                    f'<div class="m-chapter">'
                    f'<div class="m-time-pill">{ch["start"]} – {ch["end"]}</div>'
                    f'<div style="color:#f4f8ff;font-weight:700;font-size:13.5px;margin-bottom:4px;">{html.escape(ch["title"])}</div>'
                    f'<div style="color:#a7bcd2;font-size:12.5px;line-height:1.5;">{html.escape(ch["text"])}</div>'
                    f'</div>'
                )

    elif tab == "Deep Search":
        render_brand_bar("SEARCH")
        render_secondary_nav("←  Back", "deep_search")
        render_html(
            '<div class="m-eyebrow">⌕ DISCOVER BY MEANING</div>'
            '<div class="m-h2">Find the moment <span>that matters.</span></div>'
            '<p class="m-lead">Ask a question across your saved recordings.</p>'
        )
        with st.container(border=True):
            q = st.text_input("Ask your media", placeholder="e.g. default mode network or trolley bridge", key="m_search_q")
            st.button("Search  ↗", key="m_search_btn", use_container_width=True)

        matches = [
            r for r in SAMPLE_SEARCH_RESULTS
            if not q.strip() or any(tok in r["text"].lower() or tok in r["name"].lower() for tok in q.lower().split())
        ] or SAMPLE_SEARCH_RESULTS

        render_html(f'<div class="m-mini" style="margin-top:12px;">{len(matches)} RELEVANT MOMENTS (SAMPLE)</div>')
        for idx, res in enumerate(matches):
            render_html(
                f'<div class="m-card">'
                f'<div class="m-time-pill">{res["time"]}</div>'
                f'<h3>{html.escape(res["name"])}</h3>'
                f'<p>{html.escape(res["text"])}</p>'
                f'<span class="m-score-pill">Match {res["score"]:.2f}</span>'
                f'<span class="m-score-pill">Semantic {res["semantic"]:.2f}</span>'
                f'</div>'
            )
            st.button("Open transcript  →", key=f"m_sr_{idx}", use_container_width=True, on_click=open_media_detail, args=(res["media_id"], "chapters"))

    elif tab == "Study Tools":
        render_brand_bar("STUDY TOOLS")
        render_secondary_nav("←  Back", "study_tools")
        render_html(
            '<div class="m-eyebrow">✎ LEARNING STUDIO</div>'
            '<div class="m-h2">Turn information into <span>understanding.</span></div>'
            '<p class="m-lead">Choose a recording and format to create study material.</p>'
        )
        options = {f"{m['title']}": m["id"] for m in SAMPLE_MEDIA}
        with st.container(border=True):
            render_html('<div class="m-mini">01 / SOURCE</div>')
            chosen_title = st.selectbox("Choose a media file", list(options.keys()), key="m_st_media")
            chosen_id = options[chosen_title]
            render_html('<div class="m-mini">02 / LEARNING FORMAT</div>')
            tool = st.selectbox("Choose a tool", ["Summary", "Notes", "Flashcards", "Quiz"], index=3, key="m_st_tool")
            if st.button("Generate learning material  →", key="m_st_gen", use_container_width=True):
                st.session_state.study_media_id = chosen_id
                st.session_state.study_tool = tool
                st.session_state.study_generated = True
                st.session_state.quiz_answers = {}
                st.session_state.quiz_submitted = False
                st.session_state.quiz_filter = "All"

        if (
            st.session_state.study_generated
            and st.session_state.study_media_id == chosen_id
            and st.session_state.study_tool == tool
        ):
            media = get_media(chosen_id)
            active_tool = tool
            st.write("")
            with st.container(border=True):
                render_html(f'<div class="m-mini">GENERATED OUTPUT</div><div class="m-h2" style="font-size:19px;">{active_tool}</div>')
                if active_tool == "Summary":
                    st.write(media["summary"])
                elif active_tool == "Notes":
                    for n in media["notes"]:
                        st.markdown(f"- {n}")
                elif active_tool == "Flashcards":
                    for i, card in enumerate(media["flashcards"], start=1):
                        with st.expander(f"Card {i}: {card['question']}"):
                            st.write(card["answer"])
                else:
                    questions = media["quiz"]
                    total_q = len(questions)
                    ans = st.session_state.quiz_answers
                    if not st.session_state.quiz_submitted:
                        for i, q in enumerate(questions):
                            sel = ans.get(i)
                            render_html(f'<div class="mq-q">{i + 1}. {html.escape(q["question"])}</div>')
                            for letter in ("A", "B", "C", "D"):
                                prefix = "mq_sel_" if sel == letter else "mq_unsel_"
                                if st.button(f"{letter}. {q['options'][letter]}", key=f"{prefix}{chosen_id}_{i}_{letter}", use_container_width=True):
                                    if ans.get(i) == letter:
                                        ans.pop(i, None)
                                    else:
                                        ans[i] = letter
                                    st.rerun()
                        st.write("")
                        st.caption(f"{len(ans)}/{total_q} answered" + (" · Done!" if len(ans) == total_q else ""))
                        if st.button("Submit Test", key="m_q_submit", use_container_width=True):
                            st.session_state.quiz_submitted = True
                            st.session_state.quiz_filter = "All"
                            st.rerun()
                    else:
                        answered_list = [i for i in range(total_q) if i in ans]
                        cor = [i for i, q in enumerate(questions) if ans.get(i) == q["correct"]]
                        inc = [i for i, q in enumerate(questions) if i in ans and ans.get(i) != q["correct"]]
                        una = [i for i in range(total_q) if i not in ans]
                        pct = round((len(cor) / total_q) * 100) if total_q else 0
                        render_html(
                            f'<div class="mq-score"><b>{len(cor)}/{total_q} ({pct}%)</b>'
                            f'<span class="mq-pill mq-p-ok">✓ {len(cor)} Correct</span>'
                            f'<span class="mq-pill mq-p-bad">✕ {len(inc)} Incorrect</span>'
                            f'<span class="mq-pill mq-p-un">− {len(una)} Unanswered</span></div>'
                        )
                        cols = st.columns(3, gap="small")
                        filter_specs = [
                            ("All", f"All ({total_q})"),
                            ("Answered", f"Answered ({len(answered_list)})"),
                            ("Unanswered", f"Unanswered ({len(una)})"),
                        ]
                        for col, (fn, lbl) in zip(cols, filter_specs):
                            with col:
                                fp = "mqf_active_" if st.session_state.quiz_filter == fn else "mqf_idle_"
                                if st.button(lbl, key=f"{fp}{fn}", use_container_width=True):
                                    st.session_state.quiz_filter = fn
                                    st.rerun()
                        flt = st.session_state.quiz_filter
                        vis = answered_list if flt == "Answered" else una if flt == "Unanswered" else list(range(total_q))
                        if not vis:
                            st.info(f"No questions in {flt}.")
                        for i in vis:
                            q = questions[i]
                            ua = ans.get(i)
                            ca = q["correct"]
                            render_html(f'<div class="mq-q">{i + 1}. {html.escape(q["question"])}</div>')
                            for letter in ("A", "B", "C", "D"):
                                cls = "mq-res mq-ok" if letter == ca else "mq-res mq-bad" if letter == ua else "mq-res"
                                tag = " · ✓ Correct" if letter == ca else " · ✕ Your answer" if letter == ua else ""
                                render_html(f'<div class="{cls}">{letter}. {html.escape(q["options"][letter])}{tag}</div>')
                        st.write("")
                        if st.button("↻ Retry Quiz", key="m_q_retry", use_container_width=True):
                            st.session_state.quiz_answers = {}
                            st.session_state.quiz_submitted = False
                            st.session_state.quiz_filter = "All"
                            st.rerun()

    elif tab == "Settings":
        render_brand_bar("SETTINGS")
        render_secondary_nav("←  Back", "settings")
        render_html(
            '<div class="m-eyebrow">⚙ WORKSPACE PREFERENCES</div>'
            '<div class="m-h2">Your ClipQuest <span>workspace.</span></div>'
            '<p class="m-lead">Mobile preview of storage and account preferences.</p>'
        )
        render_html(
            '<div class="m-card">'
            '<div class="m-mini">STORAGE (PREVIEW)</div>'
            '<h3>Local project storage</h3>'
            '<p>In the main ClipQuest1 app, uploaded files live in <b>data/uploads</b> and metadata in <b>data/clipquest.db</b>.</p>'
            '</div>'
            '<div class="m-card">'
            '<div class="m-mini">ACCOUNT</div>'
            '<h3>Demo User</h3>'
            '<p>demo@clipquest.local · Temporary guest preview session.</p>'
            '</div>'
        )
        st.button("↪  Switch Account", key="m_set_switch", use_container_width=True, on_click=go_screen, args=("auth_choice",))
        st.write("")
        st.button("⏻  Exit to Landing", key="m_set_exit", use_container_width=True, on_click=go_screen, args=("landing",))

    elif tab == "About":
        render_brand_bar("ABOUT")
        render_secondary_nav("←  Back", "about")
        render_html(
            '<div class="m-eyebrow">ⓘ ABOUT CLIPQUEST</div>'
            '<div class="m-h2">Every video has <span>the answer.</span></div>'
            '<p class="m-lead">Automated video and audio semantic chaptering, deep search, and study tools.</p>'
            '<div class="m-card">'
            '<div class="m-mini">MOBILE UI PROTOTYPE</div>'
            '<h3>Visual review only</h3>'
            '<p>This standalone demo uses static sample data and does not connect to the ClipQuest1 database, authentication, or transcription backend.</p>'
            '</div>'
        )

    render_bottom_nav()
    render_drawer_overlay()
