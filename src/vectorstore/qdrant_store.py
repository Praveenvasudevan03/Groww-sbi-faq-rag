
import json
import os
import uuid
from pathlib import Path

import yaml
from dotenv import load_dotenv
from qdrant_client import QdrantClient, models


# Locate project directory
PROJECT_ROOT = Path(__file__).resolve().parents[2]

# Load environment variables
load_dotenv(PROJECT_ROOT / ".env")


def load_config():
    """Load project configuration."""

    config_path = PROJECT_ROOT / "config" / "config.yaml"

    with config_path.open("r", encoding="utf-8") as file:
        return yaml.safe_load(file)


def load_embeddings():
    """Load precomputed embeddings from JSONL."""

    embeddings_path = (
        PROJECT_ROOT
        / "data"
        / "processed"
        / "faq_embeddings.jsonl"
    )

    records = []

    with embeddings_path.open("r", encoding="utf-8") as file:
        for line in file:
            if line.strip():
                records.append(json.loads(line))

    if not records:
        raise ValueError("No embeddings found.")

    return records


def validate_records(records, expected_dimension):
    """Validate embeddings before uploading."""

    seen_ids = set()

    for record in records:
        required_fields = [
            "chunk_id",
            "scheme",
            "fact_type",
            "content",
            "metadata",
            "embedding",
            "embedding_dimension",
        ]

        for field in required_fields:
            if field not in record:
                raise ValueError(
                    f"Missing required field: {field}"
                )

        chunk_id = record["chunk_id"]

        if chunk_id in seen_ids:
            raise ValueError(
                f"Duplicate chunk ID found: {chunk_id}"
            )

        seen_ids.add(chunk_id)

        if len(record["embedding"]) != expected_dimension:
            raise ValueError(
                f"Incorrect embedding dimension for {chunk_id}"
            )

        if record["embedding_dimension"] != expected_dimension:
            raise ValueError(
                f"Incorrect recorded dimension for {chunk_id}"
            )

        if not record["metadata"].get("source_url"):
            raise ValueError(
                f"Missing source URL for {chunk_id}"
            )

    print(f"Validated {len(records)} embedding records.")

    return True


def main():
    """Upload embeddings and create Qdrant payload indexes."""

    config = load_config()

    vector_config = config["vector_store"]
    embedding_config = config["embedding"]

    collection_name = vector_config["collection_name"]

    expected_dimension = int(
        config["embedding"].get("dimension", 384)
    )

    url = os.getenv(vector_config["url_env"])
    api_key = os.getenv(vector_config["api_key_env"])

    if not url or not api_key:
        raise ValueError(
            "Qdrant credentials are missing from the .env file."
        )

    records = load_embeddings()

    validate_records(records, expected_dimension)

    # Connect to Qdrant Cloud
    client = QdrantClient(
        url=url,
        api_key=api_key,
        timeout=60
    )

    # Delete existing collection before a full re-upload
    if client.collection_exists(collection_name):
        print(f"Deleting existing collection: {collection_name}")
        client.delete_collection(collection_name)

    # Create collection
    client.create_collection(
        collection_name=collection_name,
        vectors_config=models.VectorParams(
            size=expected_dimension,
            distance=models.Distance.COSINE
        )
    )

    # Create keyword payload index for scheme filtering
    client.create_payload_index(
        collection_name=collection_name,
        field_name="scheme",
        field_schema=models.PayloadSchemaType.KEYWORD,
        wait=True
    )

    # Create keyword payload index for fact-type filtering
    client.create_payload_index(
        collection_name=collection_name,
        field_name="fact_type",
        field_schema=models.PayloadSchemaType.KEYWORD,
        wait=True
    )

    print("Payload indexes created: scheme, fact_type")

    # Prepare Qdrant points
    points = []

    for record in records:

        # Generate deterministic UUID from original chunk ID
        point_id = str(
            uuid.uuid5(
                uuid.NAMESPACE_DNS,
                record["chunk_id"]
            )
        )

        # Keep all original fields except the embedding vector
        payload = {
            key: value
            for key, value in record.items()
            if key != "embedding"
        }

        points.append(
            models.PointStruct(
                id=point_id,
                vector=record["embedding"],
                payload=payload
            )
        )

    # Upload points
    client.upsert(
        collection_name=collection_name,
        points=points,
        wait=True
    )

    # Verify upload
    info = client.get_collection(collection_name)

    print("\nQdrant Cloud upload successful!")
    print(f"Collection: {collection_name}")
    print(f"Records uploaded: {info.points_count}")
    print(f"Vector dimensions: {expected_dimension}")
    print("Payload indexes: scheme, fact_type")


if __name__ == "__main__":
    main()
