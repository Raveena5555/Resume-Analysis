from __future__ import annotations

from pathlib import Path

from app.core.exceptions import NotFoundError
from app.models import Candidate
from app.repositories import CandidateRepository, ResumeRepository


class CandidateService:
    def __init__(self, candidates: CandidateRepository, resumes: ResumeRepository):
        self.candidates = candidates
        self.resumes = resumes

    def list(self, hr_id: int, search=None, skill=None, limit=50, offset=0) -> list[Candidate]:
        return self.candidates.list(hr_id, search, skill, limit, offset)

    def get(self, hr_id: int, candidate_id: int) -> Candidate:
        cand = self.candidates.get(hr_id, candidate_id)
        if not cand:
            raise NotFoundError("Candidate not found")
        return cand

    def delete(self, hr_id: int, candidate_id: int) -> None:
        """Privacy: removes candidate, chunks/embeddings (cascade), resume row and the stored file."""
        cand = self.get(hr_id, candidate_id)
        resume = self.resumes.get(hr_id, cand.resume_id) if cand.resume_id else None
        self.candidates.delete(cand)
        if resume:
            Path(resume.file_path).unlink(missing_ok=True)
            self.resumes.delete(resume)
        else:
            self.candidates.db.commit()
