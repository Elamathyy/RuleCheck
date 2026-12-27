import requests
import streamlit as st
from src.config import API_URL

st.set_page_config(page_title="RuleCheck", page_icon="📚")
st.title("RuleCheck")
st.caption("RBI digital lending document assistant · Verify citations against the original circular.")
question = st.text_area("Ask a question", max_chars=1000)
entity = st.selectbox("Regulated entity", ["commercial_bank", "nbfc"])
if st.button("Find answer", disabled=len(question.strip()) < 3):
    try:
        with st.spinner("Searching local documents…"):
            response = requests.post(API_URL + "/ask", json={"question": question, "entity_type": entity}, timeout=400)
            response.raise_for_status()
            result = response.json()
        st.write(result["answer"])
        for warning in result["warnings"]:
            st.warning(warning)
        for source in result["sources"]:
            st.markdown(f"[{source['title']}]({source['url']}) · {source['date']} · para {source['paragraph']}")
            st.text(source["text"])
    except requests.RequestException:
        st.error("Local API unavailable. Check the API terminal and setup.")
