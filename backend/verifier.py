import requests
import re
from parser import extract_citations

SEMANTIC_SCHOLAR_URL = "https://api.semanticscholar.org/graph/v1/paper/search"
CROSSREF_URL = "https://api.crossref.org/works"


def normalize(text: str) -> str:
    text = text.lower()
    text = re.sub(r"[^a-z0-9\s]", "", text)
    text = re.sub(r"\s+", " ", text)
    return text.strip()


def verify_with_crossref(title: str, year: int):
    signals = {
        "source_found": 0.0,
        "title_match": 0.0,
        "year_match": 0.0,
        "doi_found": 0.0
    }

    params = {
        "query.title": title,
        "filter": f"from-pub-date:{year}-01-01,until-pub-date:{year}-12-31",
        "rows": 1
    }

    try:
        r = requests.get(CROSSREF_URL, params=params, timeout=5)
        data = r.json()

        items = data.get("message", {}).get("items", [])
        if not items:
            return signals

        item = items[0]
        signals["source_found"] = 1.0

        if item.get("DOI"):
            signals["doi_found"] = 1.0

        if item.get("title") and len(item["title"]) > 0:
            crossref_title = normalize(item["title"][0])
            if crossref_title == normalize(title):
                signals["title_match"] = 1.0
            else:
                signals["title_match"] = 0.5

        issued = item.get("issued", {}).get("date-parts", [])
        if issued and issued[0][0] == year:
            signals["year_match"] = 1.0

    except Exception:
        pass

    return signals


def verify_citations(text: str):
    citations = extract_citations(text)
    results = []

    for c in citations:
        signals = {
            "source_found": 0.0,
            "title_match": 0.0,
            "year_match": 0.0,
            "doi_found": 0.0
        }

        if c["year"] < 1900:
            results.append(make_result(
                c["raw"], 20, "Fake", "Impossible publication year"
            ))
            continue

        params = {
            "query": c["title"],
            "limit": 1,
            "fields": "title,year"
        }

        try:
            r = requests.get(SEMANTIC_SCHOLAR_URL, params=params, timeout=5)
            data = r.json()

            if r.status_code == 200 and data.get("total", 0) > 0:
                paper = data["data"][0]
                signals["source_found"] = 1.0

                if normalize(paper["title"]) == normalize(c["title"]):
                    signals["title_match"] = 1.0
                else:
                    signals["title_match"] = 0.5

                if paper.get("year") == c["year"]:
                    signals["year_match"] = 1.0

        except Exception:
            pass

        # Tier-2 CrossRef fallback
        if signals["source_found"] == 0.0:
            crossref_signals = verify_with_crossref(c["title"], c["year"])
            for key in signals:
                signals[key] = max(signals[key], crossref_signals.get(key, 0.0))

        score = compute_score(signals)
        status, reason = classify(score, signals)

        results.append(make_result(
            c["raw"], score, status, reason
        ))

    return results


def compute_score(signals):
    return int(
        35 * signals["source_found"] +
        30 * signals["title_match"] +
        20 * signals["year_match"] +
        15 * signals["doi_found"]
    )


def classify(score, signals):
    if score >= 85:
        return "Verified", "Citation matches a published paper with consistent title, year, and DOI."

    if score >= 60:
        if signals["doi_found"]:
            return "Suspicious", "DOI found, but metadata is partially inconsistent."
        return "Suspicious", "Partial metadata match found across academic databases."

    return "Fake", "No reliable match found in major academic indexes."


def make_result(citation, score, status, reason):
    return {
        "citation": citation,
        "score": score,
        "status": status,
        "reason": reason
    }
