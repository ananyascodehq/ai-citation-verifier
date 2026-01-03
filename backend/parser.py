import re

def extract_citations(text: str):
    """
    Extract references like:
    [1] Attention Is All You Need, 2017
    """

    citations = []

    pattern = r"\[\d+\]\s*([^\n,]+),\s*(\d{4})"
    matches = re.findall(pattern, text, re.IGNORECASE)

    for title, year in matches:
        citations.append({
            "raw": f"{title}, {year}",
            "title": normalize_title(title),
            "year": int(year)
        })

    return citations


def normalize_title(title: str) -> str:
    return re.sub(r"[^a-z0-9\s]", "", title.lower()).strip()


# Regex explanation:
# \[(\d+)\]      -> citation number like [1]
# (.+?)          -> paper title (non-greedy)
# ,\s*(\d{4})    -> year