import requests
import re
from parser import extract_citations
from ml_utils import semantic_similarity

SEMANTIC_SCHOLAR_URL = "https://api.semanticscholar.org/graph/v1/paper/search"
CROSSREF_URL = "https://api.crossref.org/works"


def normalize(text: str) -> str:
    text = text.lower()
    text = re.sub(r"[^a-z0-9\s]", "", text)
    text = re.sub(r"\s+", " ", text)
    return text.strip()


# ---------------- TIER 2: CROSSREF ----------------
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

        if item.get("title"):
            sim = semantic_similarity(title, item["title"][0])
            if sim >= 0.90:
                signals["title_match"] = 1.0
            elif sim >= 0.75:
                signals["title_match"] = 0.6

        issued = item.get("issued", {}).get("date-parts", [])
        if issued and issued[0][0] == year:
            signals["year_match"] = 1.0

    except Exception:
        pass

    return signals


# ---------------- MAIN VERIFIER ----------------
def verify_citations(text: str):
    citations = extract_citations(text)
    results = []

    for c in citations:
        signals = {
            "source_found": 0.0,
            "title_match": 0.0,
            "year_match": 0.0,
            "doi_found": 0.0,
            "hallucination": 0.0
        }

        # Guardrail
        if c["year"] < 1900:
            results.append(make_result(
                c["raw"], 20, "Fake", "Impossible publication year"
            ))
            continue

        # -------- TIER 1: SEMANTIC SCHOLAR --------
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

                sim = semantic_similarity(c["title"], paper["title"])
                if sim >= 0.90:
                    signals["title_match"] = 1.0
                elif sim >= 0.75:
                    signals["title_match"] = 0.6

                if paper.get("year") == c["year"]:
                    signals["year_match"] = 1.0

        except Exception:
            pass

        # -------- TIER 2: CROSSREF FALLBACK --------
        if signals["source_found"] == 0.0:
            crossref = verify_with_crossref(c["title"], c["year"])
            for k in signals:
                signals[k] = max(signals[k], crossref.get(k, 0.0))

        # -------- HALLUCINATION RISK --------
        signals["hallucination"] = hallucination_risk(signals)

        score = compute_score(signals)
        status, reason = classify(score, signals)

        results.append(make_result(
            c["raw"], score, status, reason
        ))

    return results


# ---------------- SCORING ----------------
def compute_score(signals):
    base = (
        35 * signals["source_found"] +
        30 * signals["title_match"] +
        20 * signals["year_match"] +
        15 * signals["doi_found"]
    )

    penalty = 20 * signals["hallucination"]
    return max(0, int(base - penalty))


def classify(score, signals):
    if score >= 85:
        return "Verified", "High semantic similarity and reliable publication metadata."

    if score >= 60:
        if signals["hallucination"] > 0.6:
            return "Suspicious", "Citation shows patterns typical of AI hallucinations."
        return "Suspicious", "Partial semantic match found with incomplete metadata."

    return "Fake", "Low semantic similarity and no reliable academic source found."


def make_result(citation, score, status, reason):
    return {
        "citation": citation,
        "score": score,
        "status": status,
        "reason": reason
    }


def hallucination_risk(signals):
    if signals["source_found"] == 0:
        return 0.8
    if signals["title_match"] < 0.5 and signals["doi_found"] == 0:
        return 0.7
    if signals["year_match"] == 0 and signals["title_match"] < 0.6:
        return 0.6
    return 0.2
