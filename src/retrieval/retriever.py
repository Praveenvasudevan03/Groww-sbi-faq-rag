
import os
from pathlib import Path

import yaml
from dotenv import load_dotenv
from qdrant_client import QdrantClient, models
from sentence_transformers import SentenceTransformer


PROJECT_ROOT = Path(__file__).resolve().parents[2]
load_dotenv(PROJECT_ROOT / ".env")


def load_config():
    config_path = PROJECT_ROOT / "config" / "config.yaml"

    with config_path.open("r", encoding="utf-8") as file:
        return yaml.safe_load(file)


class Retriever:
    """Retrieve relevant fact chunks from Qdrant Cloud."""

    def __init__(self):
        config = load_config()

        embedding_config = config["embedding"]
        vector_config = config["vector_store"]
        retrieval_config = config["retrieval"]

        self.model_name = embedding_config["model"]
        self.top_k = int(retrieval_config["top_k"])
        self.collection_name = vector_config["collection_name"]

        url = os.getenv(vector_config["url_env"])
        api_key = os.getenv(vector_config["api_key_env"])

        if not url or not api_key:
            raise ValueError(
                "Qdrant credentials are missing from the .env file."
            )

        print(f"Loading embedding model: {self.model_name}")
        self.model = SentenceTransformer(self.model_name)

        print("Connecting to Qdrant Cloud...")

        self.client = QdrantClient(
            url=url,
            api_key=api_key,
            timeout=60
        )

        if not self.client.collection_exists(self.collection_name):
            raise ValueError(
                f"Qdrant collection not found: {self.collection_name}"
            )

        info = self.client.get_collection(self.collection_name)

        if info.points_count == 0:
            raise ValueError("The Qdrant collection is empty.")

        print(f"Connected to collection: {self.collection_name}")
        print(f"Available records: {info.points_count}")

    def detect_scheme(self, question):
        question_lower = question.lower()

        scheme_keywords = {
            "elss": "SBI ELSS Tax Saver Fund Direct Growth",
            "tax saver": "SBI ELSS Tax Saver Fund Direct Growth",
            "flexicap": "SBI Flexicap Fund Direct Growth",
            "flexi cap": "SBI Flexicap Fund Direct Growth",
            "large cap": "SBI Large Cap Direct Plan Growth",
            "largecap": "SBI Large Cap Direct Plan Growth",
            "mid cap": "SBI Mid Cap Direct Plan Growth",
            "midcap": "SBI Mid Cap Direct Plan Growth",
        }

        for keyword, scheme_name in scheme_keywords.items():
            if keyword in question_lower:
                return scheme_name

        return None

    def detect_fact_type(self, question):
        question_lower = question.lower()

        fact_keywords = {
            "expense_ratio": [
                "expense ratio",
                "expense",
                "annual cost",
            ],
            "exit_load": [
                "exit load",
                "redemption charge",
                "redeem",
                "withdrawal charge",
            ],
            "minimum_investments": [
                "minimum sip",
                "min sip",
                "sip amount",
                "minimum investment",
                "minimum amount",
                "minimum lumpsum",
                "minimum lump sum",
                "first investment",
                "second investment",
            ],
            "investment_objective_and_benchmark": [
                "benchmark",
                "benchmark index",
                "which index",
                "investment objective",
                "objective",
            ],
            "fund_manager": [
                "fund manager",
                "who manages",
                "managed by",
                "manager",
            ],
            "risk_description": [
                "risk",
                "riskometer",
                "risk level",
                "risk rating",
            ],
            "lock_in": [
                "lock-in",
                "lock in",
                "lockin",
            ],
            "statement_download": [
                "account statement",
                "download statement",
                "statement download",
                "how to download",
            ],
        }

        for fact_type, keywords in fact_keywords.items():
            if any(keyword in question_lower for keyword in keywords):
                return fact_type

        return None

    def search(self, question):
        if not isinstance(question, str) or not question.strip():
            raise ValueError("Please provide a non-empty question.")

        question = question.strip()

        detected_scheme = self.detect_scheme(question)
        detected_fact_type = self.detect_fact_type(question)

        print(f"Detected scheme: {detected_scheme or 'All schemes'}")
        print(f"Detected fact type: {detected_fact_type or 'General search'}")

        # If a specific fact type is not present in our dataset,
        # do not retrieve unrelated fact chunks.
        supported_fact_types = {
            "expense_ratio",
            "exit_load",
            "minimum_investments",
            "investment_objective_and_benchmark",
            "fund_manager",
            "risk_description",
        }

        if detected_fact_type and detected_fact_type not in supported_fact_types:
            return []

        query_embedding = self.model.encode(
            question,
            normalize_embeddings=True
        ).tolist()

        conditions = []

        if detected_scheme:
            conditions.append(
                models.FieldCondition(
                    key="scheme",
                    match=models.MatchValue(value=detected_scheme)
                )
            )

        if detected_fact_type:
            conditions.append(
                models.FieldCondition(
                    key="fact_type",
                    match=models.MatchValue(value=detected_fact_type)
                )
            )

        query_filter = (
            models.Filter(must=conditions)
            if conditions
            else None
        )

        results = self.client.query_points(
            collection_name=self.collection_name,
            query=query_embedding,
            query_filter=query_filter,
            limit=self.top_k,
            with_payload=True
        )

        retrieved_chunks = []

        for point in results.points:
            payload = point.payload or {}
            metadata = payload.get("metadata", {})

            retrieved_chunks.append({
                "chunk_id": payload.get("chunk_id", str(point.id)),
                "content": payload.get("content", ""),
                "metadata": metadata,
                "distance": 1 - point.score,
                "source_url": metadata.get("source_url", ""),
                "scheme": payload.get("scheme", ""),
                "fact_type": payload.get("fact_type", ""),
            })

        return retrieved_chunks


def main():
    retriever = Retriever()

    test_questions = [
        "What is the minimum SIP amount for SBI ELSS Tax Saver Fund?",
        "What is the exit load for SBI Flexicap Fund?",
        "What is the expense ratio of SBI Large Cap Fund?",
        "What is the benchmark of SBI Mid Cap Fund?",
        "What is the lock-in period for SBI ELSS Tax Saver Fund?",
        "How can I download my SBI Mutual Fund account statement?",
    ]

    for question in test_questions:
        print("\n" + "=" * 70)
        print(f"Question: {question}")
        print("=" * 70)

        results = retriever.search(question)

        if not results:
            print("No matching fact found in approved sources.")
            continue

        for rank, result in enumerate(results, start=1):
            print(f"\n--- Result {rank} ---")
            print(f"Chunk ID: {result['chunk_id']}")
            print(f"Scheme: {result['scheme']}")
            print(f"Fact type: {result['fact_type']}")
            print(f"Content:\n{result['content']}")
            print(f"Source: {result['source_url']}")
            print(f"Distance: {result['distance']:.4f}")


if __name__ == "__main__":
    main()
