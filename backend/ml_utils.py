from sentence_transformers import SentenceTransformer
import numpy as np

# Load once at import time
model = SentenceTransformer("all-MiniLM-L6-v2")


def semantic_similarity(a: str, b: str) -> float:
    """
    Returns cosine similarity between two texts in [0, 1].
    """
    embeddings = model.encode([a, b])
    v1, v2 = embeddings

    return float(
        np.dot(v1, v2) / (np.linalg.norm(v1) * np.linalg.norm(v2))
    )
