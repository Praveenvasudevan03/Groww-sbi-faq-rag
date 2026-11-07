
import json
import os
from datetime import datetime, timezone
from pathlib import Path

import voyageai
import yaml
from dotenv import load_dotenv


# Locate the project root directory
PROJECT_ROOT = Path(__file__).resolve().parents[2]

# Input and output files
CONFIG_PATH = PROJECT_ROOT / "config" / "config.yaml"
INPUT_PATH = PROJECT_ROOT / "data" / "processed" / "faq_chunks.jsonl"
OUTPUT_PATH = PROJECT_ROOT / "data" / "processed" / "faq_embeddings.jsonl"


def load_config():
    """Load the project configuration."""
    with open(CONFIG_PATH, "r", encoding="utf-8") as file:
        return yaml.safe_load(file)


def load_chunks():
    """Load the cleaned FAQ chunks from JSONL."""
    chunks = []

    with open(INPUT_PATH, "r", encoding="utf-8") as file:
        for line_number, line in enumerate(file, start=1):
            if not line.strip():
                continue

            chunk = json.loads(line)

            required_fields = [
                "chunk_id",
                "scheme",
                "fact_type",
                "content",
                "metadata",
            ]

            for field in required_fields:
                if field not in chunk:
                    raise ValueError(
                        f"Missing field '{field}' on line {line_number}"
                    )

            if not chunk["content"].strip():
                raise ValueError(
                    f"Empty content on line {line_number}"
                )

            chunks.append(chunk)

    if not chunks:
        raise ValueError("No FAQ chunks found.")

    return chunks


def generate_embeddings():
    """Generate and save embeddings using Voyage AI."""

    load_dotenv(PROJECT_ROOT / ".env")

    config = load_config()
    embedding_config = config["embedding"]

    provider = embedding_config["provider"]
    model_name = embedding_config["model"]
    expected_dimension = int(embedding_config["dimensions"])

    if provider != "voyage":
        raise ValueError(f"Unsupported embedding provider: {provider}")

    api_key = os.getenv("VOYAGE_API_KEY")

    if not api_key:
        raise ValueError("VOYAGE_API_KEY is missing from .env")

    client = voyageai.Client(api_key=api_key)

    chunks = load_chunks()

    print(f"Loaded {len(chunks)} FAQ chunks.")
    print(f"Embedding model: {model_name}")

    texts = [chunk["content"] for chunk in chunks]

    print("Generating embeddings...")

    result = client.embed(
        texts=texts,
        model=model_name,
        input_type="document",
    )

    embeddings = result.embeddings

    if len(embeddings) != len(chunks):
        raise ValueError("Embedding count does not match chunk count.")

    embedded_at = datetime.now(timezone.utc).isoformat()

    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)

    with open(OUTPUT_PATH, "w", encoding="utf-8") as output_file:
        for chunk, vector in zip(chunks, embeddings):

            if len(vector) != expected_dimension:
                raise ValueError(
                    f"Expected {expected_dimension} dimensions, "
                    f"received {len(vector)} for {chunk['chunk_id']}"
                )

            record = {
                "chunk_id": chunk["chunk_id"],
                "scheme": chunk["scheme"],
                "fact_type": chunk["fact_type"],
                "content": chunk["content"],
                "metadata": chunk["metadata"],
                "embedding_model": model_name,
                "embedding_dimension": len(vector),
                "embedded_at": embedded_at,
                "embedding": vector,
            }

            output_file.write(
                json.dumps(record, ensure_ascii=False) + "\n"
            )

    print("\nEmbedding generation completed!")
    print(f"Total chunks: {len(chunks)}")
    print(f"Embedding dimension: {expected_dimension}")
    print(f"Saved embeddings to: {OUTPUT_PATH}")


if __name__ == "__main__":
    generate_embeddings()
