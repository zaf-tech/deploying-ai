from assignment_chat.tools_web_search import format_search_results, is_web_search_configured


def test_format_search_results_formats_multiple_items():
    raw = {
        "results": [
            {"title": "Visa info", "content": "No visa needed for stays under 90 days.", "url": "https://example.com/a"},
            {"title": "Local events", "content": "A festival runs every July.", "url": "https://example.com/b"},
        ]
    }
    formatted = format_search_results(raw)
    assert "1. Visa info" in formatted
    assert "2. Local events" in formatted
    assert "https://example.com/a" in formatted


def test_format_search_results_respects_max_results():
    raw = {"results": [{"title": f"Item {i}", "content": "x", "url": "u"} for i in range(5)]}
    formatted = format_search_results(raw, max_results=2)
    assert formatted.count("Source:") == 2


def test_format_search_results_handles_no_results():
    assert format_search_results({"results": []}) == "No web results were found for that query."


def test_format_search_results_handles_missing_key():
    assert format_search_results({}) == "No web results were found for that query."


def test_is_web_search_configured_true_when_key_set(monkeypatch):
    monkeypatch.setenv("TAVILY_API_KEY", "fake-key")
    assert is_web_search_configured() is True


def test_is_web_search_configured_false_when_key_missing(monkeypatch):
    monkeypatch.delenv("TAVILY_API_KEY", raising=False)
    assert is_web_search_configured() is False
