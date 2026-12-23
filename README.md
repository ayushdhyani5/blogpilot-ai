# BlogPilot AI

A multi-agent blog generator built with LangGraph, LangChain, Groq and Streamlit. AI agents research, write and edit your post, and you review the work along the way.

**Try it:** [Launch App](https://blogpilot-ai.streamlit.app/)

## Features

- **Research agent** searches the web (Serper) and builds an outline with source links
- **Writer agent** turns the approved research into a 500–600 word draft
- **Editor agent** polishes the approved draft
- **Human-in-the-loop** review of both research and draft, with up to 3 revisions each
- Download the final post as Markdown

## How it works

```mermaid
flowchart LR
    A[Research] --> B{Your review}
    B -- revise --> A
    B -- approve --> C[Writer]
    C --> D{Your review}
    D -- revise --> C
    D -- approve --> E[Editor]
    E --> F[Final blog]
```

## Run locally

You need Python 3.11 or later, a [Groq API key](https://console.groq.com/keys) and a [Serper API key](https://serper.dev/).

```bash
git clone https://github.com/ayushdhyani5/blogpilot-ai.git
cd blogpilot-ai
python -m venv .venv
```

Activate the environment:

```bash
# Windows (PowerShell)
.venv\Scripts\Activate.ps1

# macOS / Linux
source .venv/bin/activate
```

Install the dependencies:

```bash
pip install -r requirements.txt
```

Create a `.env` file in the project root:

```
GROQ_API_KEY=your_groq_key
SERPER_API_KEY=your_serper_key
```

Start the app:

```bash
streamlit run app.py
```

## Project structure

```
app.py            Streamlit interface
app/agent.py      Prompts, web search and the three agents
app/graph.py      LangGraph workflow and review steps
app/state.py      Shared state model
requirements.txt  Dependencies
```