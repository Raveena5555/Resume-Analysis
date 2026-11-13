"""Dependency wiring: Controller -> Service -> Repository."""
import jwt
from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.exceptions import UnauthorizedError
from app.core.security import decode_access_token
from app.models import User
from app.repositories import (
    CandidateRepository, ChunkRepository, JobRepository, MatchRepository, ResumeRepository, UserRepository,
)
from app.services.auth_service import AuthService
from app.services.candidate_service import CandidateService
from app.services.embedding_service import EmbeddingService
from app.services.job_service import JobService
from app.services.match_service import MatchService
from app.services.resume_service import ResumeService

bearer = HTTPBearer(auto_error=False)


def get_current_user(creds: HTTPAuthorizationCredentials | None = Depends(bearer),
                     db: Session = Depends(get_db)) -> User:
    """hr_id ALWAYS comes from the verified JWT, never from request params/body."""
    if not creds:
        raise UnauthorizedError()
    try:
        user_id = decode_access_token(creds.credentials)
    except (jwt.PyJWTError, KeyError, ValueError):
        raise UnauthorizedError("Invalid or expired token")
    user = UserRepository(db).get_by_id(user_id)
    if not user:
        raise UnauthorizedError("User no longer exists")
    return user


def auth_service(db: Session = Depends(get_db)) -> AuthService:
    return AuthService(UserRepository(db))


def resume_service(db: Session = Depends(get_db)) -> ResumeService:
    return ResumeService(db)


def candidate_service(db: Session = Depends(get_db)) -> CandidateService:
    return CandidateService(CandidateRepository(db), ResumeRepository(db))


def job_service(db: Session = Depends(get_db)) -> JobService:
    return JobService(JobRepository(db))


def match_service(db: Session = Depends(get_db)) -> MatchService:
    return MatchService(JobRepository(db), CandidateRepository(db), ChunkRepository(db),
                        MatchRepository(db), EmbeddingService())
