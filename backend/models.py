from pydantic import BaseModel
from typing import List

class CitationResult(BaseModel):
    citation: str
    score: int
    status: str
    reason: str

class VerifyRequest(BaseModel):
    text: str

class VerifyResponse(BaseModel):
    results: List[CitationResult]
