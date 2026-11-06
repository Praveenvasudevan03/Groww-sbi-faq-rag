
import json
import re
from datetime import datetime, timezone
from pathlib import Path


RAW_DIR = Path("data/raw")
OUTPUT_FILE = Path("data/processed/faq_chunks.jsonl")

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


def read_lines(path):
    return path.read_text(encoding="utf-8").splitlines()


def find_heading(lines, heading):
    for i, line in enumerate(lines):
        if line.strip().lower() == heading.lower():
            return i
    return -1


def extract_minimum_investments(lines):
    start = find_heading(lines, "Minimum investments")
    if start == -1:
        return None

    result = []

    for line in lines[start:start + 7]:
        text = line.strip()

        if text and text.lower() != "understand terms":
            result.append(text)

    return "\n".join(result)


def extract_exit_load(lines):
    start = find_heading(lines, "Exit load, stamp duty and tax")
    if start == -1:
        return None

    for i in range(start + 1, min(start + 6, len(lines))):
        if lines[i].strip().lower() == "exit load":
            if i + 1 < len(lines):
                return "Exit load\n" + lines[i + 1].strip()

    return None


def extract_objective_and_benchmark(lines):
    start = find_heading(lines, "Investment Objective")
    benchmark = find_heading(lines, "Fund benchmark")

    if start == -1 or benchmark == -1 or benchmark <= start:
        return None

    content = [line.strip() for line in lines[start:benchmark + 2]]
    return "\n".join(line for line in content if line)


def extract_fund_manager(lines):
    start = find_heading(lines, "Fund management")
    if start == -1:
        return None

    # The manager's name is the first non-empty line after initials.
    for line in lines[start + 1:start + 5]:
        text = line.strip()

        if not text:
            continue

        if re.fullmatch(r"[A-Z]{1,3}", text):
            continue

        if text.lower() in {"view details", "education"}:
            continue

        return "Fund manager\n" + text

    return None


def extract_risk(lines, scheme):
    for line in lines:
        text = line.strip()
        if scheme in text and "rated Very High risk" in text:
            return text

    return None


def extract_expense_ratio(lines):
    for i, line in enumerate(lines):
        if line.strip().lower() == "expense ratio":
            # Find the next non-empty line containing a percentage.
            for following in lines[i + 1:i + 4]:
                value = following.strip()
                if value and re.fullmatch(r"\d+(?:\.\d+)?%", value):
                    return "Expense ratio\n" + value

    return None


def add_chunk(chunks, scheme, fact_type, content, source_file):
    if not content:
        print(f"[WARNING] Missing {fact_type} for {scheme}")
        return

    source_url = (
        "https://groww.in/mutual-funds/"
        + source_file.removesuffix(".txt")
    )

    # The ELSS and Flexicap source filenames already use the correct URL slug.
    # The other filenames also match their approved URLs.
    chunk_id = f"faq_chunk_{len(chunks) + 1:03d}"

    chunks.append({
        "chunk_id": chunk_id,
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


def main():
    chunks = []

    extractors = [
        ("minimum_investments", extract_minimum_investments),
        ("exit_load", extract_exit_load),
        ("investment_objective_and_benchmark",
         extract_objective_and_benchmark),
        ("fund_manager", extract_fund_manager),
        ("risk_description", extract_risk),
        ("expense_ratio", extract_expense_ratio),
    ]

    for filename, scheme in SCHEMES.items():
        path = RAW_DIR / filename

        if not path.exists():
            print(f"[WARNING] Missing raw file: {path}")
            continue

        lines = read_lines(path)

        for fact_type, extractor in extractors:
            if fact_type == "risk_description":
                content = extractor(lines, scheme)
            else:
                content = extractor(lines)

            add_chunk(
                chunks,
                scheme,
                fact_type,
                content,
                filename,
            )

        print(f"[OK] {scheme}: processed")

    OUTPUT_FILE.parent.mkdir(parents=True, exist_ok=True)

    with OUTPUT_FILE.open("w", encoding="utf-8") as file:
        for chunk in chunks:
            file.write(json.dumps(chunk, ensure_ascii=False) + "\n")

    print(f"\nTotal FAQ chunks created: {len(chunks)}")
    print(f"Saved to: {OUTPUT_FILE}")


if __name__ == "__main__":
    main()
