RESTRICTED_BY_ROLE = {
    "SUPER_ADMIN": {"salary", "salaries", "salary slip", "employee bank", "liabilities"},
    "TEACHER": {"payroll", "salary", "salaries", "liabilities", "assets", "fee collection"},
    "STUDENT": {"payroll", "salary", "finance", "liabilities", "assets", "other school"},
    "PARENT": {"payroll", "salary", "liabilities", "assets", "other school"},
}


def blocked_reason(role: str, message: str) -> str | None:
    normalized = message.lower()
    for term in RESTRICTED_BY_ROLE.get(role.upper(), set()):
        if term in normalized:
            return f"{role.upper()} cannot access {term}"
    return None
