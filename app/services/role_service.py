from app.services.skills_catalog import ROLE_REQUIREMENTS


class RoleService:
    """Infer the candidate's target role and show the gap vs current market requirements."""

    def suggest(self, skills: list[str]) -> tuple[str | None, dict]:
        have = {s.lower() for s in skills}
        best_role, best_hits = None, 0
        for role, req in ROLE_REQUIREMENTS.items():
            hits = sum(1 for s in req if s.lower() in have)
            if hits > best_hits:
                best_role, best_hits = role, hits
        if not best_role or best_hits < 2:
            return None, {}
        req = ROLE_REQUIREMENTS[best_role]
        return best_role, {
            "role": best_role,
            "key_skills": req,
            "have": [s for s in req if s.lower() in have],
            "missing": [s for s in req if s.lower() not in have],
            "coverage_pct": round(best_hits / len(req) * 100),
            "note": "Rule-based suggestion from a curated role/skill map (not live job-market data).",
        }
