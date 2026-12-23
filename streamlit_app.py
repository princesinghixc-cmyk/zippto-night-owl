"""The local and hosted versions render the same self-contained component."""
from pathlib import Path
import streamlit as st

st.set_page_config(page_title="Zippto • Night Owl", page_icon="🦉", layout="wide")
st.markdown("""<style>
[data-testid="stHeader"]{display:none}
[data-testid="stMainBlockContainer"],.block-container{max-width:100%;padding:0}
</style>""",unsafe_allow_html=True)
folder = Path(__file__).resolve().parent / "dashboard"
def source(name):
    return (folder/name).read_text(encoding="utf-8")

def render(report):
    return (source("shell.html").replace("REPORT_URL",report)
            .replace("APP_SCRIPT",source("app.js"))
            .replace("DASH_DATA",source("data.json").replace("</","<\\/")))

report = "https://zippto-night-owl-prince-26.leanpassionflower65.chatgpt.site/report.pdf"
if hasattr(st, "iframe"):
    st.iframe(render(report),height="content")
else:
    import streamlit.components.v1 as components
    components.html(render(report),height=1600,scrolling=True)
