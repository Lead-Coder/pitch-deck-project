import os

import requests
import streamlit as st

st.set_page_config(page_title="PitchGuard", page_icon="📊")
st.title("PitchGuard")
st.caption("AI startup pitch deck analyzer")
api_url = st.text_input("FastAPI URL", os.getenv("PITCHGUARD_API_URL", "http://localhost:8000"))
pdf = st.file_uploader("Upload a startup pitch deck", type=["pdf"])

if pdf and st.button("Analyze deck", type="primary"):
    with st.spinner("Extracting slides and checking claims…"):
        try:
            response = requests.post(f"{api_url.rstrip('/')}/analyze",
                                     files={"file": (pdf.name, pdf.getvalue(), "application/pdf")}, timeout=180)
            response.raise_for_status()
            result = response.json()
            st.subheader("Key metrics")
            st.dataframe(result["metrics"], use_container_width=True, hide_index=True)
            st.subheader("Possible inconsistencies")
            if result["inconsistencies"]:
                for item in result["inconsistencies"]:
                    st.warning(f"{item['category']}: {item['explanation']}")
                    for evidence in item["evidence"]:
                        st.caption(f"Slide {evidence['slide_number']}: “{evidence['quote']}”")
            else:
                st.success("No unresolved inconsistencies found.")
            st.download_button("Download JSON", response.text, file_name="pitchguard_analysis.json",
                               mime="application/json")
        except requests.HTTPError as exc:
            error_response = exc.response
            try:
                detail = error_response.json().get("detail", error_response.text)
            except ValueError:
                detail = error_response.text
            st.error(f"Analysis failed ({error_response.status_code}): {detail}")
        except requests.RequestException as exc:
            st.error(f"Could not reach the FastAPI server: {exc}")

