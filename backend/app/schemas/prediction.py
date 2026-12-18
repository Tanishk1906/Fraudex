
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator


TransactionType = Literal[
    "CASH_IN",
    "CASH_OUT",
    "DEBIT",
    "PAYMENT",
    "TRANSFER",
]


class TransactionPredictionRequest(BaseModel):
    model_config = ConfigDict(
        extra="forbid",
        json_schema_extra={
            "example": {
                "step": 249,
                "type": "CASH_OUT",
                "amount": 244486.46,
                "oldbalanceOrg": 250000.00,
                "newbalanceOrig": 5513.54,
                "oldbalanceDest": 100000.00,
                "newbalanceDest": 344486.46,
            }
        },
    )

    step: int = Field(ge=1, description="Transaction time step")

    type: TransactionType = Field(
        description="Transaction type"
    )

    amount: float = Field(
        ge=0,
        allow_inf_nan=False,
        description="Transaction amount",
    )

    oldbalanceOrg: float = Field(
        ge=0,
        allow_inf_nan=False,
    )

    newbalanceOrig: float = Field(
        ge=0,
        allow_inf_nan=False,
    )

    oldbalanceDest: float = Field(
        ge=0,
        allow_inf_nan=False,
    )

    newbalanceDest: float = Field(
        ge=0,
        allow_inf_nan=False,
    )

    @model_validator(mode="after")
    def validate_balances(self):
        if self.type != "CASH_IN":
            expected_origin_balance = (
                self.oldbalanceOrg - self.amount
            )
        else:
            expected_origin_balance = (
                self.oldbalanceOrg + self.amount
            )

        if expected_origin_balance < 0:
            raise ValueError(
                "Transaction amount exceeds the expected "
                "origin balance for this transaction type."
            )

        return self

class TransactionPredictionResponse(BaseModel):
    fraud_probability: float
    threshold: float
    prediction: Literal["FRAUD", "LEGITIMATE"]
    is_flagged: bool