from typing import Annotated
from uuid import UUID

import httpx
from fastapi import Depends, HTTPException, Request, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from supabase_auth.errors import AuthError

from app.config import settings
from app.database.connection import get_db
from app.database.models import Profile

# Extract the Bearer token from the Authorization header
bearer_scheme = HTTPBearer(auto_error=False)


async def get_current_user(
    request: Request,
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer_scheme)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> Profile:

    # 1. Check whether the request contains an access token
    if credentials is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication credentials are missing",
            headers={"WWW-Authenticate": "Bearer"},
        )

    token = credentials.credentials

    # 2. Verify the JWT using Supabase Auth
    try:
        supabase_client = request.app.state.supabase

        claims_response = await supabase_client.auth.get_claims(token)

    except httpx.HTTPError as error:
        # Supabase could not be reached
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Authentication service is temporarily unavailable",
        ) from error

    except AuthError as error:
        # Distinguish temporary Auth API failures from rejected credentials
        error_status = getattr(error, "status", None)

        if error_status is None:
            error_status = getattr(error, "status_code", None)

        if error_status == 429 or (
            isinstance(error_status, int) and error_status >= 500
        ):
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="Authentication service is temporarily unavailable",
            ) from error

        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired access token",
            headers={"WWW-Authenticate": "Bearer"},
        ) from error

    # 3. Extract the verified JWT claims
    if claims_response is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid access token",
        )

    # Extract claims from the Supabase response
    if isinstance(claims_response, dict):
        claims = claims_response.get("claims")
    else:
        claims = getattr(claims_response, "claims", None)

    # Ensure we received valid claims
    if not isinstance(claims, dict):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Unable to verify access token",
        )

    # 4. Validate the token's issuer
    expected_issuer = f"{settings.supabase_url.rstrip('/')}/auth/v1"

    if claims.get("iss") != expected_issuer:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid token issuer",
        )

    # 5. Ensure this is a token for an authenticated user
    audience = claims.get("aud")

    if audience != "authenticated" and not (
        isinstance(audience, list) and "authenticated" in audience
    ):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid token audience",
        )

    if claims.get("role") != "authenticated":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authenticated user token required",
        )

    if claims.get("is_anonymous") is True:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Anonymous users are not permitted",
        )

    # 6. Extract the user's UUID from the verified subject claim
    try:
        user_id = UUID(claims["sub"])

    except (KeyError, ValueError, TypeError) as error:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid user identity in access token",
        ) from error

    # 7. Retrieve the user's application profile from PostgreSQL
    result = await db.execute(
        select(Profile).where(Profile.id == user_id)
    )

    current_user = result.scalar_one_or_none()

    if current_user is None:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="User profile not found",
        )

    # 8. Check whether the account is active
    if not current_user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Your account has been deactivated",
        )

    # 9. Return the authenticated user's profile
    return current_user