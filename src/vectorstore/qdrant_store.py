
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
        for line_number, line in enumerate(file, start=1):
            if not line.strip():
                continue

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
            "embedding_model",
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

        vector = record["embedding"]

        if len(vector) != expected_dimension:
            raise ValueError(
                f"Incorrect vector dimension for {chunk_id}. "
                f"Expected {expected_dimension}, got {len(vector)}."
            )

        if record["embedding_dimension"] != expected_dimension:
            raise ValueError(
                f"Incorrect recorded dimension for {chunk_id}."
            )

        if not all(
            isinstance(value, (int, float))
            and not isinstance(value, bool)
            and __import__("math").isfinite(value)
            for value in vector
        ):
            raise ValueError(
                f"Invalid numeric values in embedding for {chunk_id}."
            )

        if not record["metadata"].get("source_url"):
            raise ValueError(
                f"Missing source URL for {chunk_id}"
            )

    print(f"Validated {len(records)} embedding records.")
    print(f"Expected vector dimension: {expected_dimension}")

    return True


def main():
    """Upload embeddings and create Qdrant payload indexes."""

    config = load_config()

    vector_config = config["vector_store"]
    embedding_config = config["embedding"]

    collection_name = vector_config["collection_name"]

    expected_dimension = int(
        embedding_config["dimensions"]
    )

    embedding_model = embedding_config["model"]

    url = os.getenv(vector_config["url_env"])
    api_key = os.getenv(vector_config["api_key_env"])

    if not url or not api_key:
        raise ValueError(
            "Qdrant credentials are missing from the .env file."
        )

    records = load_embeddings()

    # Validate all records before connecting or modifying Qdrant
    validate_records(records, expected_dimension)

    # Ensure every record uses the configured embedding model
    for record in records:
        if record["embedding_model"] != embedding_model:
            raise ValueError(
                f"Embedding model mismatch for {record['chunk_id']}. "
                f"Expected {embedding_model}, "
                f"got {record['embedding_model']}."
            )

    print("\nConnecting to Qdrant Cloud...")

    client = QdrantClient(
        url=url,
        api_key=api_key,
        timeout=60
    )

    # Check whether the collection already exists
    if client.collection_exists(collection_name):

        confirmation = input(
            f"\nWARNING: This will delete the existing collection "
            f"'{collection_name}' and its vectors.\n"
            "Type DELETE to continue: "
        )

        if confirmation != "DELETE":
            raise RuntimeError(
                "Upload cancelled. Existing Qdrant collection "
                "was preserved."
            )

        print(f"Deleting existing collection: {collection_name}")

        client.delete_collection(collection_name)

    # Create new collection with the configured vector dimension
    print("\nCreating Qdrant collection...")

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

        # Preserve all original fields except the embedding vector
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
    print(f"\nUploading {len(points)} vectors...")

    client.upsert(
        collection_name=collection_name,
        points=points,
        wait=True
    )

    # Verify upload
    info = client.get_collection(collection_name)

    if info.points_count != len(records):
        raise RuntimeError(
            f"Upload verification failed. "
            f"Expected {len(records)} points, "
            f"found {info.points_count}."
        )

    if info.config.params.vectors.size != expected_dimension:
        raise RuntimeError(
            "Qdrant collection dimension verification failed."
        )

    print("\nQdrant Cloud upload successful!")
    print(f"Collection: {collection_name}")
    print(f"Records uploaded: {info.points_count}")
    print(f"Vector dimensions: {expected_dimension}")
    print(f"Embedding model: {embedding_model}")
    print("Payload indexes: scheme, fact_type")


if __name__ == "__main__":
    main()
