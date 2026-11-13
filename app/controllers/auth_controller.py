from fastapi import APIRouter, Depends

from app.controllers.deps import auth_service, get_current_user
from app.models import User
from app.schemas import LoginIn, SignupIn, TokenOut, UserOut
from app.services.auth_service import AuthService

router = APIRouter(prefix="/auth", tags=["Auth"])


@router.post("/signup", response_model=TokenOut, status_code=201)
def signup(body: SignupIn, svc: AuthService = Depends(auth_service)):
    user, token = svc.signup(body)
    return TokenOut(access_token=token, user=UserOut.model_validate(user))


@router.post("/login", response_model=TokenOut)
def login(body: LoginIn, svc: AuthService = Depends(auth_service)):
    user, token = svc.login(body)
    return TokenOut(access_token=token, user=UserOut.model_validate(user))


@router.get("/me", response_model=UserOut)
def me(user: User = Depends(get_current_user)):
    return user
