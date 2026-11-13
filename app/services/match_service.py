from __future__ import annotations

"""RAG shortlisting: retrieve (pgvector) -> score (hybrid) -> generate explanation (LLM or template)."""
from collections import defaultdict
from statistics import mean

from app.core.exceptions import AppError
from app.models import MatchResult
from app.repositories import CandidateRepository, ChunkRepository, JobRepository, MatchRepository
from app.schemas import MatchOut
from app.services.embedding_service import EmbeddingService
from app.services.llm_client import llm

W_SEMANTIC, W_SKILL, W_EXP = 0.50, 0.35, 0.15
EXPLAIN_TOP_N = 5


def _clamp(x: float) -> float:
    return max(0.0, min(1.0, x))


class MatchService:
    def __init__(self, jobs: JobRepository, candidates: CandidateRepository,
                 chunks: ChunkRepository, matches: MatchRepository, embedder: EmbeddingService):
        self.jobs, self.candidates, self.chunks, self.matches, self.embedder = jobs, candidates, chunks, matches, embedder

    def shortlist(self, hr_id: int, job_id: int, top_k: int = 10) -> list[MatchOut]:
        job = self.jobs.get(hr_id, job_id)
        if not job:
            raise AppError("Job not found", 404, "NOT_FOUND")
        candidates = self.candidates.list_all(hr_id)
        if not candidates:
            raise AppError("Upload and process some resumes first")

        # 1) RETRIEVE: embed the JD and pull nearest resume chunks (only this HR's data)
        query = f"{job.title}. Required skills: {', '.join(job.must_have)}. {job.description[:1500]}"
        hits = self.chunks.search(hr_id, self.embedder.embed_one(query), limit=300)
        evidence: dict[int, list[tuple[float, str, str]]] = defaultdict(list)
        for cid, section, content, dist in hits:
            evidence[cid].append((1 - dist, section, content))

        # 2) SCORE: semantic (retrieval) + skill keyword overlap + experience fit
        rows: list[tuple[MatchResult, list[tuple[float, str, str]]]] = []
        for c in candidates:
            top = sorted(evidence.get(c.id, []), key=lambda x: -x[0])[:3]
            semantic = _clamp((mean(t[0] for t in top) - 0.15) / 0.50) if top else 0.0  # MiniLM cosine ~0.15-0.65

            have = {s.lower() for s in c.skills}
            matched = [s for s in job.must_have if s.lower() in have]
            missing = [s for s in job.must_have if s.lower() not in have]
            nice_hit = sum(1 for s in job.nice_to_have if s.lower() in have)
            denom = len(job.must_have) + 0.5 * len(job.nice_to_have)
            skill = ((len(matched) + 0.5 * nice_hit) / denom) if denom else semantic

            exp = _clamp((c.total_exp_years or 0) / job.min_exp) if job.min_exp else 1.0
            final = W_SEMANTIC * semantic + W_SKILL * skill + W_EXP * exp
            rows.append((MatchResult(
                hr_id=hr_id, job_id=job.id, candidate_id=c.id, candidate=c,
                final_score=round(final * 100, 1), semantic_score=round(semantic * 100, 1),
                skill_score=round(skill * 100, 1), exp_score=round(exp * 100, 1),
                matched_skills=matched, missing_skills=missing,
            ), top))

        rows.sort(key=lambda r: -r[0].final_score)
        rows = rows[:top_k]

        # 3) GENERATE: grounded explanation from retrieved chunks
        for i, (m, top) in enumerate(rows):
            m.explanation = (self._llm_explain(job, m, top) if i < EXPLAIN_TOP_N else None) or self._template(job, m)

        self.matches.replace_for_job(hr_id, job.id, [r[0] for r in rows])
        return [self.to_out(r[0]) for r in rows]

    def list(self, hr_id: int, job_id: int) -> list[MatchOut]:
        return [self.to_out(m) for m in self.matches.list_for_job(hr_id, job_id)]

    @staticmethod
    def to_out(m: MatchResult) -> MatchOut:
        c = m.candidate
        return MatchOut(
            candidate_id=c.id, candidate_name=c.full_name, current_title=c.current_title,
            current_company=c.current_company, email=c.email, final_score=m.final_score,
            semantic_score=m.semantic_score, skill_score=m.skill_score, exp_score=m.exp_score,
            matched_skills=m.matched_skills, missing_skills=m.missing_skills, explanation=m.explanation,
        )

    @staticmethod
    def _template(job, m: MatchResult) -> str:
        c = m.candidate
        parts = [f"Matches {len(m.matched_skills)}/{len(job.must_have)} required skills"
                 + (f" ({', '.join(m.matched_skills)})" if m.matched_skills else "") + "."]
        if m.missing_skills:
            parts.append(f"Missing: {', '.join(m.missing_skills)}.")
        if job.min_exp:
            parts.append(f"Experience {c.total_exp_years or 0:g} yrs vs {job.min_exp:g}+ required.")
        parts.append(f"Semantic relevance to the JD: {m.semantic_score:g}%.")
        return " ".join(parts)

    @staticmethod
    def _llm_explain(job, m: MatchResult, top) -> str | None:
        if not llm.enabled:
            return None
        ev = "\n".join(f"- [{s}] {t[:300]}" for _, s, t in top)
        prompt = (
            f"JOB: {job.title}\nMust-have: {', '.join(job.must_have)}\nMin exp: {job.min_exp}\n\n"
            f"CANDIDATE: {m.candidate.full_name}, {m.candidate.total_exp_years} yrs\n"
            f"Matched: {m.matched_skills}\nMissing: {m.missing_skills}\nEVIDENCE FROM RESUME:\n{ev}\n\n"
            "In 2 sentences, explain the fit for a recruiter. Use only the evidence above. "
            "Do not mention gender, age, name origin or any protected attribute."
        )
        return llm.complete_text("You are a neutral, factual recruiting assistant.", prompt, 200)
