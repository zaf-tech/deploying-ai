from langchain_core.messages import HumanMessage, AIMessage

from assignment_chat.main import trim_history


def test_trim_history_keeps_all_messages_when_under_limit():
    messages = [HumanMessage(content="hi"), AIMessage(content="hello")]
    result = trim_history(messages, max_messages=10)
    assert len(result) == 2


def test_trim_history_trims_to_last_n_messages():
    messages = []
    for i in range(8):
        messages.append(HumanMessage(content=f"user {i}"))
        messages.append(AIMessage(content=f"assistant {i}"))
    result = trim_history(messages, max_messages=4)
    assert len(result) == 4
    assert result[-1].content == "assistant 7"


def test_trim_history_starts_on_human_message():
    messages = [
        HumanMessage(content="q1"), AIMessage(content="a1"),
        HumanMessage(content="q2"), AIMessage(content="a2"),
        HumanMessage(content="q3"),
    ]
    result = trim_history(messages, max_messages=3)
    assert isinstance(result[0], HumanMessage)
