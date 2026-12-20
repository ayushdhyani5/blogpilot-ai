from pydantic import BaseModel

class BlogState(BaseModel):
    ## User Input
    topic:str=""
    audience:str="general"
    ## research output
    research:str=""
    research_feedback:str=""

    #writer outputs
    draft:str=""
    draft_feedback:str=""

    #editor output
    final_blog:str=""

    #meta data
    revision_count:int=0
     