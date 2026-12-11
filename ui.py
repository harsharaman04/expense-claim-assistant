import streamlit as st
import requests

st.set_page_config(
    page_title="Expense Claim Assistant",
    page_icon="💰"
)

st.title("💰 Expense Claim Assistant")
st.write("Welcome! I can help you submit an expense claim.")

API_URL = "http://127.0.0.1:8000/chat"

# Initialize conversation
if "session_id" not in st.session_state:
    st.session_state.session_id = None

if "messages" not in st.session_state:
    st.session_state.messages = []

# Reset conversation
if st.button("New Conversation"):
    st.session_state.session_id = None
    st.session_state.messages = []
    st.rerun()

# Display conversation history
for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.write(message["content"])

# Chat input
user_input = st.chat_input("Type your message here...")

if user_input:

    st.session_state.messages.append({
        "role": "user",
        "content": user_input
    })

    with st.chat_message("user"):
        st.write(user_input)

    try:
        response = requests.post(
            API_URL,
            json={
                "session_id": st.session_state.session_id,
                "message": user_input
            },
            timeout=15
        )

        response.raise_for_status()
        result = response.json()

        st.session_state.session_id = result["session_id"]

        bot_reply = result["reply"]

    except (requests.RequestException, ValueError, KeyError) as error:
        bot_reply = f"Unable to get a response from the API: {error}"

    st.session_state.messages.append({
        "role": "assistant",
        "content": bot_reply
    })

    with st.chat_message("assistant"):
        st.write(bot_reply)
