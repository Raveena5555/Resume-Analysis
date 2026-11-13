from __future__ import annotations

import re

from app.core.exceptions import NotFoundError
from app.models import Job
from app.repositories import JobRepository
from app.schemas import JobIn
from app.services.llm_client import llm
from app.services.skills_catalog import extract_skills, normalize_skills

NICE_MARKER = re.compile(r"(nice to have|good to have|preferred|bonus|is a plus|are a plus|added advantage)", re.I)
EXP_RE = re.compile(r"(\d+(?:\.\d+)?)\s*\+?\s*(?:-\s*\d+\s*)?(?:years|yrs)", re.I)


class JobService:
    def __init__(self, jobs: JobRepository):
        self.jobs = jobs

    def create(self, hr_id: int, data: JobIn) -> Job:
        must, nice, min_exp = self.analyze(data.description)
        return self.jobs.add(Job(hr_id=hr_id, title=data.title.strip(), description=data.description,
                                 must_have=must, nice_to_have=nice, min_exp=min_exp))

    def get(self, hr_id: int, job_id: int) -> Job:
        job = self.jobs.get(hr_id, job_id)
        if not job:
            raise NotFoundError("Job not found")
        return job

    def list(self, hr_id: int) -> list[Job]:
        return self.jobs.list(hr_id)

    @staticmethod
    def analyze(jd: str) -> tuple[list[str], list[str], float]:
        """JD -> (must_have, nice_to_have, min_experience). Rules first, LLM overrides if available."""
        marker = NICE_MARKER.search(jd)
        must = extract_skills(jd[: marker.start()] if marker else jd)
        nice = [s for s in extract_skills(jd[marker.start():]) if s not in must] if marker else []
        m = EXP_RE.search(jd)
        min_exp = float(m.group(1)) if m else 0.0

        if llm.enabled:
            data = llm.complete_json(
                "Extract hiring requirements. Return ONLY JSON: "
                '{"must_have_skills": [str], "nice_to_have_skills": [str], "min_experience_years": number}',
                jd[:6000],
            )
            if data:
                try:
                    must = normalize_skills(data.get("must_have_skills") or must)
                    nice = [s for s in normalize_skills(data.get("nice_to_have_skills") or nice) if s not in must]
                    min_exp = float(data.get("min_experience_years") or min_exp)
                except (TypeError, ValueError):
                    pass
        return must, nice, min_exp
