"""Streamlit Community Cloud entry point; local app.py remains available."""
from pathlib import Path
import runpy
import sys

import streamlit as st

ROOT = Path(__file__).resolve().parent
for path in (ROOT, ROOT / "src"):
    if str(path) not in sys.path:
        sys.path.insert(0, str(path))

from scripts.cloud_data import ensure_snapshot


@st.cache_resource(show_spinner=False)
def prepared_data():
    return ensure_snapshot(ROOT)


st.set_page_config(page_title="Canada Vigilance Analytics", layout="wide")
try:
    with st.spinner("Preparing the verified Health Canada data snapshot. First startup may take several minutes."):
        data_dir = prepared_data()
except Exception as exc:
    st.error("The verified data snapshot could not be prepared. Please contact the repository maintainer.")
    st.caption(str(exc))
    st.stop()

runpy.run_path(str(ROOT / "app.py"), init_globals={"CLOUD_DATA_DIR": data_dir}, run_name="__main__")
