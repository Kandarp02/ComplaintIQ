"""Download and extract plain-text consumer help articles for ComplaintIQ RAG."""

from pathlib import Path
import re
import time
from urllib.parse import urlparse
from urllib.robotparser import RobotFileParser

import requests
import trafilatura

USER_AGENT = "ComplaintIQ-HelpDocFetcher/1.0 (educational portfolio project)"
REQUEST_DELAY_SECONDS = 2
URLS_FILE = Path("data/help_urls.txt")
OUTPUT_DIR = Path("data/help_docs")


def parse_urls_file(path: Path) -> list[str]:
    """Read URLs from a text file, ignoring `#` comments and blank lines."""
    urls: list[str] = []
    for raw_line in path.read_text(encoding="utf-8").splitlines():
        line = raw_line.split("#", 1)[0].strip()
        if line:
            urls.append(line)
    return urls


def url_to_slug(url: str) -> str:
    """Turn a URL path into a short, safe filename slug."""
    parsed = urlparse(url)
    parts = [part for part in parsed.path.split("/") if part]
    raw_slug = parts[-1] if parts else parsed.netloc
    slug = re.sub(r"[^a-zA-Z0-9_-]+", "-", raw_slug).strip("-").lower()
    return slug[:100] or "document"


def is_allowed_by_robots(
    url: str,
    cache: dict[str, RobotFileParser],
    session: requests.Session,
) -> bool:
    """Check whether our User-Agent is allowed to fetch `url` per robots.txt."""
    parsed = urlparse(url)
    origin = f"{parsed.scheme}://{parsed.netloc}"

    if origin not in cache:
        rp = RobotFileParser()
        robots_url = f"{origin}/robots.txt"
        try:
            resp = session.get(robots_url, timeout=15)
            if resp.status_code == 200:
                rp.parse(resp.text.splitlines())
            elif resp.status_code == 404:
                # No robots.txt means crawling is allowed by convention.
                rp.allow_all = True
            else:
                rp.disallow_all = True
        except requests.RequestException:
            rp.disallow_all = True
        cache[origin] = rp

    return cache[origin].can_fetch(USER_AGENT, url)


def fetch_and_extract(url: str, session: requests.Session) -> str | None:
    """Download a page and return its main article text via trafilatura."""
    response = session.get(url, timeout=20)
    response.raise_for_status()
    text = trafilatura.extract(
        response.text,
        include_comments=False,
        include_tables=True,
    )
    if not text:
        return None
    cleaned = text.strip()
    return cleaned or None


def main() -> None:
    """Fetch all help URLs, extract plain text, and print a summary."""
    if not URLS_FILE.exists():
        raise FileNotFoundError(f"URL list not found: {URLS_FILE}")

    urls = parse_urls_file(URLS_FILE)
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    session = requests.Session()
    session.headers.update({"User-Agent": USER_AGENT})
    robots_cache: dict[str, RobotFileParser] = {}

    saved: list[tuple[str, Path]] = []
    failed: list[tuple[str, str]] = []

    for index, url in enumerate(urls):
        if index > 0:
            time.sleep(REQUEST_DELAY_SECONDS)

        if not is_allowed_by_robots(url, robots_cache, session):
            failed.append((url, "Blocked by robots.txt"))
            continue

        try:
            body = fetch_and_extract(url, session)
            if not body:
                failed.append((url, "No main article text extracted"))
                continue

            slug = url_to_slug(url)
            out_path = OUTPUT_DIR / f"{slug}.txt"
            # Line 1 is always the source URL; the rest is plain extracted text.
            out_path.write_text(f"{url}\n{body}\n", encoding="utf-8")
            saved.append((url, out_path))
        except Exception as exc:
            failed.append((url, str(exc)))

    print("\n=== Help Docs Fetch Summary ===")
    print(f"Saved: {len(saved)} / {len(urls)}")
    for url, out_path in saved:
        print(f"  [OK] {out_path} <- {url}")

    print(f"Failed: {len(failed)} / {len(urls)}")
    for url, reason in failed:
        print(f"  [FAIL] {url} ({reason})")


if __name__ == "__main__":
    main()
