"""Routes des groupes et des membres (S1-5, S2-2)."""

from fastapi import APIRouter, HTTPException, status

from app.api.deps import CurrentUser, DbSession
from app.schemas.group import GroupCreate, GroupDetail, GroupRead, MemberAdd, MemberRead
from app.services import group_exit_service as ges
from app.services import group_service as gs

router = APIRouter(prefix="/groups", tags=["groupes"])

_RESPONSES_401 = {401: {"description": "Token absent, invalide ou expiré"}}
_RESPONSES_GROUP = {
    **_RESPONSES_401,
    403: {"description": "Vous n'êtes pas membre de ce groupe"},
    404: {"description": "Groupe introuvable"},
}

# Correspondance erreur métier -> réponse HTTP (aucune règle métier dans les routes).
_ERRORS: dict[type[Exception], tuple[int, str]] = {
    gs.GroupNotFound: (status.HTTP_404_NOT_FOUND, "Groupe introuvable"),
    gs.NotGroupMember: (
        status.HTTP_403_FORBIDDEN,
        "Vous n'êtes pas membre de ce groupe",
    ),
    gs.NotGroupAdmin: (
        status.HTTP_403_FORBIDDEN,
        "Action réservée à l'administrateur du groupe",
    ),
    gs.UserNotFound: (
        status.HTTP_404_NOT_FOUND,
        "Aucun utilisateur ne porte ce nom d'utilisateur",
    ),
    gs.AlreadyMember: (
        status.HTTP_409_CONFLICT,
        "Cet utilisateur est déjà membre du groupe",
    ),
    ges.AdminCannotLeave: (
        status.HTTP_403_FORBIDDEN,
        "L'administrateur ne peut pas quitter son groupe",
    ),
    ges.PendingSettlement: (
        status.HTTP_409_CONFLICT,
        "Un règlement est en attente : il doit d'abord être confirmé, refusé ou annulé",
    ),
    ges.MemberNotSettled: (
        status.HTTP_409_CONFLICT,
        "Votre solde doit être nul pour quitter le groupe",
    ),
    ges.GroupNotSettled: (
        status.HTTP_409_CONFLICT,
        "Tous les soldes doivent être nuls pour supprimer le groupe",
    ),
}


def _http_error(exc: Exception) -> HTTPException:
    status_code, detail = _ERRORS[type(exc)]
    return HTTPException(status_code=status_code, detail=detail)


@router.post(
    "",
    response_model=GroupDetail,
    status_code=status.HTTP_201_CREATED,
    responses=_RESPONSES_401,
)
def create_group(
    data: GroupCreate, db: DbSession, current_user: CurrentUser
) -> GroupDetail:
    view = gs.create_group(db, data.name, current_user)
    return GroupDetail.model_validate(view)


@router.get("", response_model=list[GroupRead], responses=_RESPONSES_401)
def list_groups(db: DbSession, current_user: CurrentUser) -> list[GroupRead]:
    return [GroupRead.model_validate(v) for v in gs.list_user_groups(db, current_user)]


@router.get("/{group_id}", response_model=GroupDetail, responses=_RESPONSES_GROUP)
def get_group(group_id: int, db: DbSession, current_user: CurrentUser) -> GroupDetail:
    try:
        view = gs.get_group_detail(db, group_id, current_user)
    except (gs.GroupNotFound, gs.NotGroupMember) as exc:
        raise _http_error(exc) from None
    return GroupDetail.model_validate(view)


@router.post(
    "/{group_id}/members",
    response_model=MemberRead,
    status_code=status.HTTP_201_CREATED,
    responses={
        **_RESPONSES_GROUP,
        403: {"description": "Non-membre, ou membre qui n'est pas administrateur"},
        404: {"description": "Groupe ou utilisateur introuvable"},
        409: {"description": "Utilisateur déjà membre du groupe"},
    },
)
def add_member(
    group_id: int, data: MemberAdd, db: DbSession, current_user: CurrentUser
) -> MemberRead:
    try:
        view = gs.add_member(db, group_id, current_user, data.username)
    except (
        gs.GroupNotFound,
        gs.NotGroupMember,
        gs.NotGroupAdmin,
        gs.UserNotFound,
        gs.AlreadyMember,
    ) as exc:
        raise _http_error(exc) from None
    return MemberRead.model_validate(view)


@router.delete(
    "/{group_id}/members/me",
    status_code=status.HTTP_204_NO_CONTENT,
    responses={
        **_RESPONSES_GROUP,
        403: {"description": "Non-membre, ou administrateur du groupe"},
        409: {"description": "Solde non nul ou règlement en attente"},
    },
)
def leave_group(group_id: int, db: DbSession, current_user: CurrentUser) -> None:
    try:
        ges.leave_group(db, group_id, current_user)
    except (
        ges.GroupNotFound,
        ges.NotGroupMember,
        ges.AdminCannotLeave,
        ges.PendingSettlement,
        ges.MemberNotSettled,
    ) as exc:
        raise _http_error(exc) from None


@router.delete(
    "/{group_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    responses={
        **_RESPONSES_GROUP,
        403: {"description": "Non-membre, ou membre qui n'est pas administrateur"},
        409: {"description": "Solde non nul ou règlement en attente"},
    },
)
def delete_group(group_id: int, db: DbSession, current_user: CurrentUser) -> None:
    try:
        ges.delete_group(db, group_id, current_user)
    except (
        ges.GroupNotFound,
        ges.NotGroupMember,
        ges.NotGroupAdmin,
        ges.PendingSettlement,
        ges.GroupNotSettled,
    ) as exc:
        raise _http_error(exc) from None
