import json
from datetime import datetime, timezone
from pathlib import Path

import yaml
from fastembed import TextEmbedding


PROJECT_ROOT = Path(__file__).resolve().parents[2]


def load_config():
    config_path = PROJECT_ROOT / "config" / "config.yaml"

    with config_path.open("r", encoding="utf-8") as file:
        return yaml.safe_load(file)


def main():
    config = load_config()

    embedding_config = config["embedding"]

    model_name = embedding_config["model"]
    expected_dimension = int(embedding_config["dimensions"])

    chunks_path = (
        PROJECT_ROOT / "data" / "processed" / "faq_chunks.jsonl"
    )

    embeddings_path = (
        PROJECT_ROOT / "data" / "processed" / "faq_embeddings.jsonl"
    )

    if not chunks_path.exists():
        raise FileNotFoundError(
            f"FAQ chunks file not found: {chunks_path}"
        )

    print(f"Loading embedding model: {model_name}")

    model = TextEmbedding(model_name=model_name)

    records = []

    with chunks_path.open("r", encoding="utf-8") as file:
        for line in file:
            if not line.strip():
                continue

            records.append(json.loads(line))

    if not records:
        raise ValueError("No FAQ chunks found.")

    print(f"Loaded {len(records)} FAQ chunks.")
    print("Generating embeddings...")

    texts = [record["content"] for record in records]

    vectors = list(model.embed(texts))

    if len(vectors) != len(records):
        raise RuntimeError(
            "Embedding count does not match FAQ chunk count."
        )

    timestamp = datetime.now(timezone.utc).isoformat()

    with embeddings_path.open("w", encoding="utf-8") as file:
        for record, vector in zip(records, vectors):

            embedding = vector.tolist()

            if len(embedding) != expected_dimension:
                raise ValueError(
                    f"Incorrect vector dimension for "
                    f"{record['chunk_id']}: {len(embedding)}"
                )

            output_record = {
                **record,
                "embedding_model": model_name,
                "embedding_dimension": len(embedding),
                "embedded_at": timestamp,
                "embedding": embedding,
            }

            file.write(
                json.dumps(output_record, ensure_ascii=False) + "\n"
            )

    print("\nEmbedding generation successful!")
    print(f"Records: {len(records)}")
    print(f"Dimensions: {expected_dimension}")
    print(f"Output: {embeddings_path}")


if __name__ == "__main__":
    main()