from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Job


class JobRepository:
    def __init__(self, db: Session):
        self.db = db

    def add(self, job: Job) -> Job:
        self.db.add(job)
        self.db.commit()
        self.db.refresh(job)
        return job

    def get(self, hr_id: int, job_id: int) -> Job | None:
        return self.db.scalar(select(Job).where(Job.id == job_id, Job.hr_id == hr_id))

    def list(self, hr_id: int) -> list[Job]:
        return list(self.db.scalars(select(Job).where(Job.hr_id == hr_id).order_by(Job.id.desc())))
