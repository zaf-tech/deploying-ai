import os

import chromadb
import pandas as pd
from chromadb.utils.embedding_functions import OpenAIEmbeddingFunction
from dotenv import load_dotenv
from langchain_core.tools import tool
from pydantic import BaseModel

from utils.clients import get_gateway_kwargs
from utils.logger import get_logger

load_dotenv(".env")
load_dotenv(".secrets")

_logs = get_logger(__name__)

_BASE_DIR = os.path.dirname(__file__)
CHROMA_PATH = os.path.join(_BASE_DIR, "chroma_store")
CSV_PATH = os.path.join(_BASE_DIR, "data", "city_guides.csv")
COLLECTION_NAME = "city_guides"
EMBEDDING_MODEL = os.getenv("EMBEDDING_MODEL", "text-embedding-3-small")

_collection = None


class CityGuideResult(BaseModel):
    """A city guide passage enriched with structured metadata."""
    city: str
    country: str
    region: str
    best_season: str
    budget_level: str
    passage: str


def make_city_id(city: str, country: str) -> str:
    """Builds the deterministic Chroma document id for a city/country pair."""
    return f"{city}_{country}".lower().replace(" ", "_")


def load_guides_df() -> pd.DataFrame:
    """Loads the city guide dataset and attaches the same id used in Chroma."""
    df = pd.read_csv(CSV_PATH)
    df["id"] = df.apply(lambda row: make_city_id(row["city"], row["country"]), axis=1)
    return df


def get_collection():
    """Returns (creating if needed) the module-level handle to the persisted Chroma collection."""
    global _collection
    if _collection is None:
        client = chromadb.PersistentClient(path=CHROMA_PATH)
        # chromadb's OpenAIEmbeddingFunction takes `api_base`, not `base_url` (it remaps
        # internally when building its own OpenAI client), so translate the key accordingly.
        embedding_kwargs = get_gateway_kwargs()
        if "base_url" in embedding_kwargs:
            embedding_kwargs["api_base"] = embedding_kwargs.pop("base_url")
        _collection = client.get_collection(
            name=COLLECTION_NAME,
            embedding_function=OpenAIEmbeddingFunction(
                model_name=EMBEDDING_MODEL,
                **embedding_kwargs,
            ),
        )
    return _collection


def enrich_with_metadata(query_result: dict, guides_df: pd.DataFrame) -> list[CityGuideResult]:
    """
    Combines a Chroma query result (ids + documents) with structured metadata
    (country, region, best_season, budget_level) looked up by id from the CSV-backed dataframe.
    """
    results = []
    ids = query_result.get("ids", [[]])[0]
    documents = query_result.get("documents", [[]])[0]
    indexed_df = guides_df.set_index("id")
    for doc_id, passage in zip(ids, documents):
        if doc_id not in indexed_df.index:
            continue
        row = indexed_df.loc[doc_id]
        results.append(
            CityGuideResult(
                city=row["city"],
                country=row["country"],
                region=row["region"],
                best_season=row["best_season"],
                budget_level=row["budget_level"],
                passage=passage,
            )
        )
    return results


@tool
def search_city_guides(query: str, n_results: int = 3) -> list[CityGuideResult]:
    """
    Searches a curated set of city travel guides using semantic similarity and returns
    the best-matching destinations with their region, best season to visit, and budget level.
    Use this when the user asks for destination ideas, "somewhere like X", or themed trip suggestions.
    """
    _logs.debug(f"Searching city guides for query: {query}")
    collection = get_collection()
    query_result = collection.query(query_texts=[query], n_results=n_results)
    guides_df = load_guides_df()
    return enrich_with_metadata(query_result, guides_df)
