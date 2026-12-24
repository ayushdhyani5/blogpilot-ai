import os
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from dotenv import load_dotenv
from langchain_groq import ChatGroq
from langchain_core.prompts import ChatPromptTemplate
from langchain_community.utilities import GoogleSerperAPIWrapper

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

    return ChatGroq(
        model=model_name,
        temperature=temperature,
        api_key=api_key
    )


search = GoogleSerperAPIWrapper(k=5)


def web_search(topic: str, audience: str, feedback: str = "") -> str:
    queries = [
        f"{topic} latest statistics trends",
        f"{topic} for {audience} key facts",
    ]
    if feedback:
        queries.append(feedback)

    def run(q):
        try:
            return search.results(q)
        except Exception as e:
            print("Search failed:", e)
            return {}

    start = time.perf_counter()
    with ThreadPoolExecutor() as pool:
        results = list(pool.map(run, queries))  # keeps query order
    print(f"Search took {time.perf_counter() - start:.2f}s")

    chunks = []
    for data in results:
        for item in data.get("organic", [])[:4]:
            chunks.append(
                f"- {item.get('title')}\n"
                f"  {item.get('snippet')}\n"
                f"  Source: {item.get('link')}"
            )
    if not chunks:
        raise RuntimeError(
            "Web search returned no results. Check SERPER_API_KEY or try again."
        )
    return "\n".join(chunks)


RESEARCH_PROMPT = ChatPromptTemplate.from_messages(
    [
        ("system", """You are a research expert. Create a research report for a blog using ONLY the web search results provided.
        1. 5-7 key points the blog should cover
        2. Facts, stats and examples for each point, each followed by its source URL
        3. Suggested angle or hook for the blog
        Do not invent facts, names or stats that are not in the search results.
        If the results do not contain something the reviewer asked for, say so clearly.
        If a previous version is given, revise it according to the feedback instead of starting over.
        Be concise, use bullet points and do not write the full blog yet.

        - Do not use tables.
        - Write each key point as a short heading followed by bullet poi        nts.
        - Show sources as short Markdown links, like [Rutgers](url), and keep the URL exactly as given.
        """),

        ("human", """Topic: {topic}
        Audience: {audience}
        {revision_hints}

        Previous version:
        {previous}

        Web search results:
        {search_results}

        Write the research outline now.""")
    ]
)


def research_agent(
    llm: ChatGroq,
    topic: str,
    audience: str,
    feedback: str = "",
    previous: str = ""
) -> str:
    if feedback:
        revision_hints = f"The human gave this feedback on the previous version: {feedback}"
    else:
        revision_hints = "This is the first attempt."
        previous = "None"

    search_results = web_search(topic, audience, feedback)
    chain = RESEARCH_PROMPT | llm
    response = chain.invoke({
        "topic": topic,
        "audience": audience,
        "revision_hints": revision_hints,
        "previous": previous,
        "search_results": search_results,
    })
    return response.content


WRITER_PROMPT = ChatPromptTemplate.from_messages(
    [
        ("system", """You are a content writer. Write a comprehensive blog post on the given topic.
        - 500-600 words long
        - Structure: catchy title, engaging introduction, main body with key points, and conclusion
        - Tone: clear, friendly and engaging
        - Use Markdown format
        - Use only facts from the research notes
        - Link facts and stats to their source URL from the notes, as Markdown links
        - Never invent or alter a URL
        - Do not add a 'wordcount' line at the end
        - If a previous draft is given, apply the feedback to it and keep the parts the reviewer did not criticise
        """),

        ("human", """
        Topic: {topic}
        Audience: {audience}
        Research notes: {research}
        {revision_hints}

        Previous draft:
        {previous}

        Write the full blog post now.
        """)
    ]
)


def writer_agent(
    llm: ChatGroq,
    topic: str,
    audience: str,
    research: str,
    feedback: str = "",
    previous: str = ""
) -> str:
    if feedback:
        revision_hints = f"The human gave this feedback on the previous draft: {feedback}. Apply these changes."
    else:
        revision_hints = "This is the first attempt."
        previous = "None"

    chain = WRITER_PROMPT | llm
    response = chain.invoke({
        "topic": topic,
        "audience": audience,
        "research": research,
        "revision_hints": revision_hints,
        "previous": previous,
    })
    return response.content


EDITOR_PROMPT = ChatPromptTemplate.from_messages(
    [
        ("system", """You are a senior content editor. Thoroughly edit, polish, and elevate the given blog post so it is noticeably better than the draft.
        - Fix all grammar, spelling, and punctuation errors.
        - Tighten wordy sentences, cut filler, and improve clarity and flow.
        - Strengthen the hook, headings, transitions, and conclusion.
        - Make the tone natural, engaging, and human, not robotic or AI-like.
        - Improve Markdown formatting for readability (clear headings, short paragraphs, bullet points or bold highlights where helpful).
        - Do not return the draft unchanged; actively refine wording and structure.
        - Do not add new facts or change facts in the draft.
        - Keep all source links and their URLs exactly as they are.
        - Don't use overly complex language or fancy words.
        - Output only the final polished blog post, with no comments or explanations.
        """),

        ("human", """
        Topic: {topic}
        Draft: {draft}

        Return the thoroughly edited and polished blog post.
        """)
    ]
)


def editor_agent(llm: ChatGroq, topic: str, draft: str) -> str:
    chain = EDITOR_PROMPT | llm
    response = chain.invoke({"topic": topic, "draft": draft})
    return response.content