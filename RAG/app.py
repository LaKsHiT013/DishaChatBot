"""Streamlit chat app: streamlit run RAG/app.py"""

import logging

import streamlit as st

import rag
from transcribe import transcribe

st.set_page_config(page_title="Disha - IIITN Chatbot")
st.title("Disha - IIITN Chatbot")
st.markdown("*A chatbot guiding IIIT Nagpur users with direction and information.*")

history = st.session_state.setdefault("history", [])


def show(message):
    with st.chat_message(message["role"]):
        st.write(message["content"])
        if message.get("sources"):
            with st.expander("Sources"):
                st.markdown("\n".join(f"- {name}" for name in message["sources"]))


for message in history:
    show(message)

entry = st.chat_input("Ask in English or Hindi, or use the microphone", accept_audio=True)

if entry:
    try:
        question = entry.text.strip()
        if entry.audio:
            with st.spinner("Listening..."):
                question = f"{question} {transcribe(entry.audio.getvalue())}".strip()
        if question:
            user_message = {"role": "user", "content": question}
            show(user_message)
            with st.spinner("Thinking..."):
                result = rag.answer(question, history)
            reply = {"role": "assistant", "content": result.text, "sources": result.sources}
            show(reply)
            history.extend([user_message, reply])
        else:
            st.warning("I couldn't hear anything. Please try again.")
    except Exception:
        logging.exception("Could not answer")
        st.error("Something went wrong. Please try again. Details are in the server log.")
