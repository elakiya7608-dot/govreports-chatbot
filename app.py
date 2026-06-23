import streamlit as st
import streamlit.components.v1 as components
import time
import uuid

from chatbot import (
    get_response,
    generate_chat_title
)

from vector_db.store_vectors import save_chat

from vector_db.search_vectors import (
    get_chat_sessions,
    load_chat,
    hide_chat
)

# ==========================================
# PAGE CONFIG
# ==========================================
st.set_page_config(
    page_title="GovReports AI Assistant",
    page_icon="🤖",
    layout="wide",
    initial_sidebar_state="expanded"
)

# ==========================================
# CUSTOM CSS — Dark purple theme
# ==========================================
st.markdown("""
<style>
.stApp {
    background: linear-gradient(180deg, #ffffff 0%, #f0f9ff 100%);
    color: #000000;
}

/* Main page text only */
.main .block-container,
.main .block-container p,
.main .block-container span,
.main .block-container div,
.main .block-container li,
.main .block-container label {
    color: #000000 !important;
}

/* Sidebar */
[data-testid="stSidebar"] {
    background: #d6effd !important;
    border-right: 1px solid #9fdcf7;
}

/* Force all sidebar text black */
[data-testid="stSidebar"] *,
[data-testid="stSidebar"] p,
[data-testid="stSidebar"] span,
[data-testid="stSidebar"] div,
[data-testid="stSidebar"] label,
[data-testid="stSidebar"] li,
[data-testid="stSidebar"] pre,
[data-testid="stSidebar"] code {
    color: #000000 !important;
}

/* Sidebar buttons (New Chat + Recent Chats) */
[data-testid="stSidebar"] button {
    background-color: #ffffff !important;
    border: 1px solid #7dd3fc !important;
    color: #000000 !important;
    border-radius: 10px !important;
}

[data-testid="stSidebar"] button:hover {
    background-color: #eaf8ff !important;
    border: 1px solid #38bdf8 !important;
}

/* ==========================================
   CHAT BUBBLE ALIGNMENT (professional layout)
   - User messages: right side
   - Assistant messages: left side
========================================== */

/* Hide the default avatar icons */
[data-testid="stChatMessageAvatarUser"],
[data-testid="stChatMessageAvatarAssistant"],
[data-testid="stChatMessage"] [data-testid="stImage"] {
    display: none !important;
}

/* Base chat message row */
[data-testid="stChatMessage"] {
    display: flex !important;
    width: 100% !important;
    background: transparent !important;
    border: none !important;
    box-shadow: none !important;
}

/* User row -> push content to the right */
[data-testid="stChatMessage"]:has([data-testid="stChatMessageAvatarUser"]) {
    justify-content: flex-end !important;
    flex-direction: row !important;
}

/* Assistant row -> keep content on the left */
[data-testid="stChatMessage"]:has([data-testid="stChatMessageAvatarAssistant"]) {
    justify-content: flex-start !important;
    flex-direction: row !important;
}

/* Limit bubble width so they don't span the full row */
[data-testid="stChatMessage"] [data-testid="stChatMessageContent"] {
    max-width: 75% !important;
    width: fit-content !important;
}

/* User Message bubble — solid sidebar blue */
[data-testid="stChatMessage"]:has([data-testid="stChatMessageAvatarUser"]) [data-testid="stChatMessageContent"] {
    background: #7dd3fc !important;
    color: #000000 !important;
    border-radius: 18px 18px 4px 18px !important;
    padding: 12px 16px !important;
    margin-left: auto !important;
    margin-right: 0 !important;
}

/* Assistant Message bubble — light sidebar blue */
[data-testid="stChatMessage"]:has([data-testid="stChatMessageAvatarAssistant"]) [data-testid="stChatMessageContent"] {
    background: #d6effd !important;
    color: #000000 !important;
    border: 1px solid #9fdcf7 !important;
    border-radius: 18px 18px 18px 4px !important;
    padding: 12px 16px !important;
    margin-right: auto !important;
    margin-left: 0 !important;
}

/* Make sure text/markdown inside bubbles stays black on the colored backgrounds */
[data-testid="stChatMessage"] [data-testid="stChatMessageContent"] * {
    color: #000000 !important;
}

/* Chat Input */
[data-testid="stChatInput"] {
    background: #ffffff !important;
    border: 1px solid #7dd3fc !important;
    border-radius: 24px !important;
}

[data-testid="stChatInput"] textarea {
    color: #000000 !important;
}

/* ==========================================
   THREE-DOT "TYPING" LOADER
========================================== */
.typing-indicator {
    display: inline-flex;
    align-items: center;
    gap: 4px;
    padding: 4px 2px;
}

.typing-indicator span {
    width: 8px;
    height: 8px;
    border-radius: 50%;
    background-color: #38bdf8;
    display: inline-block;
    animation: typing-bounce 1.2s infinite ease-in-out;
}

.typing-indicator span:nth-child(1) { animation-delay: 0s; }
.typing-indicator span:nth-child(2) { animation-delay: 0.2s; }
.typing-indicator span:nth-child(3) { animation-delay: 0.4s; }

@keyframes typing-bounce {
    0%, 60%, 100% { transform: translateY(0); opacity: 0.5; }
    30%            { transform: translateY(-6px); opacity: 1; }
}
</style>
""", unsafe_allow_html=True)


# ==========================================
# FEEDBACK BUTTONS HELPER
# Uses st.components.v1.html so scripts execute
# reliably inside Streamlit's iframe sandbox.
# The response text is embedded as a JS string so
# copy() never needs to traverse the DOM.
# ==========================================
def render_feedback_buttons(msg_index: int, response_text: str) -> None:
    # Escape backticks / backslashes so the text is safe inside a JS template literal
    safe_text = response_text.replace("\\", "\\\\").replace("`", "\\`")

    html = f"""
<!DOCTYPE html>
<html>
<head>
<style>
  * {{ margin: 0; padding: 0; box-sizing: border-box; }}
  body {{ background: transparent; }}

  .fb-row {{
    display: flex;
    align-items: center;
    gap: 2px;
    padding: 2px 0 0 2px;
  }}

  .fb-btn {{
    background: none;
    border: none;
    cursor: pointer;
    padding: 4px 6px;
    border-radius: 6px;
    color: #6b7280;
    display: inline-flex;
    align-items: center;
    justify-content: center;
    transition: background 0.15s, color 0.15s;
    line-height: 1;
  }}

  .fb-btn:hover {{
    background: #e0f2fe;
    color: #0369a1;
  }}

  .fb-btn svg {{ display: block; }}
</style>
</head>
<body>
<div class="fb-row">

  <!-- Thumbs Up -->
  <button class="fb-btn" id="btn_up" title="Good response" aria-label="Thumbs up"
    onclick="handleUp()">
    <svg width="15" height="15" viewBox="0 0 24 24" fill="none"
         stroke="currentColor" stroke-width="1.8"
         stroke-linecap="round" stroke-linejoin="round">
      <path d="M7 10v12"/>
      <path d="M15 5.88L14 10h5.83a2 2 0 0 1 1.92 2.56l-2.33 8A2 2 0 0 1 17.5 22H4a2 2 0 0 1-2-2v-8a2 2 0 0 1 2-2h2.76a2 2 0 0 0 1.79-1.11L12 2a3.13 3.13 0 0 1 3 3.88Z"/>
    </svg>
  </button>

  <!-- Thumbs Down -->
  <button class="fb-btn" id="btn_down" title="Bad response" aria-label="Thumbs down"
    onclick="handleDown()">
    <svg width="15" height="15" viewBox="0 0 24 24" fill="none"
         stroke="currentColor" stroke-width="1.8"
         stroke-linecap="round" stroke-linejoin="round">
      <path d="M17 14V2"/>
      <path d="M9 18.12L10 14H4.17a2 2 0 0 1-1.92-2.56l2.33-8A2 2 0 0 1 6.5 2H20a2 2 0 0 1 2 2v8a2 2 0 0 1-2 2h-2.76a2 2 0 0 0-1.79 1.11L13 22a3.13 3.13 0 0 1-3-3.88Z"/>
    </svg>
  </button>

  <!-- Copy -->
  <button class="fb-btn" id="btn_copy" title="Copy response" aria-label="Copy"
    onclick="handleCopy()">
    <svg id="icon_copy" width="15" height="15" viewBox="0 0 24 24" fill="none"
         stroke="currentColor" stroke-width="1.8"
         stroke-linecap="round" stroke-linejoin="round">
      <rect width="14" height="14" x="8" y="8" rx="2" ry="2"/>
      <path d="M4 16c-1.1 0-2-.9-2-2V4c0-1.1.9-2 2-2h10c1.1 0 2 .9 2 2"/>
    </svg>
  </button>

</div>

<script>
  // The full response text is embedded here — no DOM traversal needed
  var RESPONSE_TEXT = `{safe_text}`;

  var upActive   = false;
  var downActive = false;

  function handleUp() {{
    upActive = !upActive;
    downActive = false;
    document.getElementById('btn_up').style.color   = upActive   ? '#16a34a' : '';
    document.getElementById('btn_down').style.color = '';
  }}

  function handleDown() {{
    downActive = !downActive;
    upActive   = false;
    document.getElementById('btn_down').style.color = downActive ? '#dc2626' : '';
    document.getElementById('btn_up').style.color   = '';
  }}

  var CHECK_SVG = '<svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="#2563eb" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><polyline points="20 6 9 17 4 12"/></svg>';
  var COPY_SVG  = '<svg id="icon_copy" width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><rect width="14" height="14" x="8" y="8" rx="2" ry="2"/><path d="M4 16c-1.1 0-2-.9-2-2V4c0-1.1.9-2 2-2h10c1.1 0 2 .9 2 2"/></svg>';

  function handleCopy() {{
    navigator.clipboard.writeText(RESPONSE_TEXT).then(function() {{
      var btn = document.getElementById('btn_copy');
      btn.innerHTML = CHECK_SVG;
      btn.style.color = '#2563eb';
      setTimeout(function() {{
        btn.innerHTML = COPY_SVG;
        btn.style.color = '';
      }}, 1500);
    }}).catch(function() {{
      // Fallback for browsers that block clipboard without user gesture context
      var ta = document.createElement('textarea');
      ta.value = RESPONSE_TEXT;
      ta.style.position = 'fixed';
      ta.style.opacity  = '0';
      document.body.appendChild(ta);
      ta.select();
      document.execCommand('copy');
      document.body.removeChild(ta);
      var btn = document.getElementById('btn_copy');
      btn.innerHTML = CHECK_SVG;
      btn.style.color = '#2563eb';
      setTimeout(function() {{
        btn.innerHTML = COPY_SVG;
        btn.style.color = '';
      }}, 1500);
    }});
  }}
</script>
</body>
</html>
"""
    # height=34 keeps the iframe flush with no scroll bar
    components.html(html, height=34, scrolling=False)


# ==========================================
# SESSION STATE (USER + SESSION ID)
# ==========================================
if "user_id" not in st.session_state:
    st.session_state.user_id = "test_user"

if "session_id" not in st.session_state:
    st.session_state.session_id = str(uuid.uuid4())

if "messages" not in st.session_state:
    st.session_state.messages = []

if "selected_session" not in st.session_state:
    st.session_state.selected_session = None

# ==========================================
# SIDEBAR
# ==========================================
with st.sidebar:
    st.image("assets/govreports_logo.svg", width=180)

    st.markdown("---")

    # ==========================================
    # NEW CHAT
    # ==========================================
    if st.button("📝 New Chat"):
        st.session_state.messages = []
        st.session_state.session_id = str(uuid.uuid4())
        st.session_state.selected_session = None
        st.rerun()

    st.markdown("---")

    # ==========================================
    # ABOUT
    # ==========================================
    st.markdown("""
    ### 🤖 GovReports AI

    **GovReports AI Assistant** helps users with:

    - BAS Guidance
    - GST Reporting
    - STP Queries
    - Payroll Compliance
    - ATO Reporting

    💡 Simplifying Australian tax compliance.
    """)

    st.markdown("---")

    # ==========================================
    # CHAT SEARCH
    # ==========================================
    search_term = st.text_input(
        label="Search Chats",
        placeholder="🔍 Search chats...",
        label_visibility="collapsed"
    )

    # ==========================================
    # CHAT HISTORY
    # ==========================================
    st.markdown("### 🕒 Recent Chats")

    sessions = get_chat_sessions(
        st.session_state.user_id,
        search_term
    )

    for idx, (session_id, title, created_at) in enumerate(sessions):

        if not title:
            title = "Untitled Chat"

        display_title = (
            title[:40] + "..."
            if len(title) > 40
            else title
        )

        col1, col2 = st.columns([5, 1])

        with col1:
            if st.button(
                f" {display_title}",
                key=f"chat_{session_id}_{idx}",
                use_container_width=True
            ):
                st.session_state.selected_session = session_id

                chat_messages = load_chat(session_id)

                st.session_state.messages = []

                for role, text in chat_messages:
                    st.session_state.messages.append({
                        "role": role,
                        "content": text
                    })

                st.rerun()

        with col2:
            if st.button(
                "−",
                key=f"delete_{session_id}_{idx}",
                use_container_width=True,
                help="Hide chat from sidebar"
            ):
                hide_chat(session_id)

                if st.session_state.selected_session == session_id:
                    st.session_state.selected_session = None
                    st.session_state.messages = []
                    st.session_state.session_id = str(uuid.uuid4())

                st.rerun()

    st.markdown("---")

    st.markdown(
        "<p style='font-size:0.72rem;'>Powered by GovReports</p>",
        unsafe_allow_html=True
    )

# ==========================================
# MAIN HEADER
# ==========================================
st.markdown("# 🤖 GovReports AI Assistant")

st.markdown(
    "<p style='color:#000000;'>Ask questions related to ATO reporting, GST, BAS, STP, Payroll.</p>",
    unsafe_allow_html=True
)

# ==========================================
# CHAT HISTORY (SESSION MEMORY)
# ==========================================
for i, message in enumerate(st.session_state.messages):
    with st.chat_message(message["role"]):
        st.markdown(message["content"])
        if message["role"] == "assistant":
            render_feedback_buttons(i, message["content"])

# ==========================================
# USER INPUT
# ==========================================
user_input = st.chat_input(
    "Ask an ATO or Govreports question..."
)

TYPING_DOTS_HTML = """
<div class="typing-indicator">
    <span></span><span></span><span></span>
</div>
"""

if user_input:

    is_new_chat = len(st.session_state.messages) == 0

    # 1. Show user message
    st.chat_message("user").markdown(user_input)

    st.session_state.messages.append({
        "role": "user",
        "content": user_input
    })

    # 2. Get response (show three-dot typing indicator while waiting)
    with st.chat_message("assistant"):
        placeholder = st.empty()
        placeholder.markdown(TYPING_DOTS_HTML, unsafe_allow_html=True)

        response = get_response(
            user_input,
            st.session_state.messages
        )

        chat_title = None

        if is_new_chat:
            chat_title = generate_chat_title(user_input)

        # 3. Save to DB
        save_chat(
            st.session_state.user_id,
            st.session_state.session_id,
            user_input,
            response,
            chat_title
        )

        # 4. Stream response into the same placeholder
        full_response = ""

        for word in response.split():
            full_response += word + " "
            placeholder.markdown(full_response + "▌")
            time.sleep(0.02)

        placeholder.markdown(response)

        # 5. Render feedback buttons — response text baked in so copy works
        render_feedback_buttons(len(st.session_state.messages), response)

    st.session_state.messages.append({
        "role": "assistant",
        "content": response
    })