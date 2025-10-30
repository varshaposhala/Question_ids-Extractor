import streamlit as st
import json
import zipfile
import io
import pandas as pd
import os

st.set_page_config(page_title="Question ID & Question Tag Extractor", layout="centered")

st.title("🧩 Multi-JSON Question ID & Tag Extractor")
st.markdown("""
Upload **one or more JSON files** or a **ZIP file containing multiple JSONs**.  
This app will extract:
- `question_id`
- Tags from `tag_names` that start with **QUESTION_**
""")

# ----------------------------
# Helper function: process a single JSON file
# ----------------------------
def process_json_content(file_bytes, file_name):
    try:
        data = json.loads(file_bytes.decode("utf-8"))
    except Exception:
        st.error(f"❌ `{file_name}` is not valid JSON.")
        return []

    if not isinstance(data, list):
        st.warning(f"⚠️ `{file_name}` doesn't contain a top-level list.")
        return []

    results = []
    for q in data:
        if not isinstance(q, dict):
            continue
        qid = q.get("question_id")
        tags = q.get("tag_names", [])
        q_tags = [t for t in tags if isinstance(t, str) and t.startswith("QUESTION_")]
        results.append({
            "Source_File": file_name,
            "Question_ID": qid,
            "QUESTION_Tags": ", ".join(q_tags) if q_tags else ""
        })
    return results

# ----------------------------
# Main App Logic
# ----------------------------
uploaded_files = st.file_uploader(
    "📂 Upload JSON or ZIP files",
    type=["json", "zip"],
    accept_multiple_files=True,
    help="You can upload multiple JSONs or one ZIP file containing JSONs."
)

all_results = []

if uploaded_files:
    for uploaded_file in uploaded_files:
        filename = uploaded_file.name.lower()

        if filename.endswith(".json"):
            # Handle single JSON file
            results = process_json_content(uploaded_file.read(), uploaded_file.name)
            all_results.extend(results)

        elif filename.endswith(".zip"):
            # Handle ZIP containing JSON files
            try:
                with zipfile.ZipFile(uploaded_file, "r") as zf:
                    json_files = [n for n in zf.namelist() if n.lower().endswith(".json")]
                    if not json_files:
                        st.warning(f"⚠️ No JSONs found inside `{uploaded_file.name}`.")
                    for jf in json_files:
                        try:
                            bytes_data = zf.read(jf)
                            results = process_json_content(bytes_data, jf)
                            all_results.extend(results)
                        except Exception as e:
                            st.error(f"❌ Error reading `{jf}`: {e}")
            except zipfile.BadZipFile:
                st.error(f"❌ `{uploaded_file.name}` is not a valid ZIP.")

# ----------------------------
# Display & Download Results
# ----------------------------
if all_results:
    df = pd.DataFrame(all_results)
    st.success(f"✅ Extracted {len(df)} question entries from all uploaded files.")

    st.dataframe(df, use_container_width=True)

    @st.cache_data
    def convert_df_to_csv(df):
        return df.to_csv(index=False).encode('utf-8')

    csv = convert_df_to_csv(df)
    st.download_button(
        label="⬇️ Download as CSV",
        data=csv,
        file_name="question_ids_and_Q_tags.csv",
        mime="text/csv"
    )
else:
    st.info("Upload JSON or ZIP files to begin.")
