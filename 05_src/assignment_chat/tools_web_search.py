import os

from langchain_core.tools import tool
from langchain_tavily import TavilySearch

from utils.logger import get_logger

_logs = get_logger(__name__)

WEB_SEARCH_UNAVAILABLE = (
    "Web search isn't configured right now, so I can't look that up live — "
    "ask me about a destination's facts or city guide instead."
)


def is_web_search_configured() -> bool:
    """True if a Tavily API key is present in the environment."""
    return bool(os.getenv("TAVILY_API_KEY"))


def format_search_results(raw: dict, max_results: int = 3) -> str:
    """Formats a Tavily search response into a short numbered text block for the model to read."""
    results = (raw or {}).get("results", [])[:max_results]
    if not results:
        return "No web results were found for that query."
    lines = []
    for i, item in enumerate(results, start=1):
        title = item.get("title", "Untitled")
        content = item.get("content", "").strip()
        url = item.get("url", "")
        lines.append(f"{i}. {title}: {content} (Source: {url})")
    return "\n".join(lines)


@tool
def search_travel_web(query: str) -> str:
    """
    Runs a single live web search for current travel information that changes over time,
    such as visa/entry requirements, local events, or safety advisories. Not for general
    destination facts or city recommendations — use the other tools for those.
    """
    if not is_web_search_configured():
        _logs.warning("search_travel_web called without TAVILY_API_KEY configured")
        return WEB_SEARCH_UNAVAILABLE
    _logs.debug(f"Searching the web for: {query}")
    search = TavilySearch(max_results=3)
    raw = search.invoke({"query": query})
    return format_search_results(raw)
