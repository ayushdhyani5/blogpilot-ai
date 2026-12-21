import os
import sys

# Add this directory to path for imports
sys.path.insert(0, os.path.dirname(__file__))

from langgraph.graph import StateGraph, START, END
from langgraph.types import interrupt, Command
from state import BlogState
from agent import get_llm, research_agent, writer_agent, editor_agent
from langgraph.checkpoint.memory import InMemorySaver
from typing import Literal

MAX_RETRIES = 5

def research_node(state: BlogState) -> BlogState:
    """Research agent generates the research outline"""
    llm = get_llm()
    feedback = state.research_feedback
    result = research_agent(llm=llm, topic=state.topic, audience=state.audience, feedback=feedback)
    state.research = result
    state.research_feedback = ""
    return state

def human_review_research_node(state: BlogState) -> BlogState:
    """
    Human review node for research and send the feedback
    """
    feedback = interrupt({
        "state": "research_review",
        "research": state.research,
        "instruction":{
            "reply with approve to continue writing or reject to request changes"
        }
    })
    if isinstance(feedback,dict):
        action = feedback.get("action", "approve")
        if action == "approve":
            state.research_feedback = ""
        else:
            state.research_feedback = feedback.get("feedback", "")
            if state.research_feedback:
                state.revision_count += 1
    else:
        text = str(feedback)
        action = "approve" if text.lower() in ["approve", "yes", "ok", "sure"] else "reject"
        feedback = "" if action == "approve" else text
        state.research_feedback = feedback
        if state.research_feedback:
            state.revision_count += 1
    return state

def writer_node(state: BlogState) -> BlogState:
    """Writer agent generates the blog draft"""
    llm = get_llm()
    feedback = state.draft_feedback
    result = writer_agent(
        llm=llm,
        topic=state.topic,
        research=state.research,
        audience=state.audience,
        feedback=feedback
    )
    state.draft = result
    state.draft_feedback = ""
    return state

def human_review_draft_node(state: BlogState) -> BlogState:
    """
    Human review node for draft and send the feedback
    """
    feedback = interrupt({
        "state": "draft_review",
        "draft": state.draft,
        "instruction":"reply with approve to continue  to sent the editor or reject to request changes"
        
    })
    if isinstance(feedback,dict):
        action = feedback.get("action", "approve")
        if action == "approve":
            state.draft_feedback = ""
        else:
            state.draft_feedback = feedback.get("feedback", "")
            if state.draft_feedback:
                state.revision_count += 1
    else:
        text = str(feedback)
        action = "approve" if text.lower() in ["approve", "yes", "ok", "sure"] else "reject"
        feedback = "" if action == "approve" else text
        state.draft_feedback = feedback
        if state.draft_feedback:
            state.revision_count += 1
    print("Feedback saved:", repr(state.draft_feedback))
    return state

def editor_node(state: BlogState) -> BlogState:
    """Editor agent generates the final blog"""
    llm = get_llm()
    result = editor_agent(llm=llm, topic=state.topic, draft=state.draft)
    state.final_blog = result
    return state


## coditional edges 

def route_after_research_review(state: BlogState) -> Literal["research", "writer"]:
    """
    Route after research review
    """
    if state.research_feedback and state.revision_count < MAX_RETRIES:
        return "research"
    else:
        return "writer"

def route_after_draft_review(state: BlogState) -> Literal["writer", "editor"]:
    """
    Route after draft review
    """
    if state.draft_feedback and state.revision_count < MAX_RETRIES:
        return "writer"
    else:
        return "editor"


def build_blog_graph():
    builder = StateGraph(BlogState)
    
    builder.add_node("research", research_node)
    builder.add_node("review_research", human_review_research_node)
    builder.add_node("writer", writer_node)
    builder.add_node("review_draft", human_review_draft_node)
    builder.add_node("editor", editor_node)
    
    builder.add_edge(START, "research")
    builder.add_edge("research","review_research")
    builder.add_conditional_edges("review_research", route_after_research_review,
    {
        "research": "research",
        "writer": "writer"
    } )
    builder.add_edge("writer","review_draft")
    builder.add_conditional_edges("review_draft", route_after_draft_review,
    {
        "writer": "writer",
        "editor": "editor"
    } )
    builder.add_edge("editor", END)

    graph = builder.compile(checkpointer=InMemorySaver())
    return graph