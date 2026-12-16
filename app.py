import streamlit as st

from data_store import FeedbackStore


st.set_page_config(
    page_title="PulseLoop AI | Feedback Intelligence",
    page_icon=":material/insights:",
    layout="wide",
    initial_sidebar_state="expanded",
)

store = FeedbackStore()

if "feedback_history" not in st.session_state:
    st.session_state.feedback_history = store.load_feedback()

if "product_updates" not in st.session_state:
    st.session_state.product_updates = store.load_product_updates()


with st.sidebar:
    st.markdown("### PulseLoop AI")
    st.caption("Customer feedback intelligence")

pages = [
    st.Page(
        "app_pages/overview.py",
        title="Overview",
        icon=":material/dashboard:",
        default=True,
    ),
    st.Page(
        "app_pages/submit_feedback.py",
        title="Submit feedback",
        icon=":material/add_comment:",
    ),
    st.Page(
        "app_pages/import_feedback.py",
        title="Import feedback",
        icon=":material/upload_file:",
    ),
    st.Page(
        "app_pages/memory_intelligence.py",
        title="Memory intelligence",
        icon=":material/psychology:",
    ),
    st.Page(
        "app_pages/product_updates.py",
        title="Product updates",
        icon=":material/update:",
    ),
    st.Page(
        "app_pages/comparison.py",
        title="Before and after",
        icon=":material/compare_arrows:",
    ),
    st.Page(
        "app_pages/executive_insights.py",
        title="Executive insights",
        icon=":material/auto_graph:",
    ),
    st.Page(
        "app_pages/intelligence_lab.py",
        title="Intelligence Lab",
        icon=":material/science:",
    ),
    st.Page(
        "app_pages/root_cause_detective.py",
        title="Root Cause Detective",
        icon=":material/search_insights:",
    ),
    st.Page(
        "app_pages/roadmap_generator.py",
        title="AI Roadmap Generator",
        icon=":material/route:",
    ),
    st.Page(
        "app_pages/decision_memory.py",
        title="Decision Memory",
        icon=":material/gavel:",
    ),
]

page = st.navigation(pages, position="sidebar", expanded=True)

with st.sidebar:
    st.caption("Groq analysis · Hindsight memory")

page.run()
