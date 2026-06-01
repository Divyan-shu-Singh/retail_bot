import streamlit as st

from api_client import RetailAssistantClient


st.set_page_config(page_title="Retail Analytics Assistant", layout="wide")

api_base_url = st.sidebar.text_input("API URL", value="http://localhost:8000")
client = RetailAssistantClient(api_base_url)

st.title("Retail Analytics Assistant")

try:
    conversations = client.list_conversations()
except Exception as exc:
    st.error(f"Could not connect to backend: {exc}")
    st.stop()

if "conversation_id" not in st.session_state:
    st.session_state.conversation_id = conversations[0]["conversation_id"] if conversations else None

with st.sidebar:
    if st.button("New conversation", use_container_width=True):
        created = client.create_conversation("Retail analysis")
        st.session_state.conversation_id = created["conversation_id"]
        st.rerun()

    if conversations:
        options = {f"{item['title']} - {item['updated_at'][:19]}": item["conversation_id"] for item in conversations}
        selected_label = st.selectbox(
            "Conversations",
            options=list(options.keys()),
            index=list(options.values()).index(st.session_state.conversation_id)
            if st.session_state.conversation_id in options.values()
            else 0,
        )
        st.session_state.conversation_id = options[selected_label]

if not st.session_state.conversation_id:
    created = client.create_conversation("Retail analysis")
    st.session_state.conversation_id = created["conversation_id"]
    st.rerun()

conversation = client.get_conversation(st.session_state.conversation_id)

for message in conversation["messages"]:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])
        sql = message.get("metadata", {}).get("sql")
        if sql:
            with st.expander("SQL"):
                st.code(sql, language="sql")

if prompt := st.chat_input("Ask about retail sales, customers, products, or regions"):
    with st.chat_message("user"):
        st.markdown(prompt)
    with st.chat_message("assistant"):
        with st.spinner("Analyzing..."):
            result = client.send_message(st.session_state.conversation_id, prompt)
            st.markdown(result["response"])
            if result.get("sql"):
                with st.expander("SQL"):
                    st.code(result["sql"], language="sql")
            if result.get("tool_summary"):
                with st.expander("Tool summary"):
                    st.json(result["tool_summary"])
