import os
import streamlit as st
import pandas as pd
from pathlib import Path
from dotenv import load_dotenv

# Load config and utils
from config import UPLOADS_DIR, DEFAULT_DB_PATH, AVAILABLE_MODELS, DEFAULT_MODEL, DEFAULT_TEMPERATURE
from utils import seed_database
from agent import run_agent_stream

# Page configuration
st.set_page_config(
    page_title="AI Multi-Tool Agent",
    page_icon="🤖",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Seed database on startup
seed_database()

# Session State Initialization
if "chat_history" not in st.session_state:
    st.session_state.chat_history = []
if "theme" not in st.session_state:
    st.session_state.theme = "dark"
if "uploaded_pdf" not in st.session_state:
    st.session_state.uploaded_pdf = None
if "uploaded_csv" not in st.session_state:
    st.session_state.uploaded_csv = None
if "uploaded_db" not in st.session_state:
    st.session_state.uploaded_db = None

# Theme Toggle Function
def toggle_theme():
    st.session_state.theme = "light" if st.session_state.theme == "dark" else "dark"

IS_DARK = st.session_state.theme == "dark"

# Theme styling constants
if IS_DARK:
    bg_color = "#09090b"
    text_color = "#fafafa"
    card_color = "#0c0c0f"
    border_color = "#1e1e24"
    border_subtle = "#16161a"
    sidebar_bg = "#0c0c0f"
    shadow_style = "none"
    green_color = "#22c55e"
    green_bg = "rgba(34,197,94,0.12)"
    green_border = "rgba(34,197,94,0.2)"
    blue_color = "#3b82f6"
    blue_bg = "rgba(59,130,246,0.12)"
    blue_border = "rgba(59,130,246,0.2)"
    amber_color = "#f59e0b"
    amber_bg = "rgba(245,158,11,0.12)"
    amber_border = "rgba(245,158,11,0.2)"
    red_color = "#ef4444"
    red_bg = "rgba(239,68,68,0.12)"
    red_border = "rgba(239,68,68,0.2)"
else:
    bg_color = "#ffffff"
    text_color = "#09090b"
    card_color = "#ffffff"
    border_color = "#e4e4e7"
    border_subtle = "#f0f0f2"
    sidebar_bg = "#f9fafb"
    shadow_style = "0 1px 3px rgba(0,0,0,0.04), 0 1px 2px rgba(0,0,0,0.03)"
    green_color = "#16a34a"
    green_bg = "rgba(22,163,74,0.08)"
    green_border = "rgba(22,163,74,0.15)"
    blue_color = "#2563eb"
    blue_bg = "rgba(37,99,235,0.08)"
    blue_border = "rgba(37,99,235,0.15)"
    amber_color = "#d97706"
    amber_bg = "rgba(217,119,6,0.08)"
    amber_border = "rgba(217,119,6,0.15)"
    red_color = "#dc2626"
    red_bg = "rgba(220,38,38,0.08)"
    red_border = "rgba(220,38,38,0.15)"

# Inject Custom CSS
css_style = f"""
<style>
/*
header[data-testid="stHeader"] {{
    background: transparent !important;
}}
footer, [data-testid="stToolbar"], [data-testid="stDecoration"], [data-testid="stStatusWidget"], .stDeployButton {{
    display: none !important;
}}
*/

html, body, [data-testid="stAppViewContainer"], [data-testid="stApp"], .main, .block-container, section[data-testid="stMain"] {{
    background-color: {bg_color} !important;
    color: {text_color} !important;
    font-family: 'DM Sans', -apple-system, sans-serif !important;
}}

.block-container {{
    padding: 2.5rem 3rem 4rem !important;
    max-width: 1200px !important;
}}

.brand-header {{
    padding: 1.5rem;
    border-radius: 10px;
    background: {card_color};
    border: 1px solid {border_color};
    margin-bottom: 2rem;
    box-shadow: {shadow_style};
}}

.brand-title {{
    font-size: 2.25rem;
    font-weight: 800;
    color: {text_color};
    letter-spacing: -0.04em;
    margin-bottom: 0.25rem;
}}

.brand-subtitle {{
    font-size: 0.95rem;
    color: #71717a;
    font-weight: 400;
}}

section[data-testid="stSidebar"] {{
    background-color: {sidebar_bg} !important;
    border-right: 1px solid {border_color} !important;
}}

.response-card {{
    background: {card_color};
    border: 1px solid {border_color};
    border-radius: 10px;
    padding: 1.5rem;
    margin-bottom: 1.5rem;
    box-shadow: {shadow_style};
}}

.badge {{
    display: inline-block;
    padding: 4px 10px;
    border-radius: 8px;
    font-size: 0.72rem;
    font-weight: 600;
    margin-right: 6px;
    margin-bottom: 6px;
    text-transform: uppercase;
    letter-spacing: 0.03em;
}}
.badge-green {{
    color: {green_color};
    background: {green_bg};
    border: 1px solid {green_border};
}}
.badge-blue {{
    color: {blue_color};
    background: {blue_bg};
    border: 1px solid {blue_border};
}}
.badge-amber {{
    color: {amber_color};
    background: {amber_bg};
    border: 1px solid {amber_border};
}}
.badge-red {{
    color: {red_color};
    background: {red_bg};
    border: 1px solid {red_border};
}}

.tool-status-container {{
    background: {card_color};
    padding: 1rem;
    border-radius: 10px;
    border: 1px solid {border_color};
    margin-top: 1rem;
}}

.tool-status-row {{
    display: flex;
    justify-content: space-between;
    align-items: center;
    padding: 0.4rem 0;
    border-bottom: 1px solid {border_subtle};
    font-size: 0.8rem;
}}
.tool-status-row:last-child {{
    border-bottom: none;
}}

.footer {{
    text-align: center;
    padding: 2.5rem 0 1.5rem;
    font-size: 0.78rem;
    color: #71717a;
    border-top: 1px solid {border_subtle};
    margin-top: 4rem;
}}
</style>
"""
st.markdown(css_style, unsafe_allow_html=True)

# Helper function to handle file upload and clean old files
def handle_uploaded_file(uploaded_file, file_type) -> Path:
    if uploaded_file is not None:
        # Clean up existing files of the same type
        for old_file in UPLOADS_DIR.glob(f"*.{file_type}"):
            try:
                old_file.unlink()
            except Exception:
                pass
        
        # Save file to uploads folder
        save_path = UPLOADS_DIR / uploaded_file.name
        with open(save_path, "wb") as f:
            f.write(uploaded_file.getbuffer())
        return save_path
    return None

# ========================================================
# SIDEBAR
# ========================================================
with st.sidebar:
    st.markdown("<h2 style='margin-bottom: 0px;'>⚙️ AI Multi-Tool</h2>", unsafe_allow_html=True)
    st.markdown("<p style='font-size: 0.8rem; color:#71717a; margin-bottom: 20px;'>Agent Workspace Panel</p>", unsafe_allow_html=True)
    
    # Model configuration
    st.subheader("Model Settings")
    selected_model = st.selectbox("OpenAI Model", AVAILABLE_MODELS, index=AVAILABLE_MODELS.index(DEFAULT_MODEL))
    
    # Temperature slider (disabled for o1 models as they handle reasoning temperature internally)
    is_o1 = selected_model.startswith("o1")
    selected_temp = st.slider(
        "Temperature",
        min_value=0.0,
        max_value=1.0,
        value=DEFAULT_TEMPERATURE,
        step=0.05,
        disabled=is_o1,
        help="Higher values mean more creative but less deterministic outputs."
    )
    
    st.markdown("---")
    
    # Document uploaders
    st.subheader("Upload Workspace Data")
    
    # PDF Upload
    pdf_file = st.file_uploader("Upload PDF Document", type=["pdf"])
    if pdf_file:
        pdf_path = handle_uploaded_file(pdf_file, "pdf")
        if pdf_path:
            st.session_state.uploaded_pdf = pdf_path.name
            st.success(f"Indexed PDF: {pdf_file.name}")
            
    # CSV Upload
    csv_file = st.file_uploader("Upload CSV Dataset", type=["csv"])
    if csv_file:
        csv_path = handle_uploaded_file(csv_file, "csv")
        if csv_path:
            st.session_state.uploaded_csv = csv_path.name
            st.success(f"Indexed CSV: {csv_file.name}")
            
    # Database Upload
    db_file = st.file_uploader("Upload SQLite Database (.db, .sqlite)", type=["db", "sqlite"])
    if db_file:
        db_path = handle_uploaded_file(db_file, "db")
        if db_path:
            st.session_state.uploaded_db = db_path.name
            st.success(f"Indexed SQLite DB: {db_file.name}")

    st.markdown("---")
    
    # Tools Status Dashboard
    st.subheader("Toolkit Status")
    
    pdf_active = "Active" if st.session_state.uploaded_pdf else "Inactive (Upload PDF)"
    pdf_badge_class = "badge-green" if st.session_state.uploaded_pdf else "badge-amber"
    
    csv_active = "Active" if st.session_state.uploaded_csv else "Inactive (Upload CSV)"
    csv_badge_class = "badge-green" if st.session_state.uploaded_csv else "badge-amber"
    
    db_active = "Default DB Seeded" if not st.session_state.uploaded_db else f"Active ({st.session_state.uploaded_db})"
    db_badge_class = "badge-green"
    
    st.markdown(
        f"""
        <div class='tool-status-container'>
            <div class='tool-status-row'>
                <span>🧮 Calculator</span>
                <span class='badge badge-green'>Active</span>
            </div>
            <div class='tool-status-row'>
                <span>🔍 Web Search</span>
                <span class='badge badge-green'>Active</span>
            </div>
            <div class='tool-status-row'>
                <span>📖 Wikipedia</span>
                <span class='badge badge-green'>Active</span>
            </div>
            <div class='tool-status-row'>
                <span>📄 PDF Reader</span>
                <span class='badge {pdf_badge_class}'>{pdf_active}</span>
            </div>
            <div class='tool-status-row'>
                <span>📊 CSV Analyzer</span>
                <span class='badge {csv_badge_class}'>{csv_active}</span>
            </div>
            <div class='tool-status-row'>
                <span>🗄️ SQLite DB</span>
                <span class='badge {db_badge_class}'>{db_active}</span>
            </div>
            <div class='tool-status-row'>
                <span>💻 Python Executor</span>
                <span class='badge badge-green'>Active</span>
            </div>
        </div>
        """,
        unsafe_allow_html=True
    )
    
    st.markdown("<div style='margin-top: 20px;'></div>", unsafe_allow_html=True)
    if st.button("🗑️ Clear Chat History", use_container_width=True):
        st.session_state.chat_history = []
        st.session_state.uploaded_pdf = None
        st.session_state.uploaded_csv = None
        st.session_state.uploaded_db = None
        # Clean uploads directory
        for file in UPLOADS_DIR.glob("*"):
            try:
                file.unlink()
            except Exception:
                pass
        st.rerun()

# ========================================================
# MAIN PANEL
# ========================================================

# Custom Branding / Theme toggle header
head_left, head_right = st.columns([10, 2])
with head_left:
    st.markdown(
        f"""
        <div class="brand-header">
            <div class="brand-title">AI Multi-Tool Agent</div>
            <div class="brand-subtitle">
                An advanced reasoning-based agent equipped with 7 core tools.
                Upload your files in the sidebar and chat. The agent will autonomously decide when to use a tool.
            </div>
        </div>
        """,
        unsafe_allow_html=True
    )
with head_right:
    theme_label = "☀️ Light Mode" if IS_DARK else "🌙 Dark Mode"
    st.button(theme_label, on_click=toggle_theme, use_container_width=True)

# Render Chat History
for message in st.session_state.chat_history:
    with st.chat_message(message["role"]):
        if message["role"] == "assistant" and "tools" in message and message["tools"]:
            badges_html = " ".join([f'<span class="badge badge-blue">{t}</span>' for t in message["tools"]])
            st.markdown(f"<div style='margin-bottom: 10px;'>{badges_html}</div>", unsafe_allow_html=True)
        
        # Display the response text inside a clean card if assistant
        if message["role"] == "assistant":
            st.markdown(f'<div class="response-card">{message["content"]}</div>', unsafe_allow_html=True)
            # Render any generated plot if it is present in uploads and referenced
            if "[PLOT_GENERATED]" in message.get("extra_info", ""):
                plot_file = UPLOADS_DIR / "plot.png"
                if plot_file.exists():
                    st.image(str(plot_file), caption="Generated Visualization", use_column_width=True)
        else:
            st.markdown(message["content"])

# User Chat Input
user_input = st.chat_input("Ask a question, request a calculation, search, or analyze data...")

if user_input:
    # 1. Display User Message
    with st.chat_message("user"):
        st.markdown(user_input)
    st.session_state.chat_history.append({"role": "user", "content": user_input})
    
    # 2. Run Agent and Display Assistant Streaming Response
    with st.chat_message("assistant"):
        # Setup placeholders
        status_placeholder = st.empty()
        badge_placeholder = st.empty()
        content_placeholder = st.empty()
        
        tools_used = []
        plot_generated = False
        final_answer = ""
        
        # Stream response events
        with st.spinner("Agent is reasoning..."):
            for event in run_agent_stream(
                query=user_input,
                chat_history=st.session_state.chat_history[:-1], # exclude current query
                model_name=selected_model,
                temperature=selected_temp
            ):
                if event["type"] == "status":
                    status_placeholder.markdown(f"⏳ *{event['message']}*")
                    
                elif event["type"] == "tool_start":
                    status_placeholder.markdown(f"🔄 *Running `{event['tool']}` tool with input:* `{event['input']}`...")
                    
                elif event["type"] == "tool_end":
                    tool_name = event["tool"]
                    tool_output = event["output"]
                    if tool_name not in tools_used:
                        tools_used.append(tool_name)
                    
                    # Display the execution result inside a small expander
                    with st.expander(f"📂 Tool Result: {tool_name}", expanded=False):
                        if "[PLOT_GENERATED]" in tool_output:
                            plot_generated = True
                        st.code(tool_output)
                        
                elif event["type"] == "final_output":
                    final_answer = event["output"]
                    # Render tools badges
                    if tools_used:
                        badges_html = " ".join([f'<span class="badge badge-blue">{t}</span>' for t in tools_used])
                        badge_placeholder.markdown(f'<div style="margin-bottom: 10px;">{badges_html}</div>', unsafe_allow_html=True)
                    
                    content_placeholder.markdown(f'<div class="response-card">{final_answer}</div>', unsafe_allow_html=True)
                    status_placeholder.empty()
                    
                elif event["type"] == "error":
                    status_placeholder.empty()
                    st.error(event["message"])
                    final_answer = f"Error: {event['message']}"
        
        # Display plot if generated in Python executor tool
        extra_info = ""
        if plot_generated:
            plot_file = UPLOADS_DIR / "plot.png"
            if plot_file.exists():
                st.image(str(plot_file), caption="Generated Visualization", use_column_width=True)
                extra_info = "[PLOT_GENERATED]"
                
        # Append response to chat history
        st.session_state.chat_history.append({
            "role": "assistant",
            "content": final_answer,
            "tools": tools_used,
            "extra_info": extra_info
        })

# ========================================================
# FOOTER
# ========================================================
st.markdown(
    """
    <div class="footer">
        <p>AI Multi-Tool Agent • Engineered with LangChain & Streamlit • © 2026</p>
    </div>
    """,
    unsafe_allow_html=True
)
