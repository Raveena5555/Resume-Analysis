from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import ResumeChunk


class ChunkRepository:
    def __init__(self, db: Session):
        self.db = db

    def add_many(self, hr_id: int, candidate_id: int, chunks: list[dict], vectors: list[list[float]]) -> None:
        self.db.add_all([
            ResumeChunk(hr_id=hr_id, candidate_id=candidate_id,
                        section=c["section"], content=c["content"], embedding=v)
            for c, v in zip(chunks, vectors)
        ])
        self.db.flush()

    def search(self, hr_id: int, vector: list[float], limit: int = 300) -> list[tuple[int, str, str, float]]:
        """Cosine-distance search, ALWAYS filtered by hr_id (tenant isolation)."""
        dist = ResumeChunk.embedding.cosine_distance(vector).label("distance")
        stmt = (
            select(ResumeChunk.candidate_id, ResumeChunk.section, ResumeChunk.content, dist)
            .where(ResumeChunk.hr_id == hr_id)
            .order_by(dist)
            .limit(limit)
        )
        return [(r[0], r[1], r[2], float(r[3])) for r in self.db.execute(stmt)]
