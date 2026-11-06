"""Load raw scraped text into LangChain Documents and persist the loaded stage."""
from __future__ import annotations

import csv
import json
from pathlib import Path

from langchain_core.documents import Document

ROOT = Path(__file__).resolve().parents[2]
RAW_DIR = ROOT / "data" / "raw"
PROCESSED_DIR = ROOT / "data" / "processed"
MANIFEST = RAW_DIR / "manifest.json"


def parse_raw_file(path: Path) -> Document | None:
    lines = path.read_text(encoding="utf-8").splitlines()
    metadata: dict[str, str] = {"source_file": path.name}
    body_start = None

    for index, line in enumerate(lines):
        if line.startswith("TITLE: "):
            metadata["title"] = line[len("TITLE: "):].strip()
        elif line.startswith("SOURCE_URL: "):
            metadata["source"] = line[len("SOURCE_URL: "):].strip()
        elif line.startswith("FETCHED_AT: "):
            metadata["fetched_at"] = line[len("FETCHED_AT: "):].strip()
        elif not line.strip() and "source" in metadata and "fetched_at" in metadata:
            body_start = index + 1
            break

    if body_start is None:
        print(f"[SKIP] Missing required metadata in {path.name}")
        return None
    content = "\n".join(lines[body_start:]).strip()
    if not content:
        print(f"[SKIP] Empty content in {path.name}")
        return None
    return Document(page_content=content, metadata=metadata)


def main() -> None:
    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    documents = []
    for raw_file in sorted(RAW_DIR.glob("*.txt")):
        doc = parse_raw_file(raw_file)
        if doc is not None:
            documents.append(doc)

    loaded_path = PROCESSED_DIR / "loaded_documents.jsonl"
    with loaded_path.open("w", encoding="utf-8") as handle:
        for index, doc in enumerate(documents):
            record = {
                "document_id": f"doc_{index:03d}",
                "page_content": doc.page_content,
                "metadata": doc.metadata,
            }
            handle.write(json.dumps(record, ensure_ascii=False) + "\n")

    manifest = json.loads(MANIFEST.read_text(encoding="utf-8")) if MANIFEST.exists() else []
    csv_path = PROCESSED_DIR / "source_list.csv"
    columns = ["url", "status", "title", "fetched_at", "file", "error"]
    with csv_path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=columns)
        writer.writeheader()
        for row in manifest:
            writer.writerow({key: row.get(key, "") for key in columns})

    print(f"Loaded {len(documents)} document(s).")
    for doc in documents:
        print(f"- {doc.metadata['source_file']}: {len(doc.page_content)} chars | {doc.metadata['source']}")
    print(f"Saved: {loaded_path}")
    print(f"Saved: {csv_path}")
    if not documents:
        raise SystemExit("No documents loaded. Run scraper and inspect data/raw/manifest.json first.")


if __name__ == "__main__":
    main()
