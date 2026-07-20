import requests
from langchain_core.tools import tool
from pydantic import BaseModel

from utils.logger import get_logger

_logs = get_logger(__name__)

COUNTRIES_INFO_URL = "https://countriesnow.space/api/v0.1/countries/info"
GEOCODING_URL = "https://geocoding-api.open-meteo.com/v1/search"
FORECAST_URL = "https://api.open-meteo.com/v1/forecast"


class DestinationBriefing(BaseModel):
    """Structured facts about a travel destination."""
    location: str
    available: bool
    capital: str | None = None
    currency: str | None = None
    temperature_c: float | None = None
    wind_speed_kph: float | None = None
    precipitation_mm: float | None = None
    note: str | None = None


def parse_country_facts(data: dict, location: str) -> dict:
    """
    Finds the matching country (by case-insensitive exact name match) in a
    countriesnow.space /countries/info response body and extracts capital/currency.
    """
    countries = data.get("data") or []
    location_lower = location.strip().lower()
    for country in countries:
        if (country.get("name") or "").strip().lower() == location_lower:
            return {
                "capital": country.get("capital") or None,
                "currency": country.get("currency") or None,
            }
    return {}


def parse_weather(data: dict) -> dict:
    """Extracts current temperature/wind/precipitation from an Open-Meteo forecast response body."""
    current = data.get("current") or {}
    return {
        "temperature_c": current.get("temperature_2m"),
        "wind_speed_kph": current.get("wind_speed_10m"),
        "precipitation_mm": current.get("precipitation"),
    }


def geocode_location(location: str) -> tuple[float, float] | None:
    """Looks up latitude/longitude for a place name using Open-Meteo's geocoding API."""
    response = requests.get(GEOCODING_URL, params={"name": location, "count": 1}, timeout=10)
    response.raise_for_status()
    results = response.json().get("results") or []
    if not results:
        return None
    return results[0]["latitude"], results[0]["longitude"]


def fetch_country_facts(location: str) -> dict:
    """Fetches capital/currency for a country name from countriesnow.space."""
    response = requests.get(COUNTRIES_INFO_URL, params={"returns": "currency,capital"}, timeout=10)
    if response.status_code != 200:
        return {}
    return parse_country_facts(response.json(), location)


def fetch_weather(lat: float, lon: float) -> dict:
    """Fetches current weather for a latitude/longitude from Open-Meteo."""
    params = {
        "latitude": lat,
        "longitude": lon,
        "current": "temperature_2m,wind_speed_10m,precipitation",
    }
    response = requests.get(FORECAST_URL, params=params, timeout=10)
    response.raise_for_status()
    return parse_weather(response.json())


@tool
def get_destination_briefing(location: str) -> DestinationBriefing:
    """
    Looks up factual travel information for a destination: capital city, currency,
    and current weather (temperature, wind, precipitation).
    `location` should be a country name for capital/currency facts, or a city or
    country name for weather, e.g. "Japan" or "Lisbon".
    """
    _logs.debug(f"Fetching destination briefing for {location}")
    try:
        facts = fetch_country_facts(location)
        coords = geocode_location(location)
        weather = fetch_weather(*coords) if coords else {}
        if not facts and not weather:
            return DestinationBriefing(
                location=location,
                available=False,
                note=f"No data found for '{location}'.",
            )
        return DestinationBriefing(location=location, available=True, **facts, **weather)
    except requests.RequestException as exc:
        _logs.warning(f"Destination briefing failed for {location}: {exc}")
        return DestinationBriefing(
            location=location,
            available=False,
            note="The destination lookup service is temporarily unavailable.",
        )
