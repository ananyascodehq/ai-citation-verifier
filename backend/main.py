from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from models import VerifyRequest, VerifyResponse
from verifier import verify_citations

app = FastAPI()   # 👈 THIS LINE MUST EXIST

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.post("/verify", response_model=VerifyResponse)
def verify(req: VerifyRequest):
    results = verify_citations(req.text)
    return {"results": results}