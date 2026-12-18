
from fastapi import FastAPI

from app.api.accounts import router as accounts_router

app = FastAPI(
    title="FraudEx API",
    description="Transaction fraud detection and account investigation platform.",
    version="1.0.0",
)

app.include_router(accounts_router)


@app.get("/")
def root():
    return {
        "message": "FraudEx API is running.",
        "status": "healthy",
    }


@app.get("/health")
def health_check():
    return {"status": "healthy"}
