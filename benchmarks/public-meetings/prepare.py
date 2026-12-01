"""Rebuild the selection fixtures from the linked first-party minutes."""
import argparse
import hashlib
import json
from pathlib import Path
from urllib.parse import urldefrag

import requests
from bs4 import BeautifulSoup


def download(url):
    for attempt in range(3):
        try:
            response = requests.get(url, timeout=(10, 60))
            response.raise_for_status()
            return response.content
        except (requests.Timeout, requests.ConnectionError):
            if attempt == 2:
                raise


def passage(record):
    url, anchor = urldefrag(record["url"])
    soup = BeautifulSoup(download(url), "html.parser")
    if anchor:
        text = soup.find(id=anchor).find_parent("section").get_text(" ", strip=True)
    else:
        paragraphs = [p.get_text(" ", strip=True) for p in soup.select("p")]
        matches = (next(p for p in paragraphs if start in p) for start in record["paragraph_starts"])
        text = " ".join(dict.fromkeys(matches))
    text = " ".join(text.split())
    if hashlib.sha256(text.encode()).hexdigest() != record["sha256"]:
        raise ValueError(f"Source passage changed at {url}. Review before comparing runs.")
    assert record["evidence_excerpt"] in text
    return text


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    manifest = Path(__file__).with_name("manifest.json")
    cases = []
    for record in json.loads(manifest.read_text(encoding="utf8")):
        cases.append([passage(record), record["claims"], record["gold"]])
        print(record["meeting"], flush=True)
    args.output.write_text(json.dumps(cases, ensure_ascii=False), encoding="utf8")


if __name__ == "__main__":
    main()
