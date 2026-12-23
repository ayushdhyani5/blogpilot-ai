import os
import sys

# Add this directory to path for imports
sys.path.insert(0, os.path.dirname(__file__))

from typing import Literal

from langgraph.graph import StateGraph, START, END
from langgraph.types import interrupt
from langgraph.checkpoint.memory import InMemorySaver

from state import BlogState
from agent import get_llm, research_agent, writer_agent, editor_agent

MAX_REVISIONS = 3  # per stage (research and draft each get 3)


def _read_review(response) -> str:
    """Return the reviewer's feedback, or "" if they approved."""
    if isinstance(response, dict):
        if response.get("action", "approve") == "approve":
            return ""
        return response.get("feedback", "").strip()

    text = str(response).strip()
    return "" if text.lower() in ["approve", "yes", "ok", "sure"] else text


def research_node(state: BlogState) -> BlogState:
    """Research agent searches the web and writes the research outline"""
    llm = get_llm()
    state.research = research_agent(
        llm=llm,
        topic=state.topic,
        audience=state.audience,
        feedback=state.research_feedback,
        previous=state.research,
    )
    state.research_feedback = ""
    return state


def human_review_research_node(state: BlogState) -> BlogState:
    """Pause so a human can approve or reject the research"""
    response = interrupt({
        "state": "research_review",
        "research": state.research,
        "revisions_left": MAX_REVISIONS - state.research_revisions,
        "instruction": "approve to continue writing, or reject with feedback",
    })
    feedback = _read_review(response)
    state.research_feedback = feedback
    if feedback:
        state.research_revisions += 1
        state.revision_count += 1
    return state


def writer_node(state: BlogState) -> BlogState:
    """Writer agent generates the blog draft"""
    llm = get_llm()
    state.draft = writer_agent(
        llm=llm,
        topic=state.topic,
        audience=state.audience,
        research=state.research,
        feedback=state.draft_feedback,
        previous=state.draft,
    )
    state.draft_feedback = ""
    return state


def human_review_draft_node(state: BlogState) -> BlogState:
    """Pause so a human can approve or reject the draft"""
    response = interrupt({
        "state": "draft_review",
        "draft": state.draft,
        "revisions_left": MAX_REVISIONS - state.draft_revisions,
        "instruction": "approve to send to the editor, or reject with feedback",
    })
    feedback = _read_review(response)
    state.draft_feedback = feedback
    if feedback:
        state.draft_revisions += 1
        state.revision_count += 1
    return state


def editor_node(state: BlogState) -> BlogState:
    """Editor agent generates the final blog"""
    llm = get_llm()
    state.final_blog = editor_agent(llm=llm, topic=state.topic, draft=state.draft)
    return state


# ---------------------------------------------------------------- routing
def route_after_research_review(state: BlogState) -> Literal["research", "writer"]:
    if state.research_feedback and state.research_revisions <= MAX_REVISIONS:
        return "research"
    return "writer"


def route_after_draft_review(state: BlogState) -> Literal["writer", "editor"]:
    if state.draft_feedback and state.draft_revisions <= MAX_REVISIONS:
        return "writer"
    return "editor"


def build_blog_graph():
    builder = StateGraph(BlogState)

    builder.add_node("research", research_node)
    builder.add_node("review_research", human_review_research_node)
    builder.add_node("writer", writer_node)
    builder.add_node("review_draft", human_review_draft_node)
    builder.add_node("editor", editor_node)

    builder.add_edge(START, "research")
    builder.add_edge("research", "review_research")
    builder.add_conditional_edges(
        "review_research",
        route_after_research_review,
        {"research": "research", "writer": "writer"},
    )
    builder.add_edge("writer", "review_draft")
    builder.add_conditional_edges(
        "review_draft",
        route_after_draft_review,
        {"writer": "writer", "editor": "editor"},
    )
    builder.add_edge("editor", END)

    return builder.compile(checkpointer=InMemorySaver())