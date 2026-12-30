from fastapi import APIRouter, HTTPException, Header, Depends
from typing import Optional
from app.services.auth_service import (
    auth_service,
    UserRegisterInput,
    UserLoginInput,
    UserUpdateInput,
    AuthTokenResponse,
    UserProfileResponse
)

router = APIRouter(prefix="/api/v1/auth", tags=["Authentication"])

@router.post("/signup", response_model=AuthTokenResponse)
def signup(payload: UserRegisterInput):
    try:
        return auth_service.register_user(payload)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Registration failed: {str(e)}")

@router.post("/login", response_model=AuthTokenResponse)
def login(payload: UserLoginInput):
    try:
        return auth_service.login_user(payload)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Login failed: {str(e)}")

@router.get("/me", response_model=UserProfileResponse)
def get_current_user(authorization: Optional[str] = Header(None)):
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Missing or invalid Authorization header.")
    token = authorization.split(" ")[1]
    user = auth_service.verify_token(token)
    if not user:
        raise HTTPException(status_code=401, detail="Session expired or invalid token.")
    return user

@router.put("/me", response_model=UserProfileResponse)
def update_current_user(payload: UserUpdateInput, authorization: Optional[str] = Header(None)):
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Missing or invalid Authorization header.")
    token = authorization.split(" ")[1]
    user = auth_service.verify_token(token)
    if not user:
        raise HTTPException(status_code=401, detail="Session expired or invalid token.")
    try:
        return auth_service.update_user(user.id, payload)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

@router.post("/logout")
def logout(authorization: Optional[str] = Header(None)):
    return {"message": "Successfully logged out."}
