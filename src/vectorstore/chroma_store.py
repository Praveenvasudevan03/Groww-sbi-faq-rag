
import json
import math
from pathlib import Path

import chromadb
import yaml


# Find the main project folder
PROJECT_ROOT = Path(__file__).resolve().parents[2]


def load_config():
    """Load project settings from config/config.yaml."""
    config_path = PROJECT_ROOT / "config" / "config.yaml"

    with config_path.open("r", encoding="utf-8") as file:
        return yaml.safe_load(file)


def load_embeddings(embeddings_path):
    """Read precomputed embeddings from the JSONL file."""
    records = []

    with embeddings_path.open("r", encoding="utf-8") as file:
        for line_number, line in enumerate(file, start=1):
            if not line.strip():
                continue

            try:
                records.append(json.loads(line))
            except json.JSONDecodeError as error:
                raise ValueError(
                    f"Invalid JSON on line {line_number}: {error}"
                ) from error

    if not records:
        raise ValueError("No embedding records were found.")

    return records


def prepare_records(records):
    """Validate records and prepare them for ChromaDB."""
    ids = []
    documents = []
    embeddings = []
    metadatas = []

    expected_model = None
    expected_dimension = None

    for record in records:
        required_fields = [
            "chunk_id",
            "content",
            "embedding",
            "embedding_model",
            "embedding_dimension",
            "metadata",
        ]

        for field in required_fields:
            if field not in record:
                raise ValueError(f"Missing required field: {field}")

        chunk_id = record["chunk_id"]
        content = record["content"]
        vector = record["embedding"]
        metadata = record["metadata"]

        if not isinstance(chunk_id, str) or not chunk_id.strip():
            raise ValueError("Every chunk must have a valid chunk_id.")

        if not isinstance(content, str) or not content.strip():
            raise ValueError(f"Chunk {chunk_id} has empty content.")

        if not isinstance(metadata, dict):
            raise ValueError(f"Metadata for {chunk_id} must be a dictionary.")

        if not metadata.get("source_url"):
            raise ValueError(f"Chunk {chunk_id} has no source URL.")

        model_name = record["embedding_model"]
        dimension = record["embedding_dimension"]

        if expected_model is None:
            expected_model = model_name
            expected_dimension = dimension
        elif model_name != expected_model or dimension != expected_dimension:
            raise ValueError("Embedding model or dimension is inconsistent.")

        if len(vector) != dimension:
            raise ValueError(
                f"Chunk {chunk_id} has {len(vector)} values; "
                f"expected {dimension}."
            )

        if not all(
            isinstance(value, (int, float)) and math.isfinite(value)
            for value in vector
        ):
            raise ValueError(f"Chunk {chunk_id} has an invalid embedding.")

        # ChromaDB metadata must contain simple values, not nested dictionaries.
        chroma_metadata = {
            "scheme": record.get("scheme", ""),
            "fact_type": record.get("fact_type", ""),
            "source_url": metadata.get("source_url", ""),
            "source_file": metadata.get("source_file", ""),
            "source_type": metadata.get("source_type", ""),
            "created_at": metadata.get("created_at", ""),
            "embedding_model": model_name,
            "embedding_dimension": dimension,
            "embedded_at": record.get("embedded_at", ""),
        }

        ids.append(chunk_id)
        documents.append(content)
        embeddings.append([float(value) for value in vector])
        metadatas.append(chroma_metadata)

    if len(ids) != len(set(ids)):
        raise ValueError("Duplicate chunk IDs found in embedding records.")

    return ids, documents, embeddings, metadatas, expected_dimension


def main():
    """Store the existing embeddings in persistent ChromaDB."""
    config = load_config()

    vector_config = config["vector_store"]

    collection_name = vector_config["collection_name"]
    persist_directory = PROJECT_ROOT / vector_config["persist_directory"]

    embeddings_path = PROJECT_ROOT / "data" / "processed" / "faq_embeddings.jsonl"

    if not embeddings_path.exists():
        raise FileNotFoundError(
            f"Embedding file not found: {embeddings_path}"
        )

    print("Loading precomputed embeddings...")
    records = load_embeddings(embeddings_path)

    ids, documents, embeddings, metadatas, dimension = prepare_records(records)

    print(f"Validated {len(ids)} embedding records.")
    print("Connecting to persistent ChromaDB...")

    persist_directory.mkdir(parents=True, exist_ok=True)

    client = chromadb.PersistentClient(path=str(persist_directory))

    collection = client.get_or_create_collection(
        name=collection_name,
        metadata={"hnsw:space": "cosine"},
    )

    # Upsert makes rerunning this script safe: existing IDs are updated.
    collection.upsert(
        ids=ids,
        documents=documents,
        embeddings=embeddings,
        metadatas=metadatas,
    )

    print("\nChromaDB storage completed successfully.")
    print(f"Collection name: {collection_name}")
    print(f"Records stored: {collection.count()}")
    print(f"Embedding dimensions: {dimension}")
    print(f"Database location: {persist_directory}")


if __name__ == "__main__":
    main()
