from fastapi import APIRouter, BackgroundTasks, Depends, File, UploadFile

from app.controllers.deps import get_current_user, resume_service
from app.core.exceptions import AppError
from app.models import User
from app.schemas import ResumeOut, ResumeStatusOut
from app.services.resume_service import ResumeService, process_resume_background

router = APIRouter(prefix="/resumes", tags=["Resumes"])


@router.post("", response_model=list[ResumeOut], status_code=202)
async def upload_resumes(background: BackgroundTasks, files: list[UploadFile] = File(...),
                         user: User = Depends(get_current_user),
                         svc: ResumeService = Depends(resume_service)):
    """Upload one or many resumes. Returns immediately (202); processing runs in the background."""
    if not files:
        raise AppError("No files uploaded")
    saved = []
    for f in files:
        resume = await svc.save_upload(user.id, f)
        background.add_task(process_resume_background, resume.id)
        saved.append(resume)
    return saved


@router.get("", response_model=list[ResumeOut])
def list_resumes(user: User = Depends(get_current_user), svc: ResumeService = Depends(resume_service)):
    return svc.resumes.list(user.id)


@router.get("/{resume_id}/status", response_model=ResumeStatusOut)
def resume_status(resume_id: int, user: User = Depends(get_current_user),
                  svc: ResumeService = Depends(resume_service)):
    return svc.get_status(user.id, resume_id)
