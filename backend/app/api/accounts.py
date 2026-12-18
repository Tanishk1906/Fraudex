
from typing import Literal

from fastapi import APIRouter, HTTPException, Query

from app.services.account_investigation import (
    get_account_summary,
    get_account_transactions,
    get_connected_accounts,
)

from app.services.relationship_tracing import (
    trace_two_hop_relationships,
)


router = APIRouter(
    prefix="/api/v1/accounts",
    tags=["Account Investigation"],
)


@router.get("/{account_id}")
def account_summary(account_id: str):
    """Retrieve an account's transaction activity summary."""

    result = get_account_summary(account_id)

    if result is None:
        raise HTTPException(
            status_code=404,
            detail="Account not found.",
        )

    return result


@router.get("/{account_id}/transactions")
def account_transactions(
    account_id: str,
    direction: Literal["incoming", "outgoing"],
    limit: int = Query(default=50, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    transaction_type: str | None = Query(
        default=None,
        pattern="^(PAYMENT|TRANSFER|CASH_OUT|CASH_IN|DEBIT)$",
    ),
    start_step: int | None = Query(default=None, ge=1),
    end_step: int | None = Query(default=None, ge=1),
):
    """Retrieve filtered and paginated account transactions."""

    if (
        start_step is not None
        and end_step is not None
        and start_step > end_step
    ):
        raise HTTPException(
            status_code=422,
            detail="start_step cannot exceed end_step.",
        )

    return get_account_transactions(
        account_id=account_id,
        direction=direction,
        limit=limit,
        offset=offset,
        transaction_type=transaction_type,
        start_step=start_step,
        end_step=end_step,
    )


@router.get("/{account_id}/connections")
def account_connections(
    account_id: str,
    limit: int = Query(default=50, ge=1, le=100),
):
    """Retrieve directly connected counterparties."""

    result = get_account_summary(account_id)

    if result is None:
        raise HTTPException(
            status_code=404,
            detail="Account not found.",
        )

    return get_connected_accounts(
        account_id=account_id,
        limit=limit,
    )


@router.get("/{account_id}/trace")
def account_relationship_trace(
    account_id: str,
    limit: int = Query(default=50, ge=1, le=100),
):
    """Trace chronological two-hop relationships from an account."""

    result = get_account_summary(account_id)

    if result is None:
        raise HTTPException(
            status_code=404,
            detail="Account not found.",
        )

    paths = trace_two_hop_relationships(
        source_account=account_id,
        limit=limit,
    )

    return {
        "source_account": account_id,
        "paths_found": len(paths),
        "paths": paths,
    }
