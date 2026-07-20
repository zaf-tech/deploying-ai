import gradio as gr
from dotenv import load_dotenv
from langchain_core.messages import AIMessage, HumanMessage

from assignment_chat.guardrails import check_prompt_injection, check_restricted_topic
from assignment_chat.main import get_graph
from utils.logger import get_logger

load_dotenv(".env")
load_dotenv(".secrets")

_logs = get_logger(__name__)

graph = get_graph()


def format_history(history: list[dict]) -> list:
    """Converts Gradio's chat history (list of {role, content} dicts) to LangChain messages."""
    messages = []
    for msg in history:
        if msg["role"] == "user":
            messages.append(HumanMessage(content=msg["content"]))
        elif msg["role"] == "assistant":
            messages.append(AIMessage(content=msg["content"]))
    return messages


def travel_chat(message: str, history: list[dict]) -> str:
    refusal = check_restricted_topic(message) or check_prompt_injection(message)
    if refusal:
        _logs.info("Guardrail triggered; skipping model call")
        return refusal

    messages = format_history(history) + [HumanMessage(content=message)]
    response = graph.invoke({"messages": messages})
    return response["messages"][-1].content


chat = gr.ChatInterface(fn=travel_chat)

if __name__ == "__main__":
    _logs.info("Starting Compass Travel Concierge...")
    chat.launch()
