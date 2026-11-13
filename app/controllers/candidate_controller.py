from fastapi import APIRouter, Depends, Query, Response

from app.controllers.deps import candidate_service, get_current_user
from app.models import User
from app.schemas import CandidateOut
from app.services.candidate_service import CandidateService

router = APIRouter(prefix="/candidates", tags=["Candidates"])


@router.get("", response_model=list[CandidateOut])
def list_candidates(search: str | None = None, skill: str | None = None,
                    limit: int = Query(50, le=200), offset: int = Query(0, ge=0),
                    user: User = Depends(get_current_user),
                    svc: CandidateService = Depends(candidate_service)):
    return svc.list(user.id, search, skill, limit, offset)


@router.get("/{candidate_id}", response_model=CandidateOut)
def get_candidate(candidate_id: int, user: User = Depends(get_current_user),
                  svc: CandidateService = Depends(candidate_service)):
    return svc.get(user.id, candidate_id)


@router.delete("/{candidate_id}", status_code=204)
def delete_candidate(candidate_id: int, user: User = Depends(get_current_user),
                     svc: CandidateService = Depends(candidate_service)):
    svc.delete(user.id, candidate_id)
    return Response(status_code=204)
