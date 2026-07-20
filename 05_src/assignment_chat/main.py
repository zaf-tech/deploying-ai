import os

from dotenv import load_dotenv
from langchain.chat_models import init_chat_model
from langchain_core.messages import SystemMessage, trim_messages
from langgraph.graph import StateGraph, MessagesState, START
from langgraph.prebuilt.tool_node import ToolNode, tools_condition

from assignment_chat.prompts import return_instructions
from assignment_chat.tools_destination import get_destination_briefing
from assignment_chat.tools_city_guides import search_city_guides
from assignment_chat.tools_web_search import search_travel_web
from utils.clients import get_gateway_kwargs
from utils.logger import get_logger

_logs = get_logger(__name__)
load_dotenv(".env")
load_dotenv(".secrets")

MODEL = os.getenv("MODEL", "gpt-4o-mini")
MAX_HISTORY_MESSAGES = 10

chat_model = init_chat_model(f"openai:{MODEL}", **get_gateway_kwargs())
tools = [get_destination_briefing, search_city_guides, search_travel_web]
instructions = return_instructions()


def trim_history(messages: list, max_messages: int = MAX_HISTORY_MESSAGES) -> list:
    """Keeps only the most recent max_messages messages, starting on a human turn."""
    return trim_messages(
        messages,
        max_tokens=max_messages,
        token_counter=len,
        strategy="last",
        start_on="human",
    )


def call_model(state: MessagesState):
    """LLM decides whether to call a tool or respond directly."""
    trimmed = trim_history(state["messages"])
    response = chat_model.bind_tools(tools).invoke([SystemMessage(content=instructions)] + trimmed)
    return {"messages": [response]}


def get_graph():
    builder = StateGraph(MessagesState)
    builder.add_node(call_model)
    builder.add_node(ToolNode(tools))
    builder.add_edge(START, "call_model")
    builder.add_conditional_edges("call_model", tools_condition)
    builder.add_edge("tools", "call_model")
    return builder.compile()
