import re


INTENT_KEYWORDS = {
    "progress_report": ["progress", "completion", "report", "grade", "performance"],
    "transport_query": ["bus", "route", "transport", "pickup", "drop", "vehicle"],
    "check_course": ["course", "class", "subject", "enrolled"],
    "fee_query": ["fee", "fees", "payment", "dues", "pending", "paid", "invoice"],
    "library_query": ["book", "library", "issue", "return", "isbn"],
    "attendance_query": ["attendance", "present", "absent"],
    "admin_support": ["admin", "school", "subscription", "plan", "logo", "permission", "role"],
    "ask_doubt": ["doubt", "question", "explain", "help", "what is", "how do"],
}


def classify_query(query: str) -> tuple[str, dict[str, str | int | None]]:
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

    course_match = re.search(r"(?:my|for|in|show)\s+([a-z][a-z0-9 ]{1,60}?)(?:\s+progress|\s+course|\s+class|$)", normalized)
    if course_match:
        course_name = course_match.group(1).strip()
        if course_name not in {"my", "the", "all"}:
            entities["course_name"] = course_name

    return intent, entities


ROLE_BY_INTENT = {
    "progress_report": "TEACHER",
    "attendance_query": "TEACHER",
    "transport_query": "TRANSPORT_MANAGER",
    "check_course": "TEACHER",
    "fee_query": "ACCOUNTANT",
    "library_query": "LIBRARIAN",
    "admin_support": "ADMIN",
    "ask_doubt": "TEACHER",
}


SUGGESTIONS_BY_ROLE = {
    "SUPER_ADMIN": ["Review global dashboard", "Open school management", "Check subscription status"],
    "ADMIN": ["Open school dashboard", "Review pending fees", "Manage roles and permissions"],
    "PRINCIPAL": ["Review school KPIs", "Check teacher performance", "Open compliance reports"],
    "MANAGEMENT": ["Review revenue", "Check enrollment trends", "Open executive analytics"],
    "TEACHER": ["Check class attendance", "Review homework", "Open student progress"],
    "ACCOUNTANT": ["Open fee ledger", "Review payroll", "Check defaulter risk"],
    "HR": ["Review leave requests", "Open staff records", "Check performance reviews"],
    "STAFF": ["Open staff dashboard", "Review assigned tasks", "Check reports"],
    "LIBRARIAN": ["Open library inventory", "Check issue/return records", "Search books"],
    "TRANSPORT_MANAGER": ["Open route optimizer", "Check bus occupancy", "Review safety alerts"],
    "BUS_OPERATOR": ["Open transport routes", "Check bus assignments", "Review route optimization"],
    "SECURITY_GUARD": ["Open visitor log", "Review gate passes", "Check exit approvals"],
    "STUDENT": ["Open homework", "Check timetable", "View results"],
    "PARENT": ["Open notifications", "Check fees", "View child attendance"],
}


def route_chat(message: str, requested_role: str | None = None) -> tuple[str, dict[str, str | int | None], str, float]:
    intent, entities = classify_query(message)
    routed_role = (requested_role or ROLE_BY_INTENT.get(intent) or "TEACHER").upper()
    if routed_role == "BUS DRIVER":
        routed_role = "BUS_OPERATOR"
    confidence = 0.55
    normalized = message.lower()
    if any(keyword in normalized for keyword in INTENT_KEYWORDS.get(intent, [])):
        confidence = 0.82
    return intent, entities, routed_role, confidence


def suggestions_for_role(role: str) -> list[str]:
    return SUGGESTIONS_BY_ROLE.get(role.upper(), SUGGESTIONS_BY_ROLE["TEACHER"])
