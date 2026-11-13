from __future__ import annotations

from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from app.models import Candidate


class CandidateRepository:
    def __init__(self, db: Session):
        self.db = db

    def add(self, candidate: Candidate) -> Candidate:
        self.db.add(candidate)
        self.db.flush()  # get id; caller controls the commit (one transaction)
        return candidate

    def get(self, hr_id: int, candidate_id: int) -> Candidate | None:
        return self.db.scalar(
            select(Candidate).where(Candidate.id == candidate_id, Candidate.hr_id == hr_id)
        )

    def get_by_resume(self, hr_id: int, resume_id: int) -> Candidate | None:
        return self.db.scalar(
            select(Candidate).where(Candidate.resume_id == resume_id, Candidate.hr_id == hr_id)
        )

    def get_by_email(self, hr_id: int, email: str) -> Candidate | None:
        return self.db.scalar(
            select(Candidate).where(Candidate.hr_id == hr_id, Candidate.email == email.lower())
        )

    def list(self, hr_id: int, search: str | None = None, skill: str | None = None,
             limit: int = 50, offset: int = 0) -> list[Candidate]:
        stmt = select(Candidate).where(Candidate.hr_id == hr_id)
        if search:
            like = f"%{search}%"
            stmt = stmt.where(or_(
                Candidate.full_name.ilike(like),
                Candidate.email.ilike(like),
                Candidate.current_company.ilike(like),
                Candidate.current_title.ilike(like),
            ))
        if skill:
            stmt = stmt.where(Candidate.skills.any(skill))
        stmt = stmt.order_by(Candidate.id.desc()).limit(limit).offset(offset)
        return list(self.db.scalars(stmt))

    def list_all(self, hr_id: int) -> list[Candidate]:
        return list(self.db.scalars(select(Candidate).where(Candidate.hr_id == hr_id)))

    def delete(self, candidate: Candidate) -> None:
        self.db.delete(candidate)
        self.db.flush()
