import os
import sys
import streamlit as st

# --- Direct import (replaces FastAPI HTTP call) ---
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from chatbot import college_chatbot_multipdf_chain

st.set_page_config(page_title="College AI Chatbot", page_icon="🎓", layout="centered")

# custom css
st.markdown("""
<style>
    .main-title {
        text-align: center;
        font-size: 2.5rem;
        font-weight: bold;
        margin-bottom: 5px;
    }
    .subtitle {
        text-align: center;
        color: #888;
        margin-bottom: 30px;
    }
    .chat-user {
        background: #2b2b3d;
        padding: 12px 16px;
        border-radius: 12px;
        margin: 8px 0;
        color: #fff;
    }
    .chat-bot {
        background: #1a1a2e;
        padding: 12px 16px;
        border-radius: 12px;
        margin: 8px 0;
        border-left: 4px solid #4CAF50;
        color: #e0e0e0;
    }
    .agent-tag {
        font-size: 0.75rem;
        color: #4CAF50;
        font-weight: bold;
        margin-bottom: 4px;
    }
</style>
""", unsafe_allow_html=True)

st.markdown('<div class="main-title">🎓 College AI Chatbot</div>', unsafe_allow_html=True)
st.markdown('<div class="subtitle">WhatsApp • Student Data • PDF Search</div>', unsafe_allow_html=True)

# chat history
if "messages" not in st.session_state:
    st.session_state.messages = []

# show chat history
for msg in st.session_state.messages:
    if msg["role"] == "user":
        st.markdown(f'<div class="chat-user">🧑 <b>You:</b> {msg["content"]}</div>', unsafe_allow_html=True)
    else:
        st.markdown(f'<div class="agent-tag">🔗 {msg.get("agent", "")}</div>', unsafe_allow_html=True)
        st.markdown(f'<div class="chat-bot">🤖 {msg["content"]}</div>', unsafe_allow_html=True)

# input
query = st.text_input("Ask your question", placeholder="e.g. library timing, Shobhit ka number, who talked most...")

col1, col2 = st.columns([1, 5])
with col1:
    ask = st.button("Ask", use_container_width=True)
with col2:
    if st.button("Clear Chat", use_container_width=True):
        st.session_state.messages = []
        st.rerun()

if ask and query:
    # add user msg
    st.session_state.messages.append({"role": "user", "content": query})

    with st.spinner("Thinking..."):
        try:
            data = college_chatbot_multipdf_chain(query)
            answer = data.get("answer", "Something went wrong")
            agent = data.get("agent", "")
        except Exception as e:
            answer = f"Error: {str(e)}"
            agent = "ERROR"

    # add bot msg
    st.session_state.messages.append({"role": "bot", "content": answer, "agent": agent})
    st.rerun()
