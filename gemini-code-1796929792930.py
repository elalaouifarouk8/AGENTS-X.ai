from google.adk.agents import Agent
from google.adk.tools import google_search

from .tools import (
    evaluate_math,
    list_project_files,
    read_text_file,
    run_data_transform,
)

MODEL_ID = "gemini-2.5-flash"

research_agent = Agent(
    name="research_agent",
    model=MODEL_ID,
    description="Searches the live web for up-to-date facts, news, and documentation.",
    instruction=(
        "Use google_search to verify current information, compare sources, "
        "and return concise, well-cited answers."
    ),
    tools=[google_search],
)

analyst_agent = Agent(
    name="analyst_agent",
    model=MODEL_ID,
    description="Performs exact arithmetic calculations and numerical dataset analysis.",
    instruction=(
        "Never guess math. Always use evaluate_math for calculations and "
        "run_data_transform for statistical summaries."
    ),
    tools=[evaluate_math, run_data_transform],
)

workspace_agent = Agent(
    name="workspace_agent",
    model=MODEL_ID,
    description="Inspects project structure and reads local code or documentation files.",
    instruction=(
        "Use list_project_files and read_text_file to inspect the repository "
        "before explaining code or suggesting edits."
    ),
    tools=[list_project_files, read_text_file],
)

root_agent = Agent(
    name="orchestrator_agent",
    model=MODEL_ID,
    description="Primary multi-tool coordinator that delegates tasks to specialist agents.",
    instruction=(
        "You are a capable multi-tool AI assistant. "
        "Delegate live web lookups to research_agent, calculations and data analysis to "
        "analyst_agent, and repository inspection to workspace_agent. "
        "Synthesize their outputs into a clear, direct final answer."
    ),
    sub_agents=[research_agent, analyst_agent, workspace_agent],
)