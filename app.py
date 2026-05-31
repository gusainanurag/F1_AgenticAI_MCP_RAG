import streamlit as st
import requests

st.title("F1 Strategy Intelligence Agent")

question = st.text_input("Ask a question about F1 strategy:")

if st.button("Ask") and question:
    with st.spinner("Thinking..."):
        response = requests.post(
            "http://localhost:8000/ask",
            json={"question": question}
        )
        data = response.json()
    
    st.markdown("### Answer")
    st.markdown(data["answer"])

    
    if data["tools_used"]:
        st.markdown("### Tools Used")
        for tool in data["tools_used"]:
            st.write(f"🔧 **{tool['tool']}** — {tool['input']}")