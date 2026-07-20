import pandas as pd

from assignment_chat.tools_city_guides import make_city_id, enrich_with_metadata


def test_make_city_id_is_deterministic_and_url_safe():
    assert make_city_id("Cape Town", "South Africa") == "cape_town_south_africa"


def test_make_city_id_is_case_insensitive():
    assert make_city_id("Paris", "France") == make_city_id("PARIS", "FRANCE")


def _sample_df():
    return pd.DataFrame([
        {
            "id": "paris_france",
            "city": "Paris",
            "country": "France",
            "region": "Western Europe",
            "best_season": "Apr-Jun",
            "budget_level": "Mid-range",
        },
        {
            "id": "kyoto_japan",
            "city": "Kyoto",
            "country": "Japan",
            "region": "East Asia",
            "best_season": "Mar-May",
            "budget_level": "Mid-range",
        },
    ])


def test_enrich_with_metadata_attaches_structured_fields():
    query_result = {
        "ids": [["paris_france"]],
        "documents": [["Paris rewards slow travelers..."]],
    }
    results = enrich_with_metadata(query_result, _sample_df())
    assert len(results) == 1
    assert results[0].city == "Paris"
    assert results[0].country == "France"
    assert results[0].best_season == "Apr-Jun"
    assert results[0].passage == "Paris rewards slow travelers..."


def test_enrich_with_metadata_preserves_order_for_multiple_hits():
    query_result = {
        "ids": [["kyoto_japan", "paris_france"]],
        "documents": [["Kyoto text", "Paris text"]],
    }
    results = enrich_with_metadata(query_result, _sample_df())
    assert [r.city for r in results] == ["Kyoto", "Paris"]


def test_enrich_with_metadata_skips_unknown_ids():
    query_result = {
        "ids": [["unknown_place"]],
        "documents": [["some text"]],
    }
    results = enrich_with_metadata(query_result, _sample_df())
    assert results == []
