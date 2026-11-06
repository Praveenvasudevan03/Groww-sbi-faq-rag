
import json
import re
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

RAW_DIR = Path("data/raw")
OUTPUT_DIR = Path("data/processed")
OUTPUT_FILE = OUTPUT_DIR / "chunks.jsonl"

TARGET_CHARS = 650
OVERLAP_CHARS = 100

# These are labels where the following line may contain the actual value.
FACT_LABELS = {
    "nav",
    "min. for sip",
    "minimum sip",
    "fund size (aum)",
    "expense ratio",
    "exit load",
    "benchmark",
    "fund manager",
    "riskometer",
    "risk",
    "minimum investment",
    "investment objective",
    "lock-in period",
}


def read_raw_documents():
    documents = []

    for path in sorted(RAW_DIR.glob("*.txt")):
        text = path.read_text(encoding="utf-8")

        metadata = {}
        content_lines = []

        for line in text.splitlines():
            if line.startswith("TITLE:"):
                metadata["title"] = line.replace("TITLE:", "", 1).strip()
            elif line.startswith("SOURCE_URL:"):
                metadata["source_url"] = line.replace(
                    "SOURCE_URL:", "", 1
                ).strip()
            elif line.startswith("FETCHED_AT:"):
                metadata["fetched_at"] = line.replace(
                    "FETCHED_AT:", "", 1
                ).strip()
            else:
                content_lines.append(line.strip())

        documents.append({
            "source_file": path.name,
            "metadata": metadata,
            "lines": content_lines,
        })

    return documents


def find_repeated_navigation_lines(documents):
    """
    Identify exact lines repeated across most source pages,
    but only within the initial navigation area.
    """
    counts = Counter()

    for document in documents:
        initial_lines = document["lines"][:75]

        for line in initial_lines:
            normalized = re.sub(r"\s+", " ", line).strip().lower()

            if len(normalized) >= 3:
                counts[normalized] += 1

    return {
        line
        for line, count in counts.items()
        if count >= 4
    }


def make_line_units(lines, repeated_navigation):
    """
    Keep a fact label and its following value together.
    Do not split the source into arbitrary individual characters.
    """
    units = []
    index = 0

    while index < len(lines):
        line = lines[index].strip()
        normalized = re.sub(r"\s+", " ", line).lower()

        if not line:
            index += 1
            continue

        # Remove repeated navigation only in the initial page area.
        if (
            index < 75
            and normalized in repeated_navigation
        ):
            index += 1
            continue

        # Preserve a known fact label with its next non-empty line.
        if normalized.rstrip(":") in FACT_LABELS:
            next_index = index + 1

            while (
                next_index < len(lines)
                and not lines[next_index].strip()
            ):
                next_index += 1

            if next_index < len(lines):
                value_line = lines[next_index].strip()
                units.append(f"{line}\n{value_line}")
                index = next_index + 1
                continue

        units.append(line)
        index += 1

    return units


def create_chunks(units):
    chunks = []
    current_units = []
    current_length = 0

    for unit in units:
        unit_length = len(unit) + 1

        if current_units and current_length + unit_length > TARGET_CHARS:
            chunks.append("\n".join(current_units))

            # Retain a small overlap from the previous chunk.
            overlap_units = []
            overlap_length = 0

            for previous_unit in reversed(current_units):
                if overlap_length + len(previous_unit) > OVERLAP_CHARS:
                    break

                overlap_units.insert(0, previous_unit)
                overlap_length += len(previous_unit)

            current_units = overlap_units
            current_length = sum(len(item) + 1 for item in current_units)

        current_units.append(unit)
        current_length += unit_length

    if current_units:
        chunks.append("\n".join(current_units))

    return chunks


def main():
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    documents = read_raw_documents()

    if not documents:
        raise SystemExit(
            "No raw text files found. Run the ingestion scraper first."
        )

    repeated_navigation = find_repeated_navigation_lines(documents)

    total_chunks = 0

    with OUTPUT_FILE.open("w", encoding="utf-8") as output:
        for document in documents:
            units = make_line_units(
                document["lines"],
                repeated_navigation,
            )

            chunks = create_chunks(units)

            for chunk_index, chunk_text in enumerate(chunks):
                record = {
                    "chunk_id": (
                        f"{Path(document['source_file']).stem}"
                        f"_chunk_{chunk_index:03d}"
                    ),
                    "text": chunk_text,
                    "metadata": {
                        "source_file": document["source_file"],
                        "title": document["metadata"].get("title", ""),
                        "source_url": document["metadata"].get(
                            "source_url", ""
                        ),
                        "fetched_at": document["metadata"].get(
                            "fetched_at", ""
                        ),
                        "chunk_index": chunk_index,
                        "created_at": datetime.now(
                            timezone.utc
                        ).isoformat(),
                    },
                }

                output.write(json.dumps(record, ensure_ascii=False) + "\n")
                total_chunks += 1

            print(
                f"[OK] {document['source_file']}: "
                f"{len(chunks)} chunks created"
            )

    print(f"\nTotal chunks created: {total_chunks}")
    print(f"Saved to: {OUTPUT_FILE}")


if __name__ == "__main__":
    main()
