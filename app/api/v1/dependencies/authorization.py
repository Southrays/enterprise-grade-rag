from typing import Annotated

from fastapi import Depends, HTTPException, status

from app.api.v1.dependencies.authentication import get_current_user
from app.database.models import Profile


def require_roles(*allowed_roles: str):

    async def role_checker(
        current_user: Annotated[Profile, Depends(get_current_user)],
    ) -> Profile:

        if current_user.role not in allowed_roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You do not have permission to access this resource.",
            )

        return current_user

    return role_checker