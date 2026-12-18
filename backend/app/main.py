
from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.api.accounts import router as accounts_router
from app.api.predictions import router as predictions_router
from app.services.prediction_service import prediction_service


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Load ML artifacts once during application startup.
    prediction_service.load_artifacts()

    yield


app = FastAPI(
    title="FraudEx API",
    description=(
        "Transaction fraud detection and account "
        "investigation platform."
    ),
    version="1.0.0",
    lifespan=lifespan,
)

app.include_router(accounts_router)
app.include_router(predictions_router)


@app.get("/")
def root():
    return {
        "message": "FraudEx API is running.",
        "status": "healthy",
    }


@app.get("/health")
def health_check():
    return {"status": "healthy"}
