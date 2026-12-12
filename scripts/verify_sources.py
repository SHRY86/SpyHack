"""Fetch each cited guidance page and confirm its stored quotes still appear.

Writes data/guidance_check.json. Only the public URLs are requested.
"""

import html
import json
import re
from datetime import date
from pathlib import Path

import httpx

PATH = Path("data/guidance.json")


def normal(text):
    text = html.unescape(re.sub(r"<[^>]+>", " ", text))
    text = text.replace("’", "'").replace("‘", "'").replace(" ", " ")
    text = re.sub(r"\s+", " ", text)
    return re.sub(r" ([,.;:])", r"\1", text).casefold()


def check(source):
    try:
        response = httpx.get(
            source["url"],
            timeout=20,
            follow_redirects=True,
            headers={"User-Agent": "Mozilla/5.0 (GoldenEar source check)"},
        )
    except httpx.HTTPError as exc:
        return {"status": "error", "detail": type(exc).__name__}
    page = normal(response.text)
    found = [q for q in source["quotes"] if normal(q) in page]
    return {
        "status": response.status_code,
        "final_url": str(response.url),
        "quotes_found": len(found),
        "quotes_total": len(source["quotes"]),
        "missing": [q for q in source["quotes"] if q not in found],
    }


if __name__ == "__main__":
    sources = json.loads(PATH.read_text())["sources"]
    result = {"date": date.today().isoformat(), "sources": {}}
    for key, source in sources.items():
        result["sources"][key] = check(source)
        r = result["sources"][key]
        print(key, r["status"], f"{r.get('quotes_found', 0)}/{r.get('quotes_total', 0)}")
    Path("data/guidance_check.json").write_text(json.dumps(result, indent=1) + "\n")
