from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy.orm import Session

from app.core.exceptions import UserAlreadyExistsException
from app.db.session import get_db
from dishcovery_core.models.user import User

from app.services.auth_service import AuthService
from app.core.security import (
    create_access_token,
    create_refresh_token,
    decode_token,
    is_expected_token_type,
)
from app.schemas.auth import (
    LoginRequest,
    RegisterRequest,
    RefreshTokenRequest,
)


router = APIRouter(prefix="/auth", tags=["auth"])


def get_auth_service(db: Session = Depends(get_db)) -> AuthService:
    return AuthService(db)


def _signed_in(user: User) -> dict:
    token_data = {"sub": str(user.id)}
    return {
        "id": user.id,
        "name": user.name,
        "email": user.email,
        "access_token": create_access_token(token_data),
        "refresh_token": create_refresh_token(token_data),
        "token_type": "bearer",
    }


@router.post("/login")
def login(
    data: LoginRequest,
    service: AuthService = Depends(get_auth_service),
):
    user = service.authenticate_user(
        email=data.email,
        password=data.password,
    )
    if not user:
        raise HTTPException(status_code=401, detail="Invalid credentials")

    return _signed_in(user)


@router.post("/register")
def register(
    data: RegisterRequest,
    service: AuthService = Depends(get_auth_service),
):
    try:
        user = service.register_user(
            name=data.name,
            email=data.email,
            password=data.password,
        )
    except UserAlreadyExistsException as exc:
        raise HTTPException(status_code=409, detail=str(exc))

    return {"id": user.id, "name": user.name, "email": user.email, "role": user.role.value}


@router.post("/logout")
def logout():
    # Invalidate the refresh token on the client side by removing it from storage.
    # Since we are not storing refresh tokens in the database, we cannot invalidate them server-side
    return {"message": "Successfully logged out"}


@router.post("/refresh")
def refresh_token(data: RefreshTokenRequest):
    try:
        payload = decode_token(data.refresh_token)
    except Exception:
        raise HTTPException(status_code=401, detail="Invalid refresh token")

    if not is_expected_token_type(payload, "refresh"):
        raise HTTPException(status_code=401, detail="Invalid refresh token type")

    user_id = payload.get("sub")
    if not user_id:
        raise HTTPException(status_code=401, detail="Invalid refresh token")

    token_data = {"sub": user_id}
    return {
        "access_token": create_access_token(token_data),
        "refresh_token": create_refresh_token(token_data),
        "token_type": "bearer",
    }

