import sys
from src.orchestrator import DatasetDiscoveryOrchestrator


def run_cli():
    bot = DatasetDiscoveryOrchestrator()
    session_id = "cli_demo_session"
    print("=== P46 Scientific Dataset Discovery Assistant (CLI Mode) ===")
    print("Type 'exit' to quit.\n")
    while True:
        user_msg = input("You: ")
        if user_msg.strip().lower() in {"exit", "quit"}:
            break
        out = bot.handle_message(session_id, user_msg)
        print(f"\nAssistant:\n{out['response']}\n" + "-" * 60)


def run_streamlit():
    import streamlit as st

    st.set_page_config(page_title="P46 Scientific Dataset Discovery Assistant", layout="wide")
    st.title("P46: Scientific Dataset Discovery Assistant")

    if "bot" not in st.session_state:
        st.session_state.bot = DatasetDiscoveryOrchestrator()
    if "session_id" not in st.session_state:
        st.session_state.session_id = "streamlit_user_01"
    if "messages" not in st.session_state:
        st.session_state.messages = []

    state = st.session_state.bot.memory.get_state(st.session_state.session_id)
    with st.sidebar:
        st.header("L5 Session Memory State")
        st.json(
            {
                "active_topic": state["active_topic"],
                "modality": state["modality"],
                "max_size_gb": state["max_size_gb"],
                "license_filter": state["license_filter"],
                "last_shown_ids": state["last_shown_ids"],
            }
        )
        if st.button("Reset Session Filters"):
            st.session_state.bot.memory.reset_filters(st.session_state.session_id)
            st.rerun()

    for m in st.session_state.messages:
        with st.chat_message(m["role"]):
            st.markdown(m["content"])

    if prompt := st.chat_input("Ask for scientific datasets or refine modality, size, or license..."):
        st.session_state.messages.append({"role": "user", "content": prompt})
        with st.chat_message("user"):
            st.markdown(prompt)

        result = st.session_state.bot.handle_message(st.session_state.session_id, prompt)
        st.session_state.messages.append({"role": "assistant", "content": result["response"]})
        with st.chat_message("assistant"):
            st.markdown(result["response"])
        st.rerun()


if __name__ == "__main__":
    if "--cli" in sys.argv:
        run_cli()
    else:
        run_streamlit()