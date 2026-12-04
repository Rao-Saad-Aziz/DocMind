"""Cortex DocMind: ask your documents a question. Run: streamlit run app/demo.py"""
import os, re, html, hmac, importlib, traceback
import streamlit as st
import core
importlib.reload(core)

st.set_page_config(page_title="Cortex DocMind", page_icon="📄", layout="wide")

st.markdown("""<style>
:root {
  --dm-navy:#0f2742; --dm-navy-2:#1d4ed8; --dm-blue:#2563eb; --dm-teal:#0f9d8a;
  --dm-amber:#d97706; --dm-rose:#e11d48; --dm-text:#0f172a; --dm-muted:#5b6b82;
  --dm-border:#dbe4f0; --dm-soft:#f5f8fd;
}
html, body, .stApp, [data-testid="stAppViewContainer"] {
  background:
    radial-gradient(900px 500px at 8% -5%, #e4efff 0%, rgba(228,239,255,0) 60%),
    radial-gradient(800px 450px at 100% 0%, #f0eaff 0%, rgba(240,234,255,0) 55%),
    linear-gradient(180deg, #f7faff 0%, #ffffff 50%) !important;
  background-attachment: fixed !important;
  color: var(--dm-text);
}
[data-testid="stHeader"] {
  background: rgba(247,250,255,.82) !important;
  border-bottom: 1px solid var(--dm-border);
  backdrop-filter: blur(12px);
}
[data-testid="stAppDeployButton"], [data-testid="stMainMenuButton"],
[data-testid="stStatusWidget"] { display:none !important; }
footer { visibility:hidden; }
.block-container { max-width:1000px; padding-top:2.6rem; padding-bottom:5rem; }

/* typography */
h1, h2, h3, h4 { color:var(--dm-navy); letter-spacing:-.02em; font-weight:700; }
a { color:var(--dm-blue); }
code {
  background:#f1f5f9; color:#0f172a; border:1px solid #e2e8f0;
  border-radius:6px; padding:.12rem .4rem;
}
mark { background:#fff3bf; color:#111827; padding:0 3px; border-radius:4px; }

/* buttons */
.stButton > button, [data-testid="stBaseButton-secondary"] {
  border-radius:10px; border:1px solid var(--dm-border); background:#fff;
  color:var(--dm-navy); font-weight:600; box-shadow:0 1px 2px rgba(16,24,40,.04);
  transition:all .15s ease;
}
.stButton > button:hover, [data-testid="stBaseButton-secondary"]:hover {
  border-color:var(--dm-blue); color:var(--dm-blue); background:#f5f9ff;
  box-shadow:0 4px 12px rgba(37,99,235,.12);
}
[data-testid="stBaseButton-primary"], [data-testid="stBaseButton-primaryFormSubmit"],
.stButton > button[kind="primary"] {
  background:linear-gradient(135deg,#17324d 0%,#1d4ed8 100%) !important;
  color:#fff !important; border:1px solid transparent !important;
  box-shadow:0 6px 18px rgba(29,78,216,.25) !important;
}
[data-testid="stBaseButton-primary"] *, [data-testid="stBaseButton-primaryFormSubmit"] *,
.stButton > button[kind="primary"] * { color:#fff !important; fill:#fff !important; }
[data-testid="stBaseButton-primary"]:hover, [data-testid="stBaseButton-primaryFormSubmit"]:hover {
  filter:brightness(1.06);
}

/* inputs */
[data-baseweb="input"] > div, [data-baseweb="select"] > div,
.stTextInput input, .stTextArea textarea {
  border-radius:10px !important; border-color:var(--dm-border) !important; background:#fff !important;
}
[data-baseweb="input"] > div:focus-within, [data-baseweb="select"] > div:focus-within {
  border-color:var(--dm-blue) !important; box-shadow:0 0 0 3px rgba(37,99,235,.14) !important;
}

/* ============ dark sidebar ============ */
[data-testid="stSidebar"] {
  background:
    radial-gradient(500px 260px at 0% 0%, rgba(37,99,235,.32), transparent 65%),
    linear-gradient(180deg,#0b1f37 0%,#123252 55%,#173f66 100%) !important;
  border-right:1px solid rgba(255,255,255,.08);
}
[data-testid="stSidebarUserContent"] { padding-top:1.2rem; }
[data-testid="stSidebar"] h1, [data-testid="stSidebar"] h2, [data-testid="stSidebar"] h3 {
  color:#fff !important;
}
[data-testid="stSidebar"] .stMarkdown p, [data-testid="stSidebar"] .stMarkdown li,
[data-testid="stSidebar"] label, [data-testid="stSidebar"] .stCaptionContainer,
[data-testid="stSidebar"] .stCaptionContainer p { color:#d6e4f5 !important; }
[data-testid="stSidebar"] hr { margin:.8rem 0; border-color:rgba(255,255,255,.12); }

[data-testid="stSidebar"] .stButton > button,
[data-testid="stSidebar"] [data-testid="stBaseButton-secondary"],
[data-testid="stSidebar"] [data-testid="stFormSubmitButton"] button {
  background:rgba(255,255,255,.08) !important; color:#eaf2fb !important;
  border:1px solid rgba(255,255,255,.18) !important; box-shadow:none !important;
}
[data-testid="stSidebar"] .stButton > button *,
[data-testid="stSidebar"] [data-testid="stBaseButton-secondary"] *,
[data-testid="stSidebar"] [data-testid="stFormSubmitButton"] button * {
  color:#eaf2fb !important; fill:#eaf2fb !important;
}
[data-testid="stSidebar"] .stButton > button:hover,
[data-testid="stSidebar"] [data-testid="stBaseButton-secondary"]:hover {
  background:rgba(255,255,255,.16) !important; border-color:rgba(255,255,255,.32) !important;
}
[data-testid="stSidebar"] [data-testid="stBaseButton-primary"],
[data-testid="stSidebar"] [data-testid="stBaseButton-primaryFormSubmit"] {
  background:linear-gradient(135deg,#2563eb,#0f9d8a) !important;
  border-color:transparent !important; color:#fff !important;
}
[data-testid="stSidebar"] [data-testid="stBaseButton-primary"] *,
[data-testid="stSidebar"] [data-testid="stBaseButton-primaryFormSubmit"] * {
  color:#fff !important; fill:#fff !important;
}
/* sidebar widgets: dark surfaces, never white */
[data-testid="stSidebar"] [data-testid="stTextInputRootElement"],
[data-testid="stSidebar"] [data-testid="stSelectbox"] [role="group"] {
  background:rgba(255,255,255,.09) !important;
  border:1px solid rgba(255,255,255,.22) !important;
  border-radius:10px !important;
}
[data-testid="stSidebar"] [data-testid="stTextInputField"],
[data-testid="stSidebar"] [data-testid="stSelectbox"] input {
  background:transparent !important; color:#eaf2fb !important;
}
[data-testid="stSidebar"] [data-testid="stTextInputField"]::placeholder { color:#93a9c4 !important; }
[data-testid="stSidebar"] [data-testid="stTextInputRootElement"] button,
[data-testid="stSidebar"] [data-testid="stSelectbox"] button { color:#cfe0f3 !important; }
[data-testid="stSidebar"] [data-testid="stTextInputRootElement"] svg,
[data-testid="stSidebar"] [data-testid="stSelectbox"] svg { fill:#cfe0f3 !important; }
[data-testid="stSidebar"] [data-testid="stTextInputRootElement"]:focus-within,
[data-testid="stSidebar"] [data-testid="stSelectbox"] [role="group"]:focus-within {
  border-color:#5ea0ff !important; box-shadow:0 0 0 3px rgba(94,160,255,.22) !important;
}

/* sidebar panels (expanders) */
[data-testid="stSidebar"] [data-testid="stExpander"] {
  background:rgba(255,255,255,.05) !important;
  border:1px solid rgba(255,255,255,.14) !important; border-radius:12px !important;
  overflow:hidden;
}
[data-testid="stSidebar"] [data-testid="stExpander"] summary {
  background:rgba(255,255,255,.07) !important; border-radius:10px !important;
  transition:background .15s ease;
}
[data-testid="stSidebar"] [data-testid="stExpander"] summary:hover {
  background:rgba(255,255,255,.14) !important;
}
[data-testid="stSidebar"] [data-testid="stExpander"] summary,
[data-testid="stSidebar"] [data-testid="stExpander"] summary * {
  color:#eaf2fb !important; fill:#eaf2fb !important;
}
/* open panel gets a clear blue/teal tint instead of white */
[data-testid="stSidebar"] details[open] > summary {
  background:linear-gradient(135deg, rgba(37,99,235,.62), rgba(15,157,138,.42)) !important;
  border-radius:10px 10px 0 0 !important;
}
[data-testid="stSidebar"] details[open] > summary:hover {
  filter:brightness(1.1);
}
[data-testid="stSidebar"] details[open] {
  background:linear-gradient(180deg, rgba(37,99,235,.16), rgba(15,157,138,.08)) !important;
  border-color:rgba(94,160,255,.5) !important;
  box-shadow:0 10px 26px rgba(0,0,0,.22);
}
[data-testid="stSidebar"] details[open] > summary + div,
[data-testid="stSidebar"] details[open] [data-testid="stExpanderDetails"] {
  background:transparent !important;
}

/* switch-role form: blue card, never white */
[data-testid="stSidebar"] [data-testid="stForm"] {
  background:linear-gradient(160deg, rgba(37,99,235,.34), rgba(15,157,138,.18)) !important;
  border:1px solid rgba(94,160,255,.45) !important;
  border-radius:12px !important; padding:.8rem .75rem !important;
  box-shadow:0 8px 20px rgba(0,0,0,.18);
}
[data-testid="stSidebar"] [data-testid="stForm"] label,
[data-testid="stSidebar"] [data-testid="stForm"] .stMarkdown p { color:#dbe9fb !important; }

/* file uploader inside the dark sidebar */
[data-testid="stSidebar"] [data-testid="stFileUploaderDropzone"] {
  background:rgba(255,255,255,.06) !important;
  border:1px dashed rgba(255,255,255,.35) !important; border-radius:10px !important;
}
[data-testid="stSidebar"] [data-testid="stFileUploaderDropzone"] * { color:#d6e4f5 !important; }
[data-testid="stSidebar"] [data-testid="stFileUploaderDropzone"] button {
  background:rgba(255,255,255,.14) !important; color:#fff !important;
  border:1px solid rgba(255,255,255,.32) !important;
}
[data-testid="stSidebar"] [data-testid="stFileUploaderFile"] {
  background:rgba(255,255,255,.08) !important; border:1px solid rgba(255,255,255,.18) !important;
}
[data-testid="stSidebar"] [data-testid="stFileUploaderFile"] * { color:#eaf2fb !important; }
[data-testid="stSidebar"] [data-testid="stAlert"] * { color:#0f172a !important; }

/* dropdown menus (role selector, access level) */
[role="listbox"] {
  background:#0e2a47 !important; color:#eaf2fb !important;
  border:1px solid rgba(255,255,255,.18) !important; border-radius:12px !important;
}
[role="listbox"] [role="option"] { color:#eaf2fb !important; }
[role="listbox"] [role="option"]:hover,
[role="listbox"] [role="option"][aria-selected="true"] {
  background:linear-gradient(135deg, rgba(37,99,235,.65), rgba(15,157,138,.45)) !important;
  color:#fff !important;
}
div:has(> [role="listbox"]) {
  background:#0e2a47 !important; border-radius:12px !important;
  box-shadow:0 14px 34px rgba(0,0,0,.32) !important;
}

/* sidebar building blocks */
.dm-brand { display:flex; align-items:center; gap:.7rem; margin-bottom:1rem; }
.dm-brand-mark {
  width:42px; height:42px; border-radius:12px; flex:0 0 42px;
  display:flex; align-items:center; justify-content:center;
  background:linear-gradient(135deg,#2563eb,#0f9d8a); color:#fff;
  font-weight:800; letter-spacing:.02em; box-shadow:0 8px 18px rgba(37,99,235,.35);
}
.dm-brand-name { color:#fff; font-size:1.12rem; font-weight:700; line-height:1.1; }
.dm-brand-sub { color:#a9c1da; font-size:.72rem; margin-top:.1rem; }
.dm-user-card {
  display:flex; align-items:center; gap:.65rem; padding:.62rem .7rem;
  border-radius:12px; background:rgba(255,255,255,.07);
  border:1px solid rgba(255,255,255,.12); margin-bottom:.4rem;
}
.dm-avatar {
  width:34px; height:34px; border-radius:50%; display:flex; align-items:center;
  justify-content:center; background:linear-gradient(135deg,#0f9d8a,#2563eb);
  color:#fff; font-weight:700; font-size:.9rem;
}
.dm-user-name { color:#fff; font-weight:600; font-size:.9rem; line-height:1.1; }
.dm-user-sub { color:#a9c1da; font-size:.72rem; }
.dm-side-label {
  color:#8fb0d0; font-size:.66rem; font-weight:700; letter-spacing:.16em;
  text-transform:uppercase; margin:1rem 0 .35rem;
}
.dm-level {
  display:inline-block; margin:0 .25rem .25rem 0; padding:.14rem .45rem;
  border-radius:999px; font-size:.68rem; font-weight:700; text-transform:capitalize;
}
.dm-level.public { color:#7de3d2; background:rgba(15,157,138,.18); border:1px solid rgba(15,157,138,.35); }
.dm-level.internal { color:#9cc4ff; background:rgba(37,99,235,.18); border:1px solid rgba(37,99,235,.35); }
.dm-level.confidential { color:#ffa8ba; background:rgba(225,29,72,.16); border:1px solid rgba(225,29,72,.35); }
.dm-doc {
  display:flex; align-items:center; justify-content:space-between; gap:.5rem;
  padding:.42rem 0; border-bottom:1px solid rgba(255,255,255,.08);
}
.dm-doc:last-child { border-bottom:none; }
.dm-doc-name { color:#e6eef9; font-size:.79rem; line-height:1.25; overflow-wrap:anywhere; }
.dm-doc-tag {
  flex:0 0 auto; padding:.1rem .4rem; border-radius:999px;
  font-size:.62rem; font-weight:700; text-transform:capitalize;
}
.dm-doc-tag.public { color:#7de3d2; background:rgba(15,157,138,.18); }
.dm-doc-tag.internal { color:#9cc4ff; background:rgba(37,99,235,.18); }
.dm-doc-tag.confidential { color:#ffa8ba; background:rgba(225,29,72,.16); }
.dm-dot { display:inline-block; width:8px; height:8px; border-radius:50%; margin-right:.35rem; }
.dm-dot.ok { background:#34d399; box-shadow:0 0 0 3px rgba(52,211,153,.15); }
.dm-dot.bad { background:#f87171; box-shadow:0 0 0 3px rgba(248,113,113,.15); }
.dm-index-row { color:#d6e4f5; font-size:.8rem; margin-bottom:.3rem; }

/* ============ main area ============ */
.dm-main-hero {
  display:flex; align-items:flex-start; justify-content:space-between; gap:1rem;
  padding:1.35rem 1.5rem; margin-bottom:1.15rem; border-radius:18px;
  background:linear-gradient(135deg,#eef5ff 0%,#f4f0ff 55%,#eefaf8 100%);
  border:1px solid var(--dm-border); box-shadow:0 10px 28px rgba(15,39,66,.06);
}
.dm-main-hero h1 { margin:.1rem 0 .35rem; font-size:2rem; }
.dm-main-hero p { margin:0; color:#475569; max-width:650px; line-height:1.5; }
.dm-access-chip {
  flex:0 0 auto; padding:.38rem .72rem; border-radius:999px;
  background:linear-gradient(135deg,#17324d,#1d4ed8); color:#fff;
  font-size:.74rem; font-weight:600; box-shadow:0 6px 16px rgba(29,78,216,.25);
}
.dm-eyebrow {
  color:var(--dm-blue); font-size:.7rem; font-weight:800;
  letter-spacing:.15em; text-transform:uppercase; margin-bottom:.25rem;
}
.dm-subtitle { color:var(--dm-muted); margin-top:-.35rem; margin-bottom:1.4rem; }

.dm-steps { display:grid; grid-template-columns:repeat(3,1fr); gap:.85rem; margin:1rem 0 1.35rem; }
.dm-step {
  background:#fff; border:1px solid var(--dm-border); border-top:3px solid var(--step);
  border-radius:14px; padding:1rem 1.05rem; box-shadow:0 6px 18px rgba(15,39,66,.05);
}
.dm-step .num {
  width:27px; height:27px; border-radius:8px; display:flex; align-items:center;
  justify-content:center; background:var(--step-bg); color:var(--step);
  font-weight:800; font-size:.78rem; margin-bottom:.55rem;
}
.dm-step h3 { font-size:.95rem; margin:0 0 .25rem; }
.dm-step p { font-size:.8rem; color:var(--dm-muted); margin:0; line-height:1.45; }
.step-blue { --step:#2563eb; --step-bg:#e8f0ff; }
.step-teal { --step:#0f9d8a; --step-bg:#e6f7f4; }
.step-amber { --step:#d97706; --step-bg:#fff4e0; }

/* login */
.dm-hero { text-align:center; padding:2.2rem 0 1.1rem; }
.dm-logo {
  width:62px; height:62px; margin:0 auto 1rem; border-radius:18px;
  display:flex; align-items:center; justify-content:center;
  background:linear-gradient(135deg,#17324d,#2563eb 60%,#0f9d8a);
  color:#fff; font-weight:800; font-size:1.15rem; letter-spacing:.02em;
  box-shadow:0 12px 26px rgba(37,99,235,.3);
}
.dm-hero h1 { margin:0 0 .45rem; font-size:2rem; font-weight:700; }
.dm-hero p { margin:0 auto; max-width:540px; color:var(--dm-muted); font-size:.98rem; line-height:1.5; }
.dm-points { display:flex; justify-content:center; flex-wrap:wrap; gap:.45rem; margin:.95rem 0 0; }
.dm-point {
  font-size:.73rem; color:#475569; background:#fff; border:1px solid var(--dm-border);
  padding:.22rem .58rem; border-radius:999px;
}
[data-testid="stMainBlockContainer"] [data-testid="stVerticalBlock"]:has(> [data-testid="stLayoutWrapper"] > [data-testid="stForm"]) {
  width:100% !important; max-width:470px !important; margin:0 auto !important;
  padding:22px 24px !important; border-radius:16px !important;
  border:1px solid var(--dm-border) !important; border-top:3px solid var(--dm-blue) !important;
  background:#fff !important; box-shadow:0 16px 40px rgba(15,39,66,.08);
}
[data-testid="stForm"] { border:none !important; padding:0 !important; background:transparent !important; }

/* chat */
[data-testid="stChatMessage"] {
  background:#fff; border:1px solid var(--dm-border); border-left:3px solid #dbe4f0;
  border-radius:14px; padding:.95rem 1.05rem; box-shadow:0 2px 8px rgba(15,39,66,.04);
  margin-bottom:.65rem;
}
[data-testid="stChatMessage"]:has([data-testid="stChatMessageAvatarUser"]) {
  background:#f7faff; border-left-color:var(--dm-blue);
}
[data-testid="stChatInput"] {
  border:1px solid var(--dm-border); border-radius:14px; background:#fff;
  box-shadow:0 10px 28px rgba(15,39,66,.08);
}
[data-testid="stChatInput"] textarea { background:transparent !important; }
[data-testid="stChatInputSubmitButton"], [data-testid="stChatInput"] button {
  background:linear-gradient(135deg,#17324d,#1d4ed8) !important; color:#fff !important;
  border:1px solid transparent !important; border-radius:10px !important;
}
[data-testid="stChatInputSubmitButton"]:hover, [data-testid="stChatInput"] button:hover { filter:brightness(1.08); }
[data-testid="stChatInputSubmitButton"] svg, [data-testid="stChatInput"] button svg {
  fill:#fff !important; color:#fff !important;
}

/* expanders + alerts */
[data-testid="stExpander"] {
  border:1px solid var(--dm-border); border-radius:10px; background:#fff; overflow:hidden;
}
[data-testid="stExpander"] summary { font-weight:600; color:var(--dm-navy); }
[data-testid="stAlert"] { border-radius:10px; }

@media (max-width: 900px) {
  .dm-steps { grid-template-columns:1fr; }
  .dm-main-hero { flex-direction:column; }
  .dm-access-chip { align-self:flex-start; }
}
</style>""", unsafe_allow_html=True)

# ---------- index documents once per browser session ----------
if "index_report" not in st.session_state:
    try:
        with st.spinner("Indexing documents..."):
            st.session_state.index_report = core.seed()
    except Exception as e:
        st.session_state.index_report = {
            "started": "-", "finished": "-", "new": [], "skipped": [], "removed": [],
            "errors": [{"file": "startup", "error": f"{type(e).__name__}: {e}",
                        "traceback": traceback.format_exc()}],
            "warnings": [], "pages_without_text": 0, "documents": 0, "chunks": 0,
        }
report = st.session_state.index_report
try:
    counts = core.index_status()
except Exception:
    counts = {"documents": report.get("documents", 0), "chunks": report.get("chunks", 0)}

EXAMPLES = [("Casual leaves", "How many casual leaves do employees get?"),
            ("Notice period", "What is the notice period for resignation?"),
            ("Overtime approval", "Who approves overtime?")]


# ---------------- authentication ----------------
def authenticate_role(target_role, password):
    """Verify target_role password, reset session chat/upload state, and activate the role."""
    if not core.verify_role_password(target_role, password):
        return False
    st.session_state.auth_role = target_role
    st.session_state.role = target_role
    st.session_state.messages = []
    st.session_state.can_upload = False
    st.session_state._sync_role_selector = True
    return True


auth_role = st.session_state.get("auth_role")
if auth_role not in core.ROLES:
    st.markdown(
        f"""
        <div class="dm-hero">
          <div class="dm-logo">DM</div>
          <h1>Cortex DocMind</h1>
          <p>Ask questions across your company documents. Every answer is backed by
             the exact document and page it came from.</p>
          <div class="dm-points">
            <span class="dm-point">{counts['documents']} documents ready</span>
            <span class="dm-point">Cited answers</span>
            <span class="dm-point">Role-based access</span>
            <span class="dm-point">Your files stay private</span>
          </div>
        </div>
        """,
        unsafe_allow_html=True,
    )
    with st.container(border=True):
        st.markdown('<div class="dm-eyebrow">Secure access</div>', unsafe_allow_html=True)
        with st.form("login_form", clear_on_submit=True):
            login_role = st.selectbox("Role", core.ROLES, format_func=lambda r: r.title())
            login_pw = st.text_input("Password", type="password", placeholder="Enter your password")
            if st.form_submit_button("Sign in", use_container_width=True, type="primary"):
                if authenticate_role(login_role, login_pw):
                    st.rerun()
                else:
                    st.error(f"Wrong password for '{login_role}'.")
        st.caption("Role-based access · Confidential documents stay hidden from unauthorized roles. "
                   "Demo passwords are listed in the README.")
    st.stop()

role = auth_role
if st.session_state.pop("_sync_role_selector", False) or st.session_state.get("role_selector") not in core.ROLES:
    st.session_state.role_selector = role

flash = st.session_state.pop("flash", None)


# ---------------- sidebar ----------------
with st.sidebar:
    st.markdown(
        f"""
        <div class="dm-brand">
          <div class="dm-brand-mark">DM</div>
          <div>
            <div class="dm-brand-name">DocMind</div>
            <div class="dm-brand-sub">Company knowledge assistant</div>
          </div>
        </div>
        <div class="dm-user-card">
          <div class="dm-avatar">{html.escape(role[0].upper())}</div>
          <div>
            <div class="dm-user-name">{html.escape(role.title())}</div>
            <div class="dm-user-sub">Signed in</div>
          </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    st.markdown('<div class="dm-side-label">Account</div>', unsafe_allow_html=True)
    selected_role = st.selectbox("Switch role", core.ROLES, key="role_selector",
                                 format_func=lambda r: r.title(),
                                 help="Switching to another role requires that role's password.")
    if selected_role != role:
        st.warning(f"Password required to switch to **{selected_role}**.")
        with st.form("switch_role_form", clear_on_submit=True):
            switch_pw = st.text_input(f"Password for {selected_role}", type="password")
            if st.form_submit_button("Unlock role", use_container_width=True):
                if authenticate_role(selected_role, switch_pw):
                    st.rerun()
                else:
                    st.error(f"Wrong password for '{selected_role}'.")

    if role == "admin":
        with st.expander("Change role passwords", expanded=False):
            st.caption("As admin you can set a new password for any role. "
                       "Passwords are saved hashed in the app database.")
            pw_role = st.selectbox("Role", core.ROLES, key="pw_role",
                                   format_func=lambda r: r.title())
            if core.has_custom_password(pw_role):
                st.caption(f"{pw_role.title()} currently uses a custom password.")
            else:
                st.caption(f"{pw_role.title()} currently uses the default / Secrets password.")
            with st.form("change_role_password_form", clear_on_submit=True):
                new_pw = st.text_input("New password", type="password", key="pw_new")
                confirm_pw = st.text_input("Confirm new password", type="password", key="pw_confirm")
                if st.form_submit_button("Update password", use_container_width=True, type="primary"):
                    if len(new_pw) < 4:
                        st.error("Password must be at least 4 characters.")
                    elif new_pw != confirm_pw:
                        st.error("The two passwords do not match.")
                    else:
                        try:
                            core.set_role_password(pw_role, new_pw)
                            st.session_state.flash = {
                                "type": "success",
                                "text": f"Password for {pw_role.title()} updated.",
                            }
                            st.rerun()
                        except Exception as e:
                            st.error(f"Could not update password: {type(e).__name__}: {e}")
            if core.has_custom_password(pw_role):
                if st.button("Reset to default / Secrets password", use_container_width=True,
                             key="pw_reset",
                             help="Removes the custom password and restores the default/Secrets one."):
                    core.reset_role_password(pw_role)
                    st.session_state.flash = {
                        "type": "success",
                        "text": f"{pw_role.title()} password reset to the default / Secrets password.",
                    }
                    st.rerun()
            st.caption("Note: passwords are stored in data/docmind.db. On hosts with an ephemeral "
                       "disk (for example Streamlit Community Cloud) they may reset after a reboot.")

    st.markdown('<div class="dm-side-label">Documents</div>', unsafe_allow_html=True)
    levels = [a for a, allowed in core.ACCESS.items() if role in allowed]
    st.markdown("".join(f'<span class="dm-level {a}">{a}</span>' for a in levels), unsafe_allow_html=True)

    docs = core.visible_docs(role)
    if docs:
        for d in docs:
            st.markdown(
                f'<div class="dm-doc"><span class="dm-doc-name">{html.escape(d["name"])}</span>'
                f'<span class="dm-doc-tag {d["access"]}">{d["access"]}</span></div>',
                unsafe_allow_html=True,
            )
    else:
        st.caption("No documents are available for this role yet.")

    with st.expander("Upload a document", expanded=False):
        password = core.get_secret("UPLOAD_PASSWORD")
        if not st.session_state.get("can_upload"):
            st.caption(f"Admin password required · {core.UPLOAD_LABEL}")
        if not password:
            st.info("Uploading is switched off. Add UPLOAD_PASSWORD in the app's Secrets to enable it.")
        elif not st.session_state.get("can_upload"):
            typed = st.text_input("Admin password", type="password", key="upload_pw")
            if typed:
                if hmac.compare_digest(typed.encode(), password.encode()):
                    st.session_state.can_upload = True
                    st.rerun()
                st.error("Wrong password.")
        else:
            if not core.ocr_available():
                st.warning("Image OCR is off on this computer: PNG/JPG files will be saved, "
                           "but their text cannot be read. Install Tesseract OCR "
                           "(winget install UB-Mannheim.TesseractOCR) and restart the app.")
            f = st.file_uploader("Choose a file", type=core.UPLOAD_TYPES, key="upload_file",
                                 help=f"Supported: {core.UPLOAD_LABEL}.")
            dept = st.text_input("Department", "HR", key="upload_dept",
                                 help="Used to group the document in the index.")
            access = st.selectbox("Who can read it?", list(core.ACCESS), key="upload_access",
                                  format_func=lambda a: a.title(),
                                  help="public = everyone · internal = staff and above · confidential = HR/admin only")
            if f and st.button("Index document", use_container_width=True, type="primary",
                               help="Saves the file and adds it to the search index."):
                if os.path.basename(f.name).lower() == "metadata.json":
                    st.error("The name 'metadata.json' is reserved for app settings. Please rename the file.")
                else:
                    try:
                        os.makedirs(core.DOCS_DIR, exist_ok=True)
                        path = os.path.join(core.DOCS_DIR, os.path.basename(f.name))
                        with open(path, "wb") as fh:
                            fh.write(f.getvalue())
                        with st.spinner("Reading and indexing the document..."):
                            result = core.add_file(path, dept, access)
                            st.session_state.index_report = core.seed()
                        if result["chunks"]:
                            st.session_state.flash = {"type": "success",
                                                      "text": f"Indexed {result['chunks']} chunks from {result['file']}."}
                        else:
                            extra = (" OCR (Tesseract) is not installed on this computer."
                                     if not core.ocr_available() else "")
                            st.session_state.flash = {"type": "warning",
                                                      "text": f"{result['file']} was saved, but no readable text was found.{extra}"}
                        st.rerun()
                    except Exception as e:
                        st.error(f"Could not index **{f.name}**: {type(e).__name__}: {e}")
                        st.code("\n".join(traceback.format_exc().strip().splitlines()[-12:]), language="text")
            if st.button("Lock uploads", use_container_width=True,
                         help="Ask for the admin password again before the next upload."):
                st.session_state.can_upload = False
                st.rerun()

            st.divider()
            st.markdown('<div class="dm-side-label">Manage documents</div>', unsafe_allow_html=True)
            uploaded = core.all_docs()
            if not uploaded:
                st.caption("No documents have been added yet.")
            else:
                st.caption(f"{len(uploaded)} document(s) in the index. Deleting removes the "
                           "file, its stored permissions and its search entries.")
                names = [d["name"] for d in uploaded]
                with st.form("delete_document_form", clear_on_submit=True):
                    target = st.selectbox("Document to delete", names,
                                          help="Pick a document that is already uploaded.")
                    picked = next((d for d in uploaded if d["name"] == target), None)
                    if picked:
                        st.caption(f"{picked['department']} · {picked['access']} access")
                    confirm = st.checkbox("Yes, permanently delete this document.")
                    if st.form_submit_button("Delete document", use_container_width=True):
                        if not confirm:
                            st.warning("Tick the confirmation box before deleting.")
                        else:
                            try:
                                result = core.delete_file(target)
                                st.session_state.index_report = core.seed()
                                st.session_state.flash = {
                                    "type": "success",
                                    "text": f"Deleted {result['file']} from the index and disk.",
                                }
                                st.rerun()
                            except Exception as e:
                                st.error(f"Could not delete **{target}**: {type(e).__name__}: {e}")
                                st.code("\n".join(traceback.format_exc().strip().splitlines()[-12:]),
                                        language="text")

    st.markdown('<div class="dm-side-label">System</div>', unsafe_allow_html=True)
    healthy = not report.get("errors")
    st.markdown(
        f'<div class="dm-index-row"><span class="dm-dot {"ok" if healthy else "bad"}"></span>'
        f'<b>{counts["documents"]}</b> documents · <b>{counts["chunks"]}</b> chunks indexed</div>',
        unsafe_allow_html=True,
    )
    with st.expander("Document indexing", expanded=bool(report.get("errors"))):
        if report.get("errors"):
            st.error(f"{len(report['errors'])} file(s) failed to index")
            for err in report["errors"]:
                st.markdown(f"**{err['file']}**")
                st.code(err["error"], language="text")
                tb = "\n".join(err.get("traceback", "").strip().splitlines()[-12:])
                if tb:
                    st.code(tb, language="text")
        else:
            st.success("All documents indexed successfully.")
        if report.get("new"):
            st.caption("New this run: " + ", ".join(x["file"] for x in report["new"]))
        if report.get("skipped"):
            st.caption(f"Already indexed: {len(report['skipped'])} file(s)")
        if report.get("removed"):
            st.caption("Removed from index: " + ", ".join(report["removed"]))
        if report.get("pages_without_text"):
            st.warning(f"{report['pages_without_text']} page(s) had no readable text.")
        if report.get("warnings"):
            st.caption(f"{len(report['warnings'])} warning(s)")
            st.code("\n".join(report["warnings"][:6]), language="text")
        st.caption(f"Last checked: {report.get('started', '-')}")
        if st.button("Rebuild index", use_container_width=True,
                     help="Re-reads every file in data/docs and refreshes the search database."):
            try:
                with st.spinner("Rebuilding the document index..."):
                    st.session_state.index_report = core.seed(force=True)
                    st.session_state.flash = "Document index rebuilt."
                st.rerun()
            except Exception as e:
                st.error(f"Rebuild failed: {type(e).__name__}: {e}")
                st.code("\n".join(traceback.format_exc().strip().splitlines()[-12:]), language="text")

    if st.button("Check AI connection", use_container_width=True,
                 help="Tests the AI API key used to write answers (Groq / OpenRouter)."):
        st.info(core.check_llm())

    st.markdown('<div class="dm-side-label">Session</div>', unsafe_allow_html=True)
    if st.button("Clear chat", use_container_width=True,
                 help="Removes the current conversation from this screen."):
        st.session_state.messages = []
        st.rerun()
    if st.button("Logout", use_container_width=True, help="Sign out of this role."):
        st.session_state.pop("auth_role", None)
        st.session_state.pop("role", None)
        st.session_state.messages = []
        st.session_state.can_upload = False
        st.rerun()

# A new role starts a fresh chat, so one role's answers are never shown to another.
if st.session_state.get("role") != role:
    st.session_state.update(role=role, messages=[])
messages = st.session_state.messages


def highlight(text, question):
    text = html.escape(text)                                   # document text is untrusted
    for w in {w for w in re.findall(r"\w+", question) if len(w) > 3}:
        text = re.sub(rf"(?i)\b({re.escape(w)})\b", r"<mark>\1</mark>", text)
    return text


def render(m):
    if m["role"] == "user":
        st.markdown(m["text"])
    elif m["text"] == core.NOT_FOUND:
        st.warning(core.NOT_FOUND)
    else:
        text = getattr(core, "normalize_citations", lambda s: s)(m["text"])
        st.markdown(re.sub(r"[\[【〔]\s*([^\]】〕]+?,\s*p(?:age|\.)?\s*\d+)\s*[\]】〕]",
                           r"`\1`", text, flags=re.IGNORECASE))
        st.caption(f"Sources · {len(m['sources'])} passage(s)")
        for c in m["sources"]:
            with st.expander(f"{c['doc']} · page {c['page']}"):
                st.markdown(highlight(c["text"], m["question"]), unsafe_allow_html=True)


# ---------------- chat ----------------
st.markdown(
    f"""
    <div class="dm-main-hero">
      <div>
        <div class="dm-eyebrow">Knowledge assistant</div>
        <h1>Cortex DocMind</h1>
        <p>Ask a question in plain English. DocMind searches only the documents your role
           can read, then answers with the exact file and page so you can verify it.</p>
      </div>
      <div class="dm-access-chip">{html.escape(role.title())} access</div>
    </div>
    """,
    unsafe_allow_html=True,
)

if flash:
    if isinstance(flash, dict):
        (st.success if flash.get("type") == "success" else st.warning)(flash["text"])
    else:
        st.success(flash)
if report.get("errors"):
    st.error("Some documents could not be indexed. Open **Document indexing** in the sidebar "
             "to see the file name and the exact error.")
if counts["documents"] == 0:
    st.warning("No documents are indexed yet. An admin can upload a PDF or Word file from the sidebar.")

if not messages:
    st.markdown(
        """
        <div class="dm-steps">
          <div class="dm-step step-blue">
            <div class="num">1</div>
            <h3>Ask a question</h3>
            <p>Type naturally, like you would ask a colleague. No special syntax needed.</p>
          </div>
          <div class="dm-step step-teal">
            <div class="num">2</div>
            <h3>We search your documents</h3>
            <p>Only files your role is allowed to read are searched. Nothing else is used.</p>
          </div>
          <div class="dm-step step-amber">
            <div class="num">3</div>
            <h3>Check the citation</h3>
            <p>Every answer shows the document and page. Open the source to verify it.</p>
          </div>
        </div>
        """,
        unsafe_allow_html=True,
    )
    st.markdown('<div class="dm-eyebrow">Example questions</div>', unsafe_allow_html=True)
    for col, (label, q) in zip(st.columns(len(EXAMPLES)), EXAMPLES):
        if col.button(label, use_container_width=True, help=q):
            st.session_state.pending = q
            st.rerun()

for m in messages:
    with st.chat_message(m["role"]):
        render(m)

question = st.chat_input("Ask a question about your documents...") or st.session_state.pop("pending", None)
if question:
    messages.append({"role": "user", "text": question})
    with st.chat_message("user"):
        st.markdown(question)
    with st.chat_message("assistant"):
        with st.spinner("Searching your documents..."):
            try:
                chunks = core.search(question, role)
                text = core.answer(question, chunks)
            except Exception as e:
                messages.pop()                                # drop the unanswered question
                st.error(f"Could not get an answer: {type(e).__name__}: {e}")
                st.code("\n".join(traceback.format_exc().strip().splitlines()[-12:]), language="text")
                st.stop()
        reply = {"role": "assistant", "text": text, "question": question,
                 "sources": [] if text == core.NOT_FOUND else chunks}
        render(reply)
    messages.append(reply)
