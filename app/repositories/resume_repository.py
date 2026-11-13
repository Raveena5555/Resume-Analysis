from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Resume


class ResumeRepository:
    def __init__(self, db: Session):
        self.db = db

    def add(self, resume: Resume) -> Resume:
        self.db.add(resume)
        self.db.commit()
        self.db.refresh(resume)
        return resume

    def get(self, hr_id: int, resume_id: int) -> Resume | None:
        return self.db.scalar(select(Resume).where(Resume.id == resume_id, Resume.hr_id == hr_id))

    def get_by_id(self, resume_id: int) -> Resume | None:  # internal (background worker) only
        return self.db.get(Resume, resume_id)

    def list(self, hr_id: int) -> list[Resume]:
        return list(self.db.scalars(
            select(Resume).where(Resume.hr_id == hr_id).order_by(Resume.id.desc())
        ))

    def delete(self, resume: Resume) -> None:
        self.db.delete(resume)
        self.db.commit()

    def commit(self) -> None:
        self.db.commit()
