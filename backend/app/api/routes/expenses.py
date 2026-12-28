"""Routes des dépenses d'un groupe (S1-8) : création et consultation."""

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status

from app.api.deps import CurrentUser, DbSession
from app.api.routes.exchange_rates import get_exchange_rate_service
from app.schemas.expense import ExpenseCreate, ExpenseRead
from app.services import expense_edit_service as edit
from app.services import expense_service as es
from app.services.exchange_rate_service import ExchangeRateService, RateUnavailable

router = APIRouter(prefix="/groups/{group_id}/expenses", tags=["dépenses"])

RateService = Annotated[ExchangeRateService, Depends(get_exchange_rate_service)]

_RESPONSES = {
    401: {"description": "Token absent, invalide ou expiré"},
    403: {"description": "Vous n'êtes pas membre de ce groupe"},
    404: {"description": "Groupe introuvable"},
}

# Correspondance erreur métier -> réponse HTTP (aucune règle métier dans les routes).
_ERRORS: dict[type[Exception], tuple[int, str]] = {
    es.GroupNotFound: (status.HTTP_404_NOT_FOUND, "Groupe introuvable"),
    es.NotGroupMember: (
        status.HTTP_403_FORBIDDEN,
        "Vous n'êtes pas membre de ce groupe",
    ),
    es.GroupLocked: (
        status.HTTP_409_CONFLICT,
        "Un règlement est en attente : les dépenses du groupe sont verrouillées",
    ),
    es.MembershipChanged: (
        status.HTTP_409_CONFLICT,
        "Un membre de cette dépense a quitté le groupe. Actualisez la liste",
    ),
    RateUnavailable: (
        status.HTTP_503_SERVICE_UNAVAILABLE,
        "Taux de change indisponible pour le moment. Réessayez plus tard.",
    ),
}


def _http_error(exc: Exception) -> HTTPException:
    if isinstance(exc, es.InvalidExpense | es.InvalidRateRequest):
        return HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, detail=str(exc))
    status_code, detail = _ERRORS[type(exc)]
    return HTTPException(status_code=status_code, detail=detail)


@router.get("", response_model=list[ExpenseRead], responses=_RESPONSES)
def list_expenses(
    group_id: int, db: DbSession, current_user: CurrentUser
) -> list[ExpenseRead]:
    try:
        views = es.list_expenses(db, group_id, current_user)
    except (es.GroupNotFound, es.NotGroupMember) as exc:
        raise _http_error(exc) from None
    return [ExpenseRead.model_validate(v) for v in views]


@router.post(
    "",
    response_model=ExpenseRead,
    status_code=status.HTTP_201_CREATED,
    responses={
        **_RESPONSES,
        409: {"description": "Règlement en attente, ou membre parti entre-temps"},
        422: {"description": "Données invalides (parts, date, membres)"},
        503: {"description": "Aucun taux de change disponible"},
    },
)
def create_expense(
    group_id: int,
    data: ExpenseCreate,
    db: DbSession,
    current_user: CurrentUser,
    rate_service: RateService,
) -> ExpenseRead:
    try:
        view = es.create_expense(
            db,
            rate_service,
            group_id,
            current_user,
            description=data.description,
            amount=data.amount,
            currency=data.currency,
            expense_date=data.expense_date,
            payer_id=data.payer_id,
            participants=data.participants,
            shares=(
                {s.user_id: s.amount_dzd for s in data.shares}
                if data.shares is not None
                else None
            ),
        )
    except (
        es.GroupNotFound,
        es.NotGroupMember,
        es.GroupLocked,
        es.MembershipChanged,
        es.InvalidExpense,
        es.InvalidRateRequest,
        RateUnavailable,
    ) as exc:
        raise _http_error(exc) from None
    return ExpenseRead.model_validate(view)


def _edit_error(exc: Exception) -> HTTPException:
    if isinstance(exc, edit.ExpenseNotFound):
        return HTTPException(status.HTTP_404_NOT_FOUND, detail="Dépense introuvable")
    if isinstance(exc, edit.NotAllowed):
        return HTTPException(
            status.HTTP_403_FORBIDDEN,
            detail="Seul l'auteur ou l'administrateur peut faire cette action",
        )
    if isinstance(exc, edit.ExpenseConflict):
        return HTTPException(status.HTTP_409_CONFLICT, detail=str(exc))
    return _http_error(exc)


_EDIT_EXCEPTIONS = (
    edit.ExpenseNotFound,
    edit.NotAllowed,
    edit.ExpenseConflict,
    es.GroupNotFound,
    es.NotGroupMember,
    es.MembershipChanged,
    es.InvalidExpense,
    es.InvalidRateRequest,
    RateUnavailable,
)


@router.put("/{expense_id}", response_model=ExpenseRead, responses=_RESPONSES)
def update_expense(
    group_id: int,
    expense_id: int,
    data: ExpenseCreate,
    db: DbSession,
    current_user: CurrentUser,
    rate_service: RateService,
) -> ExpenseRead:
    shares = None
    if data.shares is not None:
        shares = {s.user_id: s.amount_dzd for s in data.shares}
    try:
        view = edit.update_expense(
            db,
            rate_service,
            group_id,
            expense_id,
            current_user,
            description=data.description,
            amount=data.amount,
            currency=data.currency,
            expense_date=data.expense_date,
            payer_id=data.payer_id,
            participants=data.participants,
            shares=shares,
        )
    except _EDIT_EXCEPTIONS as exc:
        raise _edit_error(exc) from None
    return ExpenseRead.model_validate(view)


@router.delete(
    "/{expense_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    responses=_RESPONSES,
)
def delete_expense(
    group_id: int,
    expense_id: int,
    db: DbSession,
    current_user: CurrentUser,
) -> None:
    try:
        edit.delete_expense(db, group_id, expense_id, current_user)
    except _EDIT_EXCEPTIONS as exc:
        raise _edit_error(exc) from None
