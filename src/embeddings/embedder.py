
import json
from datetime import datetime, timezone
from pathlib import Path

import yaml
from sentence_transformers import SentenceTransformer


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
    """Generate and save embeddings for all FAQ chunks."""

    config = load_config()

    embedding_config = config["embedding"]

    provider = embedding_config["provider"]
    model_name = embedding_config["model"]

    if provider != "sentence-transformers":
        raise ValueError(
            f"Unsupported embedding provider: {provider}"
        )

    print(f"Loading embedding model: {model_name}")

    model = SentenceTransformer(model_name)

    chunks = load_chunks()

    print(f"Loaded {len(chunks)} FAQ chunks.")

    texts = [chunk["content"] for chunk in chunks]

    print("Generating embeddings...")

    embeddings = model.encode(
        texts,
        convert_to_numpy=True,
        show_progress_bar=True,
    )

    embedding_dimension = int(embeddings.shape[1])
    embedded_at = datetime.now(timezone.utc).isoformat()

    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)

    with open(OUTPUT_PATH, "w", encoding="utf-8") as output_file:
        for chunk, vector in zip(chunks, embeddings):

            record = {
                "chunk_id": chunk["chunk_id"],
                "scheme": chunk["scheme"],
                "fact_type": chunk["fact_type"],
                "content": chunk["content"],
                "metadata": chunk["metadata"],
                "embedding_model": model_name,
                "embedding_dimension": embedding_dimension,
                "embedded_at": embedded_at,
                "embedding": vector.tolist(),
            }

            output_file.write(
                json.dumps(record, ensure_ascii=False) + "\n"
            )

    print("\nEmbedding generation completed!")
    print(f"Total chunks: {len(chunks)}")
    print(f"Embedding dimension: {embedding_dimension}")
    print(f"Saved embeddings to: {OUTPUT_PATH}")


if __name__ == "__main__":
    generate_embeddings()
