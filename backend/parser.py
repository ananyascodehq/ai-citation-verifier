import re

def extract_citations(text):
    """
    Extract citations of the form:
    [1] Attention Is All You Need, 2017
    """

    citations = []

    pattern = r"\[(\d+)\]\s*(.+?),\s*(\d{4})"
    matches = re.findall(pattern, text)

    for match in matches:
        citation_id, title, year = match

        # 🔥 IMPORTANT FIX: clean title
        clean_title = title.replace("[", "").replace("]", "").strip()

        citations.append({
            "id": citation_id,
            "title": clean_title,
            "year": year
        })

    return citations

# Regex explanation:
# \[(\d+)\]      -> citation number like [1]
# (.+?)          -> paper title (non-greedy)
# ,\s*(\d{4})    -> year