"""
One-time script that builds the persistent Chroma store for the city guides dataset.
Run from the `05_src` directory with the course's virtual environment:

    python -m assignment_chat.data.build_embeddings

Not required to be re-run to use the app: the built `chroma_store/` directory is
committed alongside the code. Re-run only if `city_guides.csv` changes.
"""
import chromadb
import pandas as pd
from chromadb.utils.embedding_functions import OpenAIEmbeddingFunction
from dotenv import load_dotenv

from assignment_chat.tools_city_guides import CHROMA_PATH, COLLECTION_NAME, CSV_PATH, EMBEDDING_MODEL, make_city_id
from utils.clients import get_gateway_kwargs
from utils.logger import get_logger

load_dotenv(".env")
load_dotenv(".secrets")

_logs = get_logger(__name__)


def build():
    df = pd.read_csv(CSV_PATH)
    ids = [make_city_id(row["city"], row["country"]) for _, row in df.iterrows()]
    documents = df["passage"].tolist()
    metadatas = [{"city": row["city"]} for _, row in df.iterrows()]

    client = chromadb.PersistentClient(path=CHROMA_PATH)
    existing = {c.name for c in client.list_collections()}
    if COLLECTION_NAME in existing:
        client.delete_collection(COLLECTION_NAME)

    # chromadb's OpenAIEmbeddingFunction takes `api_base`, not `base_url` (it remaps internally
    # when building its own OpenAI client), so translate the gateway kwargs' key accordingly.
    embedding_kwargs = get_gateway_kwargs()
    if "base_url" in embedding_kwargs:
        embedding_kwargs["api_base"] = embedding_kwargs.pop("base_url")

    collection = client.create_collection(
        name=COLLECTION_NAME,
        embedding_function=OpenAIEmbeddingFunction(
            model_name=EMBEDDING_MODEL,
            **embedding_kwargs,
        ),
    )
    collection.add(ids=ids, documents=documents, metadatas=metadatas)
    _logs.info(f"Embedded {len(ids)} city guides into '{COLLECTION_NAME}' at {CHROMA_PATH}")


if __name__ == "__main__":
    build()
