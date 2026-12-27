"""Routes des règlements (S2-5) : déclaration, consultation et résolution."""

from typing import Annotated

from fastapi import APIRouter, HTTPException, Path, status

from app.api.deps import CurrentUser, DbSession
from app.schemas.settlement import SettlementCreate, SettlementRead
from app.services import settlement_service as ss

router = APIRouter(tags=["règlements"])

SettlementId = Annotated[int, Path(description="Identifiant du règlement")]

_RESPONSES = {
    401: {"description": "Token absent, invalide ou expiré"},
    403: {"description": "Vous n'êtes pas autorisé à effectuer cette action"},
}

# Correspondance erreur métier -> réponse HTTP (aucune règle métier dans les routes).
_ERRORS: dict[type[Exception], tuple[int, str]] = {
    ss.GroupNotFound: (status.HTTP_404_NOT_FOUND, "Groupe introuvable"),
    ss.NotGroupMember: (
        status.HTTP_403_FORBIDDEN,
        "Vous n'êtes pas membre de ce groupe",
    ),
    ss.SettlementNotFound: (status.HTTP_404_NOT_FOUND, "Règlement introuvable"),
    ss.SettlementAlreadyPending: (
        status.HTTP_409_CONFLICT,
        "Un règlement est déjà en attente dans ce groupe",
    ),
    ss.SettlementNotPending: (
        status.HTTP_409_CONFLICT,
        "Ce règlement n'est plus en attente : son statut est définitif",
    ),
}


def _http_error(exc: Exception) -> HTTPException:
    if isinstance(exc, ss.InvalidSettlement):
        return HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, detail=str(exc))
    if isinstance(exc, ss.NotSettlementParty):
        return HTTPException(status.HTTP_403_FORBIDDEN, detail=str(exc))
    status_code, detail = _ERRORS[type(exc)]
    return HTTPException(status_code=status_code, detail=detail)


@router.get(
    "/groups/{group_id}/settlements",
    response_model=list[SettlementRead],
    responses={**_RESPONSES, 404: {"description": "Groupe introuvable"}},
)
def list_settlements(
    group_id: int, db: DbSession, current_user: CurrentUser
) -> list[SettlementRead]:
    try:
        views = ss.list_settlements(db, group_id, current_user)
    except (ss.GroupNotFound, ss.NotGroupMember) as exc:
        raise _http_error(exc) from None
    return [SettlementRead.model_validate(v) for v in views]


@router.post(
    "/groups/{group_id}/settlements",
    response_model=SettlementRead,
    status_code=status.HTTP_201_CREATED,
    responses={
        **_RESPONSES,
        404: {"description": "Groupe introuvable"},
        409: {"description": "Un règlement est déjà en attente"},
        422: {"description": "Montant ou créancier absent du plan de remboursement"},
    },
)
def declare_settlement(
    group_id: int, data: SettlementCreate, db: DbSession, current_user: CurrentUser
) -> SettlementRead:
    try:
        view = ss.declare_settlement(
            db, group_id, current_user, data.creditor_id, data.amount
        )
    except (
        ss.GroupNotFound,
        ss.NotGroupMember,
        ss.SettlementAlreadyPending,
        ss.InvalidSettlement,
    ) as exc:
        raise _http_error(exc) from None
    return SettlementRead.model_validate(view)


def _resolve(
    action: ss.Action, settlement_id: int, db: DbSession, current_user: CurrentUser
) -> SettlementRead:
    try:
        view = ss.resolve_settlement(db, settlement_id, current_user, action)
    except (
        ss.SettlementNotFound,
        ss.NotSettlementParty,
        ss.SettlementNotPending,
    ) as exc:
        raise _http_error(exc) from None
    return SettlementRead.model_validate(view)


_RESOLVE_RESPONSES = {
    **_RESPONSES,
    404: {"description": "Règlement introuvable"},
    409: {"description": "Le règlement n'est plus en attente"},
}


@router.post(
    "/settlements/{settlement_id}/confirm",
    response_model=SettlementRead,
    responses=_RESOLVE_RESPONSES,
    summary="Le créancier confirme avoir reçu le paiement",
)
def confirm_settlement(
    settlement_id: SettlementId, db: DbSession, current_user: CurrentUser
) -> SettlementRead:
    return _resolve("confirm", settlement_id, db, current_user)


@router.post(
    "/settlements/{settlement_id}/reject",
    response_model=SettlementRead,
    responses=_RESOLVE_RESPONSES,
    summary="Le créancier refuse le règlement déclaré",
)
def reject_settlement(
    settlement_id: SettlementId, db: DbSession, current_user: CurrentUser
) -> SettlementRead:
    return _resolve("reject", settlement_id, db, current_user)


@router.post(
    "/settlements/{settlement_id}/cancel",
    response_model=SettlementRead,
    responses=_RESOLVE_RESPONSES,
    summary="Le débiteur annule son règlement encore en attente",
)
def cancel_settlement(
    settlement_id: SettlementId, db: DbSession, current_user: CurrentUser
) -> SettlementRead:
    return _resolve("cancel", settlement_id, db, current_user)
