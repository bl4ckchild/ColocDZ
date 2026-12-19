"""Route technique de santé, utilisée aussi pour réveiller Render."""

from fastapi import APIRouter

router = APIRouter(tags=["technique"])


@router.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}
