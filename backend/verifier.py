import requests
from parser import extract_citations

SEMANTIC_SCHOLAR_URL = "https://api.semanticscholar.org/graph/v1/paper/search"

def verify_citations(text):
    citations = extract_citations(text)
    results = []

    for c in citations:
        score = 40
        status = "Suspicious"  # default

        # 🚫 Guardrail: impossible publication year
        try:
            if int(c["year"]) < 1900:
                results.append({
                    "citation": c["title"],
                    "score": 20,
                    "status": "Fake"
                })
                continue
        except Exception:
            pass  # if year parsing fails, continue safely

        params = {
            "query": c["title"],
            "limit": 1,
            "fields": "title,year"
        }

        try:
            response = requests.get(SEMANTIC_SCHOLAR_URL, params=params, timeout=5)
            data = response.json()

            if response.status_code == 200 and data.get("total", 0) > 0:
                paper = data["data"][0]
                score = 60

                if paper.get("year"):
                    score += 20

                status = "Verified" if score >= 80 else "Suspicious"

        except Exception:
            # API failure → remain Suspicious
            score = 40
            status = "Suspicious"

        results.append({
            "citation": c["title"],
            "score": score,
            "status": status
        })

    return results
