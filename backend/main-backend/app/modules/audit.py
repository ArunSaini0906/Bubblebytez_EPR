from sqlalchemy.orm import Session

from app.models import AuditLog, User


def record_audit_log(
    db: Session,
    *,
    action: str,
    user: User | None = None,
    school_id: int | None = None,
    entity: str | None = None,
    entity_id: str | int | None = None,
    metadata: dict | None = None,
    ip_address: str | None = None,
) -> AuditLog:
    log = AuditLog(
        school_id=school_id if school_id is not None else (user.school_id if user else None),
        user_id=user.id if user else None,
        action=action,
        entity=entity,
        entity_id=str(entity_id) if entity_id is not None else None,
        metadata_json=metadata or {},
        ip_address=ip_address,
    )
    db.add(log)
    return log
