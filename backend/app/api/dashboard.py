from fastapi import APIRouter, HTTPException

from app.services.dashboard_analytics import (
    get_dashboard_analytics,
)


router = APIRouter(
    prefix="/api/v1/dashboard",
    tags=["Dashboard Analytics"],
)


@router.get("/analytics")
def dashboard_analytics():
    """Retrieve transaction analytics for the dashboard."""

    try:
        return get_dashboard_analytics()
    except Exception as exc:
        raise HTTPException(
            status_code=500,
            detail="Unable to retrieve dashboard analytics.",
        ) from exc