import logging
import uuid
from pathlib import Path

from fastapi import UploadFile

from app.core.config import settings
from app.core.database import SessionLocal
from app.core.exceptions import AppError, NotFoundError
from app.models import Candidate, Resume
from app.repositories import CandidateRepository, ChunkRepository, ResumeRepository
from app.schemas import ResumeStatusOut
from app.services.chunking_service import ChunkingService
from app.services.embedding_service import EmbeddingService
from app.services.extraction_service import ExtractionService
from app.services.parser_service import ParserService
from app.services.role_service import RoleService

log = logging.getLogger(__name__)
MAGIC = {".pdf": b"%PDF", ".docx": b"PK"}


class ResumeService:
    def __init__(self, db):
        self.db = db
        self.resumes = ResumeRepository(db)
        self.candidates = CandidateRepository(db)
        self.chunks = ChunkRepository(db)
        self.parser = ParserService()
        self.extractor = ExtractionService()
        self.chunker = ChunkingService()
        self.embedder = EmbeddingService()
        self.roles = RoleService()

    # ---------- upload (fast, synchronous part) ----------
    async def save_upload(self, hr_id: int, file: UploadFile) -> Resume:
        ext = Path(file.filename or "").suffix.lower()
        if ext not in MAGIC:
            raise AppError(f"{file.filename}: only .pdf and .docx are supported")
        content = await file.read()
        if len(content) > settings.MAX_UPLOAD_MB * 1024 * 1024:
            raise AppError(f"{file.filename}: file larger than {settings.MAX_UPLOAD_MB} MB")
        if not content.startswith(MAGIC[ext]):
            raise AppError(f"{file.filename}: file content does not match its extension")

        folder = settings.UPLOAD_DIR / str(hr_id)
        folder.mkdir(parents=True, exist_ok=True)
        path = folder / f"{uuid.uuid4().hex}{ext}"  # never trust the client filename on disk
        path.write_bytes(content)
        return self.resumes.add(Resume(hr_id=hr_id, file_name=Path(file.filename).name[:250],
                                       file_path=str(path), status="PENDING"))

    def get_status(self, hr_id: int, resume_id: int) -> ResumeStatusOut:
        resume = self.resumes.get(hr_id, resume_id)
        if not resume:
            raise NotFoundError("Resume not found")
        cand = self.candidates.get_by_resume(hr_id, resume_id)
        out = ResumeStatusOut.model_validate(resume)
        out.candidate_id = cand.id if cand else None
        return out

    # ---------- background pipeline: parse -> extract -> chunk -> embed -> store ----------
    def process(self, resume_id: int) -> None:
        resume = self.resumes.get_by_id(resume_id)
        if not resume:
            return
        resume.status = "PROCESSING"
        self.resumes.commit()
        try:
            text = self.parser.parse(Path(resume.file_path))
            data, sections = self.extractor.extract(text)

            if data.email:  # duplicate detection: same email for same HR -> replace
                existing = self.candidates.get_by_email(resume.hr_id, data.email)
                if existing:
                    self.candidates.delete(existing)

            role, requirements = self.roles.suggest(data.skills)
            candidate = self.candidates.add(Candidate(
                hr_id=resume.hr_id, resume_id=resume.id, suggested_role=role, role_requirements=requirements,
                **data.model_dump(),
            ))
            chunks = self.chunker.build(data, sections)
            vectors = self.embedder.embed_many([c["content"] for c in chunks])
            self.chunks.add_many(resume.hr_id, candidate.id, chunks, vectors)

            resume.status, resume.error = "COMPLETED", None
            self.db.commit()
        except Exception as exc:
            self.db.rollback()
            log.exception("Resume %s failed", resume_id)
            resume = self.resumes.get_by_id(resume_id)
            resume.status, resume.error = "FAILED", str(exc)[:500]
            self.db.commit()


def process_resume_background(resume_id: int) -> None:
    """Entry point for FastAPI BackgroundTasks (opens its own DB session)."""
    db = SessionLocal()
    try:
        ResumeService(db).process(resume_id)
    finally:
        db.close()
