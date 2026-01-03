import requests
from parser import extract_citations

SEMANTIC_SCHOLAR_URL = "https://api.semanticscholar.org/graph/v1/paper/search"

import re

def normalize(text: str) -> str:
    """
    Normalize text for comparison:
    - lowercase
    - remove punctuation
    - collapse whitespace
    """
    text = text.lower()
    text = re.sub(r"[^a-z0-9\s]", "", text)
    text = re.sub(r"\s+", " ", text)
    return text.strip()


def verify_citations(text: str):
    citations = extract_citations(text)
    results = []

    for c in citations:
        signals = {
            "title_match": 0.0,
            "year_match": 0.0,
            "source_found": 0.0
        }

        # Guardrail
        if c["year"] < 1900:
            results.append(make_result(c, 20, "Fake", "Impossible publication year"))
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

                if normalize(paper["title"]) == c["title"]:
                    signals["title_match"] = 1.0
                else:
                    signals["title_match"] = 0.5

                if paper.get("year") == c["year"]:
                    signals["year_match"] = 1.0

        except Exception:
            pass

        score = compute_score(signals)
        status, reason = classify(score, signals)

        results.append({
            "citation": c["raw"],
            "score": score,
            "status": status,
            "reason": reason
        })

    return results

def compute_score(signals):
    return int(
        40 * signals["source_found"] +
        35 * signals["title_match"] +
        25 * signals["year_match"]
    )

def classify(score, signals):
    if score >= 80:
        return "Verified", "Title and year match a known academic source."
    if score >= 50:
        return "Suspicious", "Partial match found but metadata is incomplete."
    return "Fake", "No reliable academic source could be verified."

def make_result(citation, score, status, reason):
    return {
        "citation": citation,
        "score": score,
        "status": status,
        "reason": reason
    }
