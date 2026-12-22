
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.api.accounts import router as accounts_router
from app.api.predictions import router as predictions_router
from app.services.prediction_service import prediction_service
from app.api.dashboard import router as dashboard_router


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

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
    ],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.include_router(accounts_router)
app.include_router(predictions_router)
app.include_router(dashboard_router)

@app.get("/")
def root():
    return {
        "message": "FraudEx API is running.",
        "status": "healthy",
    }


@app.get("/health")
def health_check():
    return {"status": "healthy"}
