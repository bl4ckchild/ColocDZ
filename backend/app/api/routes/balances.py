"""Routes des soldes et du plan de remboursement d'un groupe (S2-1)."""

from fastapi import APIRouter, HTTPException, status

from app.api.deps import CurrentUser, DbSession
from app.schemas.balance import BalanceRead, TransferRead
from app.services import balance_service as bs

router = APIRouter(prefix="/groups/{group_id}", tags=["soldes"])

_RESPONSES = {
    401: {"description": "Token absent, invalide ou expiré"},
    403: {"description": "Vous n'êtes pas membre de ce groupe"},
    404: {"description": "Groupe introuvable"},
}

# Correspondance erreur métier -> réponse HTTP (aucune règle métier dans les routes).
_ERRORS: dict[type[Exception], tuple[int, str]] = {
    bs.GroupNotFound: (status.HTTP_404_NOT_FOUND, "Groupe introuvable"),
    bs.NotGroupMember: (
        status.HTTP_403_FORBIDDEN,
        "Vous n'êtes pas membre de ce groupe",
    ),
}


def _http_error(exc: Exception) -> HTTPException:
    status_code, detail = _ERRORS[type(exc)]
    return HTTPException(status_code=status_code, detail=detail)


@router.get("/balances", response_model=list[BalanceRead], responses=_RESPONSES)
def list_balances(
    group_id: int, db: DbSession, current_user: CurrentUser
) -> list[BalanceRead]:
    try:
        views = bs.list_balances(db, group_id, current_user)
    except (bs.GroupNotFound, bs.NotGroupMember) as exc:
        raise _http_error(exc) from None
    return [BalanceRead.model_validate(v) for v in views]


@router.get("/settlement-plan", response_model=list[TransferRead], responses=_RESPONSES)
def get_settlement_plan(
    group_id: int, db: DbSession, current_user: CurrentUser
) -> list[TransferRead]:
    try:
        views = bs.get_settlement_plan(db, group_id, current_user)
    except (bs.GroupNotFound, bs.NotGroupMember) as exc:
        raise _http_error(exc) from None
    return [TransferRead.model_validate(v) for v in views]
