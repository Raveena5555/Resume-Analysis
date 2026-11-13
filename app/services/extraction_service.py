"""Hybrid extraction: deterministic parser (regex + skill dictionary + section heuristics),
optionally refined by an LLM that returns schema-validated JSON."""
import logging
import re
from datetime import date

from app.schemas import ExtractedResume
from app.services.llm_client import llm
from app.services.skills_catalog import extract_skills, normalize_skills

log = logging.getLogger(__name__)

SECTION_HEADERS = {
    "summary": {"summary", "profile", "objective", "about me", "professional summary", "career objective"},
    "skills": {"skills", "technical skills", "core competencies", "tech stack", "key skills", "technologies"},
    "experience": {"experience", "work experience", "professional experience", "employment history", "work history", "employment"},
    "projects": {"projects", "personal projects", "academic projects", "key projects", "project experience"},
    "education": {"education", "academic background", "qualifications", "academics", "education details"},
}
TITLE_WORDS = ("engineer", "developer", "analyst", "manager", "lead", "architect", "consultant", "designer",
               "scientist", "intern", "administrator", "specialist", "tester", "qa", "officer", "executive", "programmer")
DEGREE_RE = re.compile(r"\b(b\.?tech|b\.?e\.?|m\.?tech|m\.?e\.?|b\.?sc|m\.?sc|bca|mca|mba|bachelor|master|ph\.?d|diploma|b\.?com|m\.?com)\b", re.I)
EMAIL_RE = re.compile(r"[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}")
PHONE_RE = re.compile(r"(?<!\d)(\+?\d[\d\s\-().]{8,16}\d)(?!\d)")
EXPLICIT_EXP_RE = re.compile(r"(\d+(?:\.\d+)?)\s*\+?\s*(?:years|yrs)\b", re.I)
_MON = "Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Sept|Oct|Nov|Dec"
_DATE = rf"(?:(?:{_MON})[a-z]*\.?\s+\d{{4}}|\d{{1,2}}/\d{{4}}|\d{{4}})"
DATE_RANGE_RE = re.compile(rf"({_DATE})\s*(?:-|–|—|to)\s*(Present|Current|Now|Till date|{_DATE})", re.I)
BULLET = ("•", "-", "*", "▪", "●", "·", "–")
MONTHS = {m.lower(): i + 1 for i, m in enumerate("Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split())}


def _parse_date(s: str) -> date | None:
    s = s.strip().lower()
    if s in {"present", "current", "now", "till date"}:
        return date.today()
    m = re.match(r"([a-z]{3})[a-z]*\.?\s+(\d{4})", s)
    if m and m.group(1) in MONTHS:
        return date(int(m.group(2)), MONTHS[m.group(1)], 1)
    m = re.match(r"(\d{1,2})/(\d{4})", s)
    if m and 1 <= int(m.group(1)) <= 12:
        return date(int(m.group(2)), int(m.group(1)), 1)
    m = re.match(r"(\d{4})$", s)
    return date(int(m.group(1)), 1, 1) if m else None


def _looks_like_title(s: str) -> bool:
    return any(w in s.lower() for w in TITLE_WORDS)


def _split_header(h: str) -> tuple[str, str]:
    """'Senior Engineer at Infosys' / 'Infosys | Developer' -> (title, company)."""
    h = h.strip(" -|,•·–—")
    low = h.lower()
    if " at " in low:
        i = low.index(" at ")
        return h[:i].strip(), h[i + 4:].strip()
    for sep in ("|", " - ", " – ", " — ", ","):
        if sep in h:
            a, b = (x.strip() for x in h.split(sep, 1))
            if _looks_like_title(b) and not _looks_like_title(a):
                return b, a
            return a, b
    return (h, "") if _looks_like_title(h) else ("", h)


class ExtractionService:
    # ---------- public ----------
    def extract(self, text: str) -> tuple[ExtractedResume, dict[str, str]]:
        sections = self.split_sections(text)
        data = self._rule_based(text, sections)

        if llm.enabled:
            refined = self._llm_refine(text)
            if refined:
                data = self._merge(data, refined)
        data.skills = normalize_skills(data.skills)
        return data, sections

    # ---------- sections ----------
    def split_sections(self, text: str) -> dict[str, str]:
        sections: dict[str, list[str]] = {"header": []}
        current = "header"
        for line in text.splitlines():
            key = line.strip().lower().rstrip(":").strip()
            hit = next((name for name, names in SECTION_HEADERS.items() if key in names), None)
            if hit:
                current = hit
                sections.setdefault(current, [])
            else:
                sections[current].append(line)
        return {k: "\n".join(v).strip() for k, v in sections.items() if "\n".join(v).strip()}

    # ---------- rule based ----------
    def _rule_based(self, text: str, sections: dict[str, str]) -> ExtractedResume:
        email = (m.group(0).lower() if (m := EMAIL_RE.search(text)) else None)
        experiences = self._experiences(sections.get("experience", ""))
        current = next((e for e in experiences if e.get("end", "").lower() in {"present", "current", "now", "till date"}),
                       experiences[0] if experiences else {})
        skills_text = sections.get("skills", "") + "\n" + text
        return ExtractedResume(
            full_name=self._name(text),
            email=email,
            phone=self._phone(text),
            current_company=current.get("company") or None,
            current_title=current.get("title") or None,
            total_exp_years=self._total_exp(text, sections.get("experience", "")),
            summary=(sections.get("summary", "")[:600] or None),
            skills=extract_skills(skills_text),
            experiences=experiences,
            projects=self._projects(sections.get("projects", "")),
            education=[l.strip() for l in sections.get("education", "").splitlines() if DEGREE_RE.search(l)][:5],
        )

    @staticmethod
    def _name(text: str) -> str | None:
        for line in [l.strip() for l in text.splitlines() if l.strip()][:6]:
            if "@" in line or any(c.isdigit() for c in line) or len(line) > 40:
                continue
            words = line.replace(",", " ").split()
            if 2 <= len(words) <= 4 and all(re.fullmatch(r"[A-Za-z.\-']+", w) for w in words):
                if line.lower() not in {n for names in SECTION_HEADERS.values() for n in names} and "resume" not in line.lower():
                    return line.title() if line.isupper() else line
        return None

    @staticmethod
    def _phone(text: str) -> str | None:
        for m in PHONE_RE.finditer(text):
            digits = re.sub(r"\D", "", m.group(1))
            if 10 <= len(digits) <= 13:
                return m.group(1).strip()
        return None

    @staticmethod
    def _total_exp(text: str, exp_section: str) -> float | None:
        explicit = [float(x) for x in EXPLICIT_EXP_RE.findall(text) if float(x) <= 45]
        if explicit:
            return max(explicit)
        starts, ends = [], []
        for m in DATE_RANGE_RE.finditer(exp_section):
            s, e = _parse_date(m.group(1)), _parse_date(m.group(2))
            if s and e and e >= s:
                starts.append(s), ends.append(e)
        if starts:
            months = (max(ends).year - min(starts).year) * 12 + (max(ends).month - min(starts).month)
            return round(months / 12, 1)
        return None

    @staticmethod
    def _experiences(section: str) -> list[dict]:
        lines = [l.rstrip() for l in section.splitlines()]
        entries: list[dict] = []
        prev_header = ""
        for line in lines:
            if not line.strip():
                continue
            m = DATE_RANGE_RE.search(line)
            if m:
                header = (line[:m.start()] + " " + line[m.end():]).strip(" -|,•·–—()")
                if not header:
                    header = prev_header
                title, company = _split_header(header)
                entries.append({"title": title, "company": company, "start": m.group(1), "end": m.group(2), "description": ""})
            elif entries and line.lstrip().startswith(BULLET):
                entries[-1]["description"] += line.strip(" •-*▪●·–") + "\n"
            elif not line.lstrip().startswith(BULLET):
                prev_header = line.strip()
        for e in entries:
            e["description"] = e["description"].strip()
        return entries

    @staticmethod
    def _projects(section: str) -> list[dict]:
        projects: list[dict] = []
        for line in section.splitlines():
            if not line.strip():
                continue
            if not line.lstrip().startswith(BULLET) and len(line.strip()) < 90:
                projects.append({"name": line.strip(" :-"), "description": "", "tech_stack": []})
            elif projects:
                projects[-1]["description"] += line.strip(" •-*▪●·–") + " "
        for p in projects:
            p["description"] = p["description"].strip()
            p["tech_stack"] = extract_skills(p["name"] + " " + p["description"])
        return projects[:10]

    # ---------- LLM ----------
    def _llm_refine(self, text: str) -> ExtractedResume | None:
        system = (
            "You are a precise resume parser. Return ONLY one JSON object, no prose, with keys: "
            "full_name, email, phone, current_company, current_title, total_exp_years (number), summary, "
            "skills (array of strings), experiences (array of {title, company, start, end, description}), "
            "projects (array of {name, description, tech_stack[]}), education (array of strings). "
            "Use null for unknown scalars and [] for unknown lists. Never invent information."
        )
        data = llm.complete_json(system, f"RESUME TEXT:\n{text[:12000]}")
        if not data:
            return None
        try:
            return ExtractedResume.model_validate(data)
        except Exception:
            log.warning("LLM JSON failed schema validation; using rule-based output only")
            return None

    @staticmethod
    def _merge(base: ExtractedResume, llm_data: ExtractedResume) -> ExtractedResume:
        merged = base.model_copy()
        for field in ExtractedResume.model_fields:
            v = getattr(llm_data, field)
            if v not in (None, "", [], {}):
                setattr(merged, field, v)
        merged.skills = list(dict.fromkeys([*llm_data.skills, *base.skills]))  # union
        if merged.email:
            merged.email = merged.email.lower()
        return merged
