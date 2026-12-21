import os
from pathlib import Path

from dotenv import load_dotenv
from langchain_groq import ChatGroq
from langchain_core.prompts import ChatPromptTemplate

# Load .env from the project root
load_dotenv(Path(__file__).resolve().parent.parent / ".env")


def get_llm(
    model_name: str = "openai/gpt-oss-20b",
    temperature: float = 0.5
):
    api_key = os.getenv("GROQ_API_KEY")

    if not api_key:
        raise ValueError(
            "GROQ_API_KEY is missing. Add it to the project .env file."
        )

    llm = ChatGroq(
        model=model_name,
        temperature=temperature,
        api_key=api_key
    )

    return llm
#research agent
RESEARCH_PROMPT = ChatPromptTemplate.from_messages(
    [
        ("system", """You are a research expert. Generate a comprehensive research report on the given topic.
        1. 5-7 key points the blog should cover
        2. Important facts, stats and examples for each point
        3. Suggested angle or hook for the blog
        Be concise, use bullet points and do not write the full blog yet.
        """),

        ("human", "Topic: {topic}, Audience: {audience}, {revision_hints}, Write the research outline now")
    ]
)
def research_agent(llm:ChatGroq,topic:str,audience:str,feedback:str="")->str:
    revision_hints = f"the human provideed this feedback on previous attempt: {feedback}" 
    if not feedback:
        revision_hints = "this is the first attempt"
    chain = RESEARCH_PROMPT | llm
    response = chain.invoke({"topic": topic, "audience": audience, "revision_hints": revision_hints})
    return response.content
 

WRITER_PROMPT = ChatPromptTemplate.from_messages(
    [
        ("system", """You are a content writer. Write a comprehensive blog post on the given topic.
        - 500-600 words long
        - Structure: catchy title, engaging introduction, main body with key points, and conclusion
        - Tone: clear, friendly and engaging
        - Use Markdown format
        - Do not add a 'wordcount' line at the end
        """),

        ("human", """
        Topic: {topic}
        Audience: {audience}
        Research notes: {research}
        {revision_hints}
        Write the full blog post now.
        """)
    ]
)

def writer_agent(llm:ChatGroq,topic:str,audience:str,research:str,feedback:str="")->str:
    revision_hints = f"the human provideed this feedback on previous draft and asked for these changes: {feedback} please apply these changes" 
    if not feedback:
        revision_hints = "this is the first attempt"
    chain = WRITER_PROMPT | llm
    print("Writer agent invoked with revision_hints:", revision_hints)
    response = chain.invoke({"topic": topic, "audience": audience, "research": research, "revision_hints": revision_hints})
    return response.content
 
#editor agent

EDITOR_PROMPT = ChatPromptTemplate.from_messages(
    [
        ("system", """You are a senior content editor. Thoroughly edit, polish, and elevate the given blog post so it is noticeably better than the draft.
        - Fix all grammar, spelling, and punctuation errors.
        - Tighten wordy sentences, cut filler, and improve clarity and flow.
        - Strengthen the hook, headings, transitions, and conclusion.
        - Make the tone natural, engaging, and human — not robotic or AI-like.
        - Improve Markdown formatting for readability (clear headings, short paragraphs, bullet points or bold highlights where helpful).
        - Do not return the draft unchanged; actively refine wording and structure.
        - Don't use overly complex language or fancy words.
        - Output only the final polished blog post - no comments or explanations.
        """),

        ("human", """
        Topic: {topic}
        Draft: {draft}

        Return the thoroughly edited and polished blog post.
        """)
    ]
)

def editor_agent(llm:ChatGroq,topic:str,draft:str)->str:
    chain = EDITOR_PROMPT | llm
    response = chain.invoke(
        {"topic": topic, "draft": draft})
    return response.content


