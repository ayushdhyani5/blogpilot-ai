import streamlit as st
import uuid
import time
import sys
import os
sys.path.append(os.path.abspath("app"))
from langgraph.types import Command

from app.graph import build_blog_graph

st.set_page_config(
    page_title="Blog Generator",
    page_icon="📝"
)

st.title("📝 AI Blog Generator")
st.write("Generate high-quality blog posts with research and editing steps.")

# Initialize session state
defaults = {
    "graph": None,
    "config": None,
    "stage": "idle",
    "review_content": "",
    "final_blog": None,
    "revision_count": 0,
    "review_version": 0,
    "revisions_left": 0,
    "last_step_seconds": None
}

for key, value in defaults.items():
    if key not in st.session_state:
        st.session_state[key] = value


# Process graph output
def process_result(result):
    st.session_state.revision_count = result.get(
        "revision_count", 0
    )

    if result.get("__interrupt__"):
        interrupt = result["__interrupt__"][0]
        payload = interrupt.value

        st.session_state.stage = payload["state"]
        st.session_state.revisions_left = payload["revisions_left"]

        if payload["state"] == "research_review":
            st.session_state.review_content = payload["research"]

        elif payload["state"] == "draft_review":
            st.session_state.review_content = payload["draft"]

        st.session_state.review_version += 1

    else:
        st.session_state.stage = "complete"
        st.session_state.final_blog = result.get(
            "final_blog", ""
        )


# Sidebar inputs
with st.sidebar:
    st.header("Configuration")

    topic = st.text_input(
        "Blog Topic",
        placeholder="e.g., The Future of AI"
    )

    audience = st.text_input(
        "Target Audience",
        placeholder="e.g., Tech enthusiasts"
    )

    generate_btn = st.button("Generate Blog")


# Start a new workflow
if generate_btn:
    if not topic.strip() or not audience.strip():
        st.warning("Please provide both a topic and an audience.")

    else:
        with st.spinner("Generating research..."):
            try:
                st.session_state.stage = "idle"
                st.session_state.final_blog = None
                st.session_state.review_content = ""
                st.session_state.revision_count = 0

                st.session_state.graph = build_blog_graph()

                st.session_state.config = {
                    "configurable": {
                        "thread_id": str(uuid.uuid4())
                    }
                }

                start = time.perf_counter()
                result = st.session_state.graph.invoke(
                    {
                        "topic": topic,
                        "audience": audience
                    },
                    config=st.session_state.config
                )

                st.session_state.last_step_seconds = time.perf_counter() - start
                process_result(result)

            except Exception as e:
                st.error(f"An error occurred: {e}")


# Resume workflow after user review
def resume_workflow(action, feedback=""):
    try:
        with st.spinner("Processing your feedback..."):
            start = time.perf_counter()
            result = st.session_state.graph.invoke(
                Command(
                    resume={
                        "action": action,
                        "feedback": feedback
                    }
                ),
                config=st.session_state.config
            )

            st.session_state.last_step_seconds = time.perf_counter() - start
            process_result(result)

    except Exception as e:
        st.error(f"An error occurred: {e}")
        return

    st.rerun()


# Time taken by the last step (search and model calls)
if st.session_state.stage != "idle" and st.session_state.last_step_seconds is not None:
    st.caption(f"⏱️ Last step took {st.session_state.last_step_seconds:.1f}s")


# Research review
if st.session_state.stage == "research_review":
    st.subheader("🔍 Review Research")

    st.info("Review the research before continuing to the writer.")

    st.markdown(st.session_state.review_content)

    st.divider()

    can_revise = st.session_state.revisions_left > 0
    if can_revise:
        st.caption(f"Research revisions left: {st.session_state.revisions_left}")
    else:
        st.warning("Revision limit reached. Approve to continue.")

    research_feedback = st.text_area(
        "Research Feedback",
        placeholder="What should be improved in the research?",
        key=f"research_feedback_{st.session_state.review_version}",
        disabled=not can_revise
    )

    col1, col2 = st.columns(2)

    with col1:
        if st.button("Approve Research", type="primary"):
            resume_workflow("approve")

    with col2:
        if st.button("Request Research Revision", disabled=not can_revise):
            if research_feedback.strip():
                resume_workflow(
                    "reject",
                    research_feedback.strip()
                )
            else:
                st.warning("Please provide feedback for revision.")


# Draft review
elif st.session_state.stage == "draft_review":
    st.subheader("📄 Review Draft")

    st.info("Review the draft before sending it to the editor.")

    st.markdown(st.session_state.review_content)

    st.divider()

    can_revise = st.session_state.revisions_left > 0
    if can_revise:
        st.caption(f"Draft revisions left: {st.session_state.revisions_left}")
    else:
        st.warning("Revision limit reached. Approve to continue.")

    draft_feedback = st.text_area(
        "Draft Feedback",
        placeholder="Suggest changes to the blog draft...",
        key=f"draft_feedback_{st.session_state.review_version}",
        disabled=not can_revise
    )

    col1, col2 = st.columns(2)

    with col1:
        if st.button("Approve Draft", type="primary"):
            resume_workflow("approve")

    with col2:
        if st.button("Request Draft Revision", disabled=not can_revise):
            if draft_feedback.strip():
                resume_workflow(
                    "reject",
                    draft_feedback.strip()
                )
            else:
                st.warning("Please provide feedback for revision.")


# Display final blog
elif st.session_state.stage == "complete":
    st.success("Blog Generated Successfully!")

    st.divider()
    st.subheader("Final Blog")

    st.markdown(st.session_state.final_blog)

    st.download_button(
        label="Download Blog",
        data=st.session_state.final_blog,
        file_name="blog.md",
        mime="text/markdown"
    )


# Display revision count
if st.session_state.stage != "idle":
    st.sidebar.divider()
    st.sidebar.write(
        f"Revisions requested: {st.session_state.revision_count}"
    )