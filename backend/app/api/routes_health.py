from datetime import datetime, timezone

from fastapi import APIRouter

router = APIRouter(tags=["health"])


@router.get("/health")
def health_check() -> dict[str, str]:
    return {
        "status": "ok",
        "service": "one90news-backend",
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }

