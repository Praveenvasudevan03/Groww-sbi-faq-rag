
from pathlib import Path

import chromadb
import yaml
from sentence_transformers import SentenceTransformer


# Locate the main project directory
PROJECT_ROOT = Path(__file__).resolve().parents[2]


def load_config():
    """Load project configuration."""
    config_path = PROJECT_ROOT / "config" / "config.yaml"

    with config_path.open("r", encoding="utf-8") as file:
        return yaml.safe_load(file)


class Retriever:
    """Retrieve relevant fact chunks from the ChromaDB collection."""

    def __init__(self):
        config = load_config()

        embedding_config = config["embedding"]
        vector_config = config["vector_store"]
        retrieval_config = config["retrieval"]

        self.model_name = embedding_config["model"]
        self.top_k = int(retrieval_config["top_k"])

        persist_directory = (
            PROJECT_ROOT / vector_config["persist_directory"]
        )

        if not persist_directory.exists():
            raise FileNotFoundError(
                f"ChromaDB directory not found: {persist_directory}"
            )

        print(f"Loading embedding model: {self.model_name}")
        self.model = SentenceTransformer(self.model_name)

        print("Connecting to ChromaDB...")

        self.client = chromadb.PersistentClient(
            path=str(persist_directory)
        )

        self.collection = self.client.get_collection(
            name=vector_config["collection_name"]
        )

        if self.collection.count() == 0:
            raise ValueError("The ChromaDB collection is empty.")

        print(f"Connected to collection: {self.collection.name}")
        print(f"Available records: {self.collection.count()}")

    def detect_scheme(self, question):
        """Identify a scheme explicitly mentioned in the question."""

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
        """Identify the type of fact requested in the question."""

        question_lower = question.lower()

        fact_keywords = {
            "expense_ratio": [
                "expense ratio",
                "expense",
                "charges",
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
        }

        for fact_type, keywords in fact_keywords.items():
            if any(keyword in question_lower for keyword in keywords):
                return fact_type

        return None

    def search(self, question):
        """Retrieve relevant chunks with scheme and fact-type prioritization."""

        if not isinstance(question, str) or not question.strip():
            raise ValueError("Please provide a non-empty question.")

        question = question.strip()

        # Detect scheme and requested fact type.
        detected_scheme = self.detect_scheme(question)
        detected_fact_type = self.detect_fact_type(question)

        print(f"Detected scheme: {detected_scheme or 'All schemes'}")
        print(f"Detected fact type: {detected_fact_type or 'General search'}")

        # Generate question embedding using the same model.
        query_embedding = self.model.encode(
            question,
            normalize_embeddings=True
        ).tolist()

        # Apply scheme filtering when a scheme is identified.
        where_filter = None

        if detected_scheme:
            where_filter = {
                "scheme": detected_scheme
            }

        # Retrieve relevant chunks from ChromaDB.
        results = self.collection.query(
            query_embeddings=[query_embedding],
            n_results=min(self.top_k, self.collection.count()),
            where=where_filter,
            include=[
                "documents",
                "metadatas",
                "distances"
            ]
        )

        retrieved_chunks = []

        if not results["ids"] or not results["ids"][0]:
            print("No matching records found.")
            return retrieved_chunks

        # Prepare the retrieved chunks.
        for index, chunk_id in enumerate(results["ids"][0]):

            metadata = results["metadatas"][0][index]

            retrieved_chunks.append({
                "chunk_id": chunk_id,
                "content": results["documents"][0][index],
                "metadata": metadata,
                "distance": results["distances"][0][index],
                "source_url": metadata.get("source_url", ""),
                "scheme": metadata.get("scheme", ""),
                "fact_type": metadata.get("fact_type", ""),
            })

        # Prioritize the requested fact type.
        if detected_fact_type:
            retrieved_chunks.sort(
                key=lambda item: (
                    item["fact_type"] != detected_fact_type,
                    item["distance"]
                )
            )

        return retrieved_chunks


def main():
    """Run retrieval tests for all four SBI schemes."""

    retriever = Retriever()

    test_questions = [
        "What is the minimum SIP amount for SBI ELSS Tax Saver Fund?",
        "What is the exit load for SBI Flexicap Fund?",
        "What is the expense ratio of SBI Large Cap Fund?",
        "What is the benchmark of SBI Mid Cap Fund?",
    ]

    for question in test_questions:

        print("\n" + "=" * 70)
        print(f"Question: {question}")
        print("=" * 70)

        results = retriever.search(question)

        if not results:
            print("No relevant information found.")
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
