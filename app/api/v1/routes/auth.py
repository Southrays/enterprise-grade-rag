from typing import Annotated

from fastapi import APIRouter, Depends

from app.api.v1.dependencies.authentication import get_current_user
from app.api.v1.dependencies.authorization import require_roles
from app.database.models import Profile

router = APIRouter(
    prefix="/api/v1/auth",
    tags=["authentication"],
)


@router.get("/me")
async def get_me(
    current_user: Profile = Depends(get_current_user),
):
    return {
        "id": str(current_user.id),
        "role": current_user.role,
        "is_active": current_user.is_active,
        "monthly_token_limit": current_user.monthly_token_limit,
    }


@router.get("/admin-check")
async def admin_check(
    current_user: Annotated[
        Profile,
        Depends(require_roles("admin")),
    ],
):
    return {
        "message": "Admin access granted",
        "user_id": str(current_user.id),
        "role": current_user.role,
    }


@router.get("/management-check")
async def management_check(
    current_user: Annotated[
        Profile,
        Depends(require_roles("manager", "admin")),
    ],
):
    return {
        "message": "Management access granted",
        "user_id": str(current_user.id),
        "role": current_user.role,
    }