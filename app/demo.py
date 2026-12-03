"""Cortex DocMind: ask your documents a question. Run: streamlit run app/demo.py"""
import os, re, html, hmac, importlib
import streamlit as st
import core
importlib.reload(core)

st.set_page_config(page_title="Cortex DocMind", page_icon="📄", layout="wide")
st.markdown("""<style>
:root {
  --dm-navy:#17324d; --dm-navy-2:#1f4e79; --dm-text:#111827;
  --dm-muted:#64748b; --dm-border:#e5e7eb; --dm-soft:#f8fafc;
}
html, body, .stApp, [data-testid="stAppViewContainer"] {
  background:#ffffff !important; color:var(--dm-text);
}
[data-testid="stHeader"] {
  background:rgba(255,255,255,.92) !important;
  border-bottom:1px solid var(--dm-border);
  backdrop-filter:blur(10px);
}
[data-testid="stAppDeployButton"], [data-testid="stMainMenuButton"],
[data-testid="stStatusWidget"] {display:none !important;}
footer {visibility:hidden;}
.block-container {max-width:980px; padding-top:3rem; padding-bottom:5rem;}

/* typography */
h1, h2, h3, h4 {color:var(--dm-navy); letter-spacing:-.02em; font-weight:700;}
a {color:var(--dm-navy-2);}
code {
  background:#f1f5f9; color:#0f172a; border:1px solid #e2e8f0;
  border-radius:6px; padding:.12rem .4rem;
}
mark {background:#fff3bf; color:#111827; padding:0 3px; border-radius:4px;}

/* buttons */
.stButton > button, [data-testid="stBaseButton-secondary"] {
  border-radius:9px; border:1px solid var(--dm-border); background:#fff;
  color:var(--dm-navy); font-weight:600; box-shadow:0 1px 2px rgba(16,24,40,.04);
  transition:all .15s ease;
}
.stButton > button:hover, [data-testid="stBaseButton-secondary"]:hover {
  border-color:var(--dm-navy-2); color:var(--dm-navy-2); background:var(--dm-soft);
}
[data-testid="stBaseButton-primary"], [data-testid="stBaseButton-primaryFormSubmit"],
.stButton > button[kind="primary"] {
  background:var(--dm-navy) !important; color:#fff !important;
  border:1px solid var(--dm-navy) !important;
}
[data-testid="stBaseButton-primary"] *, [data-testid="stBaseButton-primaryFormSubmit"] *,
.stButton > button[kind="primary"] * {color:#fff !important; fill:#fff !important;}
[data-testid="stBaseButton-primary"]:hover, [data-testid="stBaseButton-primaryFormSubmit"]:hover {
  background:#10263b !important; border-color:#10263b !important;
}

/* inputs */
[data-baseweb="input"] > div, [data-baseweb="select"] > div,
.stTextInput input, .stTextArea textarea {
  border-radius:9px !important; border-color:var(--dm-border) !important; background:#fff !important;
}
[data-baseweb="input"] > div:focus-within, [data-baseweb="select"] > div:focus-within {
  border-color:var(--dm-navy-2) !important; box-shadow:0 0 0 3px rgba(31,78,121,.12) !important;
}

/* sidebar */
[data-testid="stSidebar"] {
  background:var(--dm-soft) !important; border-right:1px solid var(--dm-border);
}
[data-testid="stSidebarUserContent"] {padding-top:1.4rem;}
[data-testid="stSidebar"] hr {margin:.8rem 0;}

/* chat */
[data-testid="stChatMessage"] {
  background:#fff; border:1px solid var(--dm-border); border-radius:14px;
  padding:.95rem 1.05rem; box-shadow:0 1px 2px rgba(16,24,40,.04); margin-bottom:.65rem;
}
[data-testid="stChatMessage"]:has([data-testid="stChatMessageAvatarUser"]) {background:var(--dm-soft);}
[data-testid="stChatInput"] {
  border:1px solid var(--dm-border); border-radius:14px; background:#fff;
  box-shadow:0 8px 24px rgba(16,24,40,.06);
}
[data-testid="stChatInput"] textarea {background:transparent !important;}
[data-testid="stChatInputSubmitButton"], [data-testid="stChatInput"] button {
  background:var(--dm-navy) !important; color:#fff !important;
  border:1px solid var(--dm-navy) !important; border-radius:10px !important;
}
[data-testid="stChatInputSubmitButton"]:hover, [data-testid="stChatInput"] button:hover {
  background:#10263b !important; border-color:#10263b !important;
}
[data-testid="stChatInputSubmitButton"] svg, [data-testid="stChatInput"] button svg {
  fill:#fff !important; color:#fff !important;
}

/* expanders + alerts */
[data-testid="stExpander"] {
  border:1px solid var(--dm-border); border-radius:10px; background:#fff; overflow:hidden;
}
[data-testid="stExpander"] summary {font-weight:600; color:var(--dm-navy);}
[data-testid="stAlert"] {border-radius:10px;}

/* brand + login */
.dm-hero {text-align:center; padding:2.2rem 0 1.2rem;}
.dm-badge {
  width:58px; height:58px; margin:0 auto 1rem; display:flex; align-items:center;
  justify-content:center; border-radius:16px; font-size:28px;
  background:#eef4fb; border:1px solid #dbe7f3;
}
.dm-hero h1 {margin:0 0 .45rem; font-size:2rem; font-weight:700;}
.dm-hero p {margin:0 auto; max-width:520px; color:var(--dm-muted); font-size:.98rem;}
.dm-eyebrow {
  color:var(--dm-navy-2); font-size:.72rem; font-weight:700;
  letter-spacing:.14em; text-transform:uppercase; margin-bottom:.3rem;
}
.dm-subtitle {color:var(--dm-muted); margin-top:-.35rem; margin-bottom:1.4rem;}
.dm-sidebar-brand {
  display:flex; align-items:center; gap:.5rem; font-size:1.3rem;
  font-weight:700; color:var(--dm-navy); margin-bottom:.15rem;
}
.dm-pill {
  display:inline-block; padding:.32rem .65rem; border-radius:999px;
  background:#e8f5ee; color:#166534; font-size:.78rem; font-weight:600;
}
/* the bordered st.container() that wraps the login form */
[data-testid="stVerticalBlock"]:has(> [data-testid="stLayoutWrapper"] > [data-testid="stForm"]) {
  width:100% !important; max-width:480px !important; margin:0 auto !important;
  padding:22px 24px !important; border-radius:16px !important;
  border-color:var(--dm-border) !important;
  box-shadow:0 10px 30px rgba(16,24,40,.06);
}
[data-testid="stForm"] {border:none !important; padding:0 !important; background:transparent !important;}
</style>""", unsafe_allow_html=True)


@st.cache_resource(show_spinner="First start: reading the documents...")
def startup():
    core.seed()


startup()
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
        """
        <div class="dm-hero">
          <div class="dm-badge">📄</div>
          <h1>Cortex DocMind</h1>
          <p>Ask questions across your company documents. Every answer is backed by
             the exact document and page it came from.</p>
        </div>
        """,
        unsafe_allow_html=True,
    )
    with st.container(border=True):
        st.markdown('<div class="dm-eyebrow">Secure access</div>', unsafe_allow_html=True)
        with st.form("login_form", clear_on_submit=True):
            login_role = st.selectbox("Role", core.ROLES)
            login_pw = st.text_input("Password", type="password", placeholder="Enter your password")
            if st.form_submit_button("Sign in", use_container_width=True, type="primary"):
                if authenticate_role(login_role, login_pw):
                    st.rerun()
                else:
                    st.error(f"Wrong password for '{login_role}'.")
        st.caption("Role-based access · Confidential documents stay hidden from unauthorized roles.")
    st.stop()

role = auth_role
if st.session_state.pop("_sync_role_selector", False) or st.session_state.get("role_selector") not in core.ROLES:
    st.session_state.role_selector = role

# ---------------- sidebar ----------------
with st.sidebar:
    st.markdown('<div class="dm-sidebar-brand">📄 DocMind</div>', unsafe_allow_html=True)
    st.caption("Company knowledge assistant")
    st.markdown(f'<div class="dm-pill">● Signed in as {role}</div>', unsafe_allow_html=True)
    st.markdown("")
    selected_role = st.selectbox("Switch role", core.ROLES, key="role_selector")
    if selected_role != role:
        st.warning(f"Password required to switch to **{selected_role}**.")
        with st.form("switch_role_form", clear_on_submit=True):
            switch_pw = st.text_input(f"Password for {selected_role}", type="password")
            if st.form_submit_button("🔓 Unlock role", use_container_width=True):
                if authenticate_role(selected_role, switch_pw):
                    st.rerun()
                else:
                    st.error(f"Wrong password for '{selected_role}'.")
    st.caption("You can read: " + ", ".join(a for a, r in core.ACCESS.items() if role in r))

    docs = core.visible_docs(role)
    st.markdown(f"**Your documents ({len(docs)})**")
    for d in docs:
        st.markdown(f"- {d['name']} `{d['access']}`")

    with st.expander("➕ Upload a document (password needed)"):
        password = core.get_secret("UPLOAD_PASSWORD")
        if not password:
            st.info("Uploading is switched off. Add UPLOAD_PASSWORD in the app's Secrets to turn it on.")
        elif not st.session_state.get("can_upload"):
            typed = st.text_input("Password", type="password")
            if typed:
                if hmac.compare_digest(typed.encode(), password.encode()):
                    st.session_state.can_upload = True
                    st.rerun()
                st.error("Wrong password")
        else:
            f = st.file_uploader("PDF or Word file", type=["pdf", "docx"])
            dept = st.text_input("Department", "HR")
            access = st.selectbox("Access level", list(core.ACCESS))
            if f and st.button("Add document", use_container_width=True):
                os.makedirs(core.DOCS_DIR, exist_ok=True)
                path = os.path.join(core.DOCS_DIR, os.path.basename(f.name))
                open(path, "wb").write(f.getvalue())
                with st.spinner("Reading..."):
                    n, empty = core.add_file(path, dept, access)
                st.success(f"Added {n} chunks")
                if empty:
                    st.warning(f"Pages {empty} have no text (scanned?). They were skipped.")
                st.rerun()
            if st.button("🔒 Lock uploads", use_container_width=True):
                st.session_state.can_upload = False
                st.rerun()

    if st.button("🔧 Check LLM connection", use_container_width=True):
        st.info(core.check_llm())
    if st.button("🗑️ Clear chat", use_container_width=True):
        st.session_state.messages = []
    if st.button("🚪 Logout", use_container_width=True):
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
        st.markdown(re.sub(r"[\[【〔]\s*([^\]】〕]+?,\s*p(?:age|\.)?\s*\d+)\s*[\]】〕]", r"`📎 \1`", text, flags=re.IGNORECASE))
        st.caption(f"Answer built from {len(m['sources'])} passages")
        for c in m["sources"]:
            with st.expander(f"📎 {c['doc']} · page {c['page']}"):
                st.markdown(highlight(c["text"], m["question"]), unsafe_allow_html=True)


# ---------------- chat ----------------
st.markdown('<div class="dm-eyebrow">Knowledge assistant</div>', unsafe_allow_html=True)
st.title("Cortex DocMind")
st.markdown('<p class="dm-subtitle">Ask a question about your documents. Every answer cites the '
            'document and page, and only uses files your role is allowed to open.</p>',
            unsafe_allow_html=True)

if not messages:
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
            chunks = core.search(question, role)
            try:
                text = core.answer(question, chunks)
            except Exception as e:
                messages.pop()                                # drop the unanswered question
                st.error(f"Could not get an answer. {e}")
                st.stop()
        reply = {"role": "assistant", "text": text, "question": question,
                 "sources": [] if text == core.NOT_FOUND else chunks}
        render(reply)
    messages.append(reply)
