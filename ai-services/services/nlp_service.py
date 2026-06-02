import re


INTENT_KEYWORDS = {
    "progress_report": ["progress", "completion", "report", "grade", "performance"],
    "transport_query": ["bus", "route", "transport", "pickup", "drop", "vehicle"],
    "check_course": ["course", "class", "subject", "enrolled"],
    "ask_doubt": ["doubt", "question", "explain", "help", "what is", "how do"],
}


class NLPResolver:
    def __init__(self) -> None:
        self._nlp = None
        try:
            import spacy

            self._nlp = spacy.blank("en")
            ruler = self._nlp.add_pipe("entity_ruler")
            ruler.add_patterns(
                [
                    {"label": "COURSE", "pattern": "math"},
                    {"label": "COURSE", "pattern": "mathematics"},
                    {"label": "COURSE", "pattern": "physics"},
                    {"label": "COURSE", "pattern": "chemistry"},
                    {"label": "COURSE", "pattern": "english"},
                    {"label": "COURSE", "pattern": "computer science"},
                ]
            )
        except Exception:
            self._nlp = None

    def parse(self, query: str) -> dict:
        normalized = query.lower().strip()
        scores = {
            intent: sum(1 for keyword in keywords if keyword in normalized)
            for intent, keywords in INTENT_KEYWORDS.items()
        }
        intent = max(scores, key=scores.get)
        if scores[intent] == 0:
            intent = "ask_doubt"

        entities: dict[str, str | int | None] = {"course_name": None, "student_id": None}
        student_match = re.search(r"\b(?:student|id|student id)\s*[:#-]?\s*(\d+)\b", normalized)
        if student_match:
            entities["student_id"] = int(student_match.group(1))

        if self._nlp is not None:
            doc = self._nlp(normalized)
            for ent in doc.ents:
                if ent.label_ == "COURSE":
                    entities["course_name"] = ent.text

        if not entities["course_name"]:
            course_match = re.search(
                r"(?:my|for|in|show)\s+([a-z][a-z0-9 ]{1,60}?)(?:\s+progress|\s+course|\s+class|$)",
                normalized,
            )
            if course_match:
                course_name = course_match.group(1).strip()
                if course_name not in {"my", "the", "all"}:
                    entities["course_name"] = course_name

        return {"intent": intent, "entities": entities}
