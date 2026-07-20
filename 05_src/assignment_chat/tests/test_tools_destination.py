from assignment_chat.tools_destination import parse_country_facts, parse_weather


def test_parse_country_facts_extracts_expected_fields():
    sample = {
        "data": [
            {"name": "Portugal", "currency": "EUR", "capital": "Lisbon"},
            {"name": "Japan", "currency": "JPY", "capital": "Tokyo"},
        ]
    }
    result = parse_country_facts(sample, "Portugal")
    assert result == {"capital": "Lisbon", "currency": "EUR"}


def test_parse_country_facts_is_case_insensitive():
    sample = {"data": [{"name": "Portugal", "currency": "EUR", "capital": "Lisbon"}]}
    result = parse_country_facts(sample, "portugal")
    assert result == {"capital": "Lisbon", "currency": "EUR"}


def test_parse_country_facts_handles_no_match():
    sample = {"data": [{"name": "Portugal", "currency": "EUR", "capital": "Lisbon"}]}
    assert parse_country_facts(sample, "Atlantis") == {}


def test_parse_country_facts_handles_empty_response():
    assert parse_country_facts({"data": []}, "Portugal") == {}


def test_parse_weather_extracts_expected_fields():
    sample = {
        "current": {
            "temperature_2m": 18.4,
            "wind_speed_10m": 12.1,
            "precipitation": 0.0,
        }
    }
    result = parse_weather(sample)
    assert result == {
        "temperature_c": 18.4,
        "wind_speed_kph": 12.1,
        "precipitation_mm": 0.0,
    }


def test_parse_weather_handles_missing_current_block():
    assert parse_weather({}) == {
        "temperature_c": None,
        "wind_speed_kph": None,
        "precipitation_mm": None,
    }
