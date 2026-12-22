from pydantic import BaseModel


class BlogState(BaseModel):
    # User input
    topic: str = ""
    audience: str = "general"

    # Research output
    research: str = ""
    research_feedback: str = ""
    research_revisions: int = 0

    # Writer output
    draft: str = ""
    draft_feedback: str = ""
    draft_revisions: int = 0

    # Editor output
    final_blog: str = ""

    # Total revisions, shown in the UI
    revision_count: int = 0