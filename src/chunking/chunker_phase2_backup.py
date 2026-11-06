
import json
import re
from datetime import datetime, timezone
from pathlib import Path


RAW_DIR = Path("data/raw")
OUTPUT_FILE = Path("data/processed/faq_chunks.jsonl")

# Only these dedicated scheme pages are used for scheme-specific FAQ chunks.
# The broad AMC overview is deliberately excluded to avoid mixing scheme facts.
SCHEMES = {
    "sbi-elss-tax-saver-fund-direct-growth.txt":
        "SBI ELSS Tax Saver Fund Direct Growth",

    "sbi-flexicap-fund-direct-growth.txt":
        "SBI Flexicap Fund Direct Growth",

    "sbi-large-cap-direct-plan-growth.txt":
        "SBI Large Cap Direct Plan Growth",

    "sbi-mid-cap-direct-plan-growth.txt":
        "SBI Mid Cap Direct Plan Growth",
}


def read_source(path):
    """Read a raw source file and separate its metadata from page content."""
    text = path.read_text(encoding="utf-8")
    lines = text.splitlines()

    source_url = ""
    content_lines = []

    for line in lines:
        if line.startswith("SOURCE_URL:"):
            source_url = line.split(":", 1)[1].strip()
        elif line.startswith("TITLE:") or line.startswith("FETCHED_AT:"):
            continue
        else:
            content_lines.append(line.strip())

    return source_url, content_lines


def find_exact_line(lines, value):
    """Find the first line matching a heading exactly."""
    for index, line in enumerate(lines):
        if line.strip().lower() == value.lower():
            return index
    return None


def add_chunk(chunks, scheme, source_file, source_url, fact_type, content):
    """Add a clean, source-linked FAQ chunk."""
    content = "\n".join(
        line.strip() for line in content if line.strip()
    ).strip()

    if not content or not source_url:
        return

    chunks.append({
        "chunk_id": f"faq_chunk_{len(chunks) + 1:03d}",
        "scheme": scheme,
        "fact_type": fact_type,
        "content": content,
        "metadata": {
            "source_file": source_file,
            "source_url": source_url,
            "source_type": "Groww scheme page",
            "created_at": datetime.now(timezone.utc).isoformat(),
        },
    })


def extract_minimum_investments(
    lines, chunks, scheme, source_file, source_url
):
    start = find_exact_line(lines, "Minimum investments")

    if start is None:
        return

    section = []

    for line in lines[start:start + 12]:
        if line.lower() == "understand terms":
            break
        section.append(line)

    add_chunk(
        chunks, scheme, source_file, source_url,
        "minimum_investments", section
    )


def extract_exit_load(
    lines, chunks, scheme, source_file, source_url
):
    # Use the dedicated current exit-load section, not historical records.
    heading = find_exact_line(
        lines, "Exit load, stamp duty and tax"
    )

    if heading is None:
        return

    section = lines[heading + 1:heading + 7]

    exit_index = None

    for index, line in enumerate(section):
        if line.strip().lower() == "exit load":
            exit_index = index
            break

    if exit_index is None:
        return

    # Capture the exit-load label and its value only.
    selected = section[exit_index:exit_index + 2]

    add_chunk(
        chunks, scheme, source_file, source_url,
        "exit_load", selected
    )


def extract_objective_and_benchmark(
    lines, chunks, scheme, source_file, source_url
):
    objective_index = find_exact_line(lines, "Investment Objective")

    if objective_index is None:
        return

    benchmark_index = None

    for index in range(objective_index + 1, len(lines)):
        if lines[index].strip().lower() == "fund benchmark":
            benchmark_index = index
            break

    if benchmark_index is None:
        return

    # Keep the objective and benchmark together, but stop before
    # unrelated fund-house information.
    section = lines[objective_index:benchmark_index + 2]

    add_chunk(
        chunks, scheme, source_file, source_url,
        "investment_objective_and_benchmark", section
    )


def extract_fund_manager(
    lines, chunks, scheme, source_file, source_url
):
    start = find_exact_line(lines, "Fund management")

    if start is None:
        return

    section = []

    for line in lines[start:start + 12]:
        if line.strip().lower() == "education":
            break
        section.append(line)

    add_chunk(
        chunks, scheme, source_file, source_url,
        "fund_manager", section
    )


def extract_risk_fact(
    lines, chunks, scheme, source_file, source_url
):
    # Preserve the source's wording. Do not rename this as a riskometer.
    for line in lines:
        if "rated Very High risk" in line:
            match = re.search(
                r"The .*? is rated Very High risk\.",
                line
            )

            if match:
                add_chunk(
                    chunks, scheme, source_file, source_url,
                    "risk_description", [match.group(0)]
                )
                return


def extract_expense_ratio(
    lines, chunks, scheme, source_file, source_url
):
    # Only create a chunk if the dedicated page has an explicit label.
    for index, line in enumerate(lines):
        if "expense ratio" in line.lower():
            section = lines[index:index + 4]

            add_chunk(
                chunks, scheme, source_file, source_url,
                "expense_ratio", section
            )
            return


def main():
    chunks = []

    for filename, scheme in SCHEMES.items():
        path = RAW_DIR / filename

        if not path.exists():
            print(f"[SKIP] Missing source file: {filename}")
            continue

        source_url, lines = read_source(path)

        if not source_url:
            print(f"[SKIP] Missing source URL: {filename}")
            continue

        before = len(chunks)

        extract_minimum_investments(
            lines, chunks, scheme, filename, source_url
        )

        extract_exit_load(
            lines, chunks, scheme, filename, source_url
        )

        extract_objective_and_benchmark(
            lines, chunks, scheme, filename, source_url
        )

        extract_fund_manager(
            lines, chunks, scheme, filename, source_url
        )

        extract_risk_fact(
            lines, chunks, scheme, filename, source_url
        )

        extract_expense_ratio(
            lines, chunks, scheme, filename, source_url
        )

        print(
            f"[OK] {scheme}: "
            f"{len(chunks) - before} FAQ chunks created"
        )

    OUTPUT_FILE.parent.mkdir(parents=True, exist_ok=True)

    with OUTPUT_FILE.open("w", encoding="utf-8") as file:
        for chunk in chunks:
            file.write(json.dumps(chunk, ensure_ascii=False) + "\n")

    print(f"\nTotal FAQ chunks created: {len(chunks)}")
    print(f"Saved to: {OUTPUT_FILE}")


if __name__ == "__main__":
    main()
