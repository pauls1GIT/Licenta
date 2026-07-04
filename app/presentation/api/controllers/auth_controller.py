from __future__ import annotations

from fastapi import APIRouter, Depends
from fastapi.security import OAuth2PasswordRequestForm

from app.application.use_cases.authentication_use_cases import AuthenticationUseCases
from app.presentation.api.composition_root import get_authentication_use_cases
from app.presentation.api.api_request_models import RegisterRequest
from app.application.contracts.authentication_contracts import TokenOutput

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/register", response_model=TokenOutput)
def register(body: RegisterRequest, use_cases: AuthenticationUseCases = Depends(get_authentication_use_cases)):
    return use_cases.register(body.username, body.password)


@router.post("/login", response_model=TokenOutput)
def login(form: OAuth2PasswordRequestForm = Depends(), use_cases: AuthenticationUseCases = Depends(get_authentication_use_cases)):
    return use_cases.login(form.username, form.password)

