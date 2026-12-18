
from fastapi import APIRouter, HTTPException

from app.schemas.prediction import (
    TransactionPredictionRequest,
    TransactionPredictionResponse,
)
from app.services.prediction_service import prediction_service


router = APIRouter(
    prefix="/api/v1/predictions",
    tags=["Fraud Prediction"],
)


@router.post(
    "",
    response_model=TransactionPredictionResponse,
)
def predict_transaction(
    transaction: TransactionPredictionRequest,
):
    try:
        result = prediction_service.predict(transaction)

        return TransactionPredictionResponse(**result)

    except RuntimeError as error:
        raise HTTPException(
            status_code=503,
            detail=str(error),
        ) from error

    except Exception as error:
        raise HTTPException(
            status_code=500,
            detail="Prediction could not be completed.",
        ) from error
