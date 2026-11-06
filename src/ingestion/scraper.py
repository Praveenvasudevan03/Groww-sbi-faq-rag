"""Fetch only the five explicitly approved Groww pages; never crawl links."""
from __future__ import annotations

import json
import re
import time
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlparse

import requests
from bs4 import BeautifulSoup

ROOT = Path(__file__).resolve().parents[2]
RAW_DIR = ROOT / "data" / "raw"
MANIFEST = RAW_DIR / "manifest.json"

ALLOWED_URLS = [
    "https://groww.in/mutual-funds/amc/sbi-mutual-funds",
    "https://groww.in/mutual-funds/sbi-large-cap-direct-plan-growth",
    "https://groww.in/mutual-funds/sbi-flexicap-fund-direct-growth",
    "https://groww.in/mutual-funds/sbi-elss-tax-saver-fund-direct-growth",
    "https://groww.in/mutual-funds/sbi-mid-cap-direct-plan-growth",
]
HEADERS = {"User-Agent": "Mozilla/5.0 (compatible; EducationalRAGDemo/1.0)"}
TIMEOUT_SECONDS = 25


def validate_allowed_url(url: str) -> None:
    if url not in ALLOWED_URLS:
        raise ValueError(f"URL is not in the approved allowlist: {url}")
    parsed = urlparse(url)
    if parsed.scheme != "https" or parsed.netloc != "groww.in":
        raise ValueError(f"Unexpected URL host/scheme: {url}")


def extract_page_text(html: str) -> tuple[str, str]:
    soup = BeautifulSoup(html, "html.parser")
    title = soup.title.get_text(" ", strip=True) if soup.title else "Untitled page"
    for element in soup(["script", "style", "noscript", "svg", "header", "footer", "nav"]):
        element.decompose()
    main = soup.find("main") or soup.body or soup
    text = main.get_text("\n", strip=True)
    text = re.sub(r"\n{3,}", "\n\n", text)
    text = re.sub(r"[ \t]{2,}", " ", text)
    return title, text.strip()


def scrape_one(session: requests.Session, url: str) -> dict:
    validate_allowed_url(url)
    response = session.get(
        url, headers=HEADERS, timeout=TIMEOUT_SECONDS, allow_redirects=False
    )
    if 300 <= response.status_code < 400:
        raise RuntimeError(
            f"Redirect returned (HTTP {response.status_code}); redirect was not followed."
        )
    response.raise_for_status()
    title, text = extract_page_text(response.text)
    if len(text) < 200:
        raise RuntimeError(
            "Insufficient text extracted; page may be JavaScript-rendered or access-restricted."
        )

    fetched_at = datetime.now(timezone.utc).isoformat()
    slug = url.rstrip("/").split("/")[-1]
    output = RAW_DIR / f"{slug}.txt"
    output.write_text(
        f"TITLE: {title}\nSOURCE_URL: {url}\nFETCHED_AT: {fetched_at}\n\n{text}\n",
        encoding="utf-8",
    )
    return {
        "url": url, "status": "success", "title": title,
        "fetched_at": fetched_at, "file": str(output.relative_to(ROOT)),
        "characters": len(text),
    }


def main() -> None:
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    results = []
    with requests.Session() as session:
        for index, url in enumerate(ALLOWED_URLS):
            try:
                item = scrape_one(session, url)
                print(f"[OK] {url} — {item['characters']} characters")
            except Exception as exc:
                item = {"url": url, "status": "failed",
                        "error": f"{type(exc).__name__}: {exc}"}
                print(f"[FAILED] {url} — {item['error']}")
            results.append(item)
            if index < len(ALLOWED_URLS) - 1:
                time.sleep(2)

    MANIFEST.write_text(json.dumps(results, indent=2), encoding="utf-8")
    succeeded = sum(x["status"] == "success" for x in results)
    print(f"\nFinished: {succeeded}/{len(ALLOWED_URLS)} pages saved.")
    print(f"Manifest: {MANIFEST}")
    if succeeded == 0:
        raise SystemExit("No pages were fetched successfully. Review access errors; do not bypass restrictions.")


if __name__ == "__main__":
    main()
