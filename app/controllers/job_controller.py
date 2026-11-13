from fastapi import APIRouter, Depends, Query

from app.controllers.deps import get_current_user, job_service, match_service
from app.models import User
from app.schemas import JobIn, JobOut, MatchOut
from app.services.job_service import JobService
from app.services.match_service import MatchService

router = APIRouter(prefix="/jobs", tags=["Jobs & Shortlisting"])


@router.post("", response_model=JobOut, status_code=201)
def create_job(body: JobIn, user: User = Depends(get_current_user), svc: JobService = Depends(job_service)):
    return svc.create(user.id, body)


@router.get("", response_model=list[JobOut])
def list_jobs(user: User = Depends(get_current_user), svc: JobService = Depends(job_service)):
    return svc.list(user.id)


@router.get("/{job_id}", response_model=JobOut)
def get_job(job_id: int, user: User = Depends(get_current_user), svc: JobService = Depends(job_service)):
    return svc.get(user.id, job_id)


@router.post("/{job_id}/shortlist", response_model=list[MatchOut])
def shortlist(job_id: int, top_k: int = Query(10, ge=1, le=50),
              user: User = Depends(get_current_user), svc: MatchService = Depends(match_service)):
    return svc.shortlist(user.id, job_id, top_k)


@router.get("/{job_id}/matches", response_model=list[MatchOut])
def matches(job_id: int, user: User = Depends(get_current_user), svc: MatchService = Depends(match_service)):
    return svc.list(user.id, job_id)
