from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.models import MatchResult


class MatchRepository:
    def __init__(self, db: Session):
        self.db = db

    def replace_for_job(self, hr_id: int, job_id: int, rows: list[MatchResult]) -> None:
        self.db.execute(delete(MatchResult).where(MatchResult.job_id == job_id, MatchResult.hr_id == hr_id))
        self.db.add_all(rows)
        self.db.commit()

    def list_for_job(self, hr_id: int, job_id: int) -> list[MatchResult]:
        return list(self.db.scalars(
            select(MatchResult)
            .where(MatchResult.job_id == job_id, MatchResult.hr_id == hr_id)
            .order_by(MatchResult.final_score.desc())
        ).unique())
