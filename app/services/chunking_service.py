from app.schemas import ExtractedResume


class ChunkingService:
    MAX_CHARS = 800
    OVERLAP = 100

    def build(self, data: ExtractedResume, sections: dict[str, str]) -> list[dict]:
        chunks = [{
            "section": "profile",
            "content": (
                f"{data.full_name or 'Candidate'} - {data.current_title or ''} at {data.current_company or ''}. "
                f"{data.total_exp_years or 'Unknown'} years experience. Skills: {', '.join(data.skills)}."
            ),
        }]
        for name, body in sections.items():
            if name == "header":
                continue
            for piece in self._window(body):
                chunks.append({"section": name, "content": piece})
        return chunks

    def _window(self, text: str) -> list[str]:
        text = text.strip()
        if len(text) <= self.MAX_CHARS:
            return [text] if text else []
        out, start = [], 0
        while start < len(text):
            end = min(start + self.MAX_CHARS, len(text))
            if end < len(text):  # prefer breaking on a newline / space
                cut = max(text.rfind("\n", start, end), text.rfind(" ", start, end))
                end = cut if cut > start + self.MAX_CHARS // 2 else end
            out.append(text[start:end].strip())
            if end >= len(text):
                break
            start = end - self.OVERLAP
        return [c for c in out if c]
