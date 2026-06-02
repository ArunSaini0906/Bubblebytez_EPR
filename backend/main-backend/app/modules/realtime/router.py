from __future__ import annotations

import asyncio
from collections import deque
from datetime import datetime, timezone
from threading import Lock
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, WebSocket, WebSocketDisconnect, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.security import decode_access_token
from app.db.session import SessionLocal, get_db
from app.models import AnalyticsEvent, AuditLog, User, UserRole
from app.modules.analytics.router import _dashboard_payload
from app.modules.tenant import resolve_school_id


router = APIRouter(prefix="/realtime", tags=["realtime"])


class InMemoryRealtimeBus:
    def __init__(self, max_events: int = 1000) -> None:
        self._events: deque[dict[str, Any]] = deque(maxlen=max_events)
        self._lock = Lock()

    def publish(self, event: dict[str, Any]) -> None:
        with self._lock:
            self._events.append(event)

    def since(
        self,
        *,
        after_id: int,
        school_id: int | None,
        channels: set[str],
        include_platform: bool,
        finance_allowed: bool,
    ) -> list[dict[str, Any]]:
        with self._lock:
            events = list(self._events)
        filtered = []
        for event in events:
            event_id = int(event.get("id") or 0)
            if event_id <= after_id:
                continue
            event_school_id = event.get("schoolId")
            if event_school_id is None and not include_platform:
                continue
            if event_school_id is not None and school_id is not None and event_school_id != school_id:
                continue
            if event_school_id is not None and school_id is None and not include_platform:
                continue
            if channels and event.get("channel") not in channels:
                continue
            if not finance_allowed and event.get("channel") in {"finance", "payments", "fee_status"}:
                continue
            filtered.append(event)
        return filtered


realtime_bus = InMemoryRealtimeBus()


def _next_event_id(db: Session) -> int:
    db.flush()
    latest = db.scalar(select(AnalyticsEvent.id).order_by(AnalyticsEvent.id.desc()).limit(1)) or 0
    return int(latest)


def publish_realtime_event(
    db: Session,
    *,
    school_id: int | None,
    event_type: str,
    channel: str,
    payload: dict[str, Any],
    actor_user: User | None = None,
) -> AnalyticsEvent:
    event = AnalyticsEvent(
        school_id=school_id,
        actor_user_id=actor_user.id if actor_user else None,
        event_type=event_type,
        channel=channel,
        payload=payload,
    )
    db.add(event)
    db.flush()
    realtime_bus.publish(
        {
            "id": event.id or _next_event_id(db),
            "event": event_type,
            "channel": channel,
            "schoolId": school_id,
            "actorUserId": actor_user.id if actor_user else None,
            "payload": payload,
            "createdAt": datetime.now(timezone.utc).isoformat(),
        }
    )
    return event


def _authenticate_websocket(token: str | None, db: Session) -> User | None:
    if not token:
        return None
    payload = decode_access_token(token)
    if not payload or not payload.get("sub"):
        return None
    user = db.get(User, int(payload["sub"]))
    if not user or not user.active:
        return None
    return user


def _finance_allowed(user: User) -> bool:
    return user.role in {
        UserRole.SUPER_ADMIN.value,
        UserRole.ADMIN.value,
        UserRole.ACCOUNTANT.value,
        UserRole.PRINCIPAL.value,
        UserRole.MANAGEMENT.value,
        UserRole.PARENT.value,
        UserRole.STUDENT.value,
    }


def _event_query(
    db: Session,
    *,
    user: User,
    scoped_school_id: int | None,
    after_id: int,
    channels: set[str],
) -> list[AnalyticsEvent]:
    query = select(AnalyticsEvent).where(AnalyticsEvent.id > after_id).order_by(AnalyticsEvent.id).limit(100)
    if user.role == UserRole.SUPER_ADMIN.value:
        if scoped_school_id is not None:
            query = query.where(AnalyticsEvent.school_id == scoped_school_id)
        query = query.where(AnalyticsEvent.channel.notin_(["payments", "fee_status"]))
    else:
        query = query.where(AnalyticsEvent.school_id == user.school_id)
        if not _finance_allowed(user):
            query = query.where(AnalyticsEvent.channel.notin_(["finance", "payments", "fee_status"]))
    if channels:
        query = query.where(AnalyticsEvent.channel.in_(channels))
    return list(db.scalars(query).all())


def _event_to_wire(event: AnalyticsEvent) -> dict[str, Any]:
    return {
        "id": event.id,
        "event": event.event_type,
        "channel": event.channel,
        "schoolId": event.school_id,
        "actorUserId": event.actor_user_id,
        "payload": event.payload,
        "createdAt": event.created_at.isoformat() if event.created_at else None,
    }


def _audit_log_to_wire(row: AuditLog) -> dict[str, Any]:
    return {
        "id": row.id,
        "event": row.action,
        "channel": "analytics",
        "schoolId": row.school_id,
        "actorUserId": row.user_id,
        "payload": {
            "entity": row.entity,
            "entityId": row.entity_id,
            "metadata": row.metadata_json,
            "ipAddress": row.ip_address,
        },
        "createdAt": row.created_at.isoformat() if row.created_at else None,
    }


def _activity_fallback_query(
    db: Session,
    *,
    user: User,
    scoped_school_id: int | None,
    after_id: int,
    channels: set[str],
) -> list[AuditLog]:
    if channels and "analytics" not in channels and "audit" not in channels:
        return []
    query = select(AuditLog).where(AuditLog.id > after_id).order_by(AuditLog.created_at.desc()).limit(50)
    if user.role == UserRole.SUPER_ADMIN.value:
        if scoped_school_id is not None:
            query = query.where(AuditLog.school_id == scoped_school_id)
    else:
        query = query.where(AuditLog.school_id == user.school_id)
    return list(db.scalars(query).all())


@router.get("/events")
def list_events(
    after_id: int = 0,
    school_id: int | None = None,
    channels: str | None = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> list[dict[str, Any]]:
    scoped_school_id = None
    if current_user.role == UserRole.SUPER_ADMIN.value:
        scoped_school_id = resolve_school_id(db, current_user, school_id) if school_id else None
    else:
        scoped_school_id = resolve_school_id(db, current_user, school_id)
    channel_set = {item.strip() for item in (channels or "").split(",") if item.strip()}
    events = [
        _event_to_wire(event)
        for event in _event_query(
            db,
            user=current_user,
            scoped_school_id=scoped_school_id,
            after_id=after_id,
            channels=channel_set,
        )
    ]
    if events:
        return events
    return [
        _audit_log_to_wire(row)
        for row in _activity_fallback_query(
            db,
            user=current_user,
            scoped_school_id=scoped_school_id,
            after_id=after_id,
            channels=channel_set,
        )
    ]


@router.websocket("/ws")
async def realtime_socket(websocket: WebSocket) -> None:
    await websocket.accept()
    token = websocket.query_params.get("token")
    school_param = websocket.query_params.get("school_id")
    channel_set = {
        item.strip()
        for item in (websocket.query_params.get("channels") or "").split(",")
        if item.strip()
    }

    db = SessionLocal()
    try:
        user = _authenticate_websocket(token, db)
        if not user:
            await websocket.close(code=status.WS_1008_POLICY_VIOLATION, reason="Unauthorized")
            return
        requested_school_id = int(school_param) if school_param else None
        if user.role == UserRole.SUPER_ADMIN.value:
            scoped_school_id = resolve_school_id(db, user, requested_school_id) if requested_school_id else None
        else:
            scoped_school_id = resolve_school_id(db, user, requested_school_id)

        finance_allowed = _finance_allowed(user)
        last_event_id = 0
        await websocket.send_json(
            {
                "event": "realtime.connected",
                "channel": "system",
                "schoolId": scoped_school_id,
                "payload": {"role": user.role, "channels": sorted(channel_set)},
            }
        )

        while True:
            try:
                message = await asyncio.wait_for(websocket.receive_json(), timeout=2.0)
                if "channels" in message and isinstance(message["channels"], list):
                    channel_set = {str(item) for item in message["channels"]}
                if "schoolId" in message and user.role == UserRole.SUPER_ADMIN.value:
                    scoped_school_id = resolve_school_id(db, user, int(message["schoolId"])) if message["schoolId"] else None
            except asyncio.TimeoutError:
                pass

            db.expire_all()
            events = _event_query(
                db,
                user=user,
                scoped_school_id=scoped_school_id,
                after_id=last_event_id,
                channels=channel_set,
            )
            for event in events:
                await websocket.send_json(_event_to_wire(event))
                last_event_id = max(last_event_id, event.id)

            snapshot = _dashboard_payload(db, user, scoped_school_id)
            await websocket.send_json(
                {
                    "event": "dashboard.snapshot",
                    "channel": "analytics",
                    "schoolId": scoped_school_id,
                    "payload": snapshot,
                    "createdAt": datetime.now(timezone.utc).isoformat(),
                }
            )
    except WebSocketDisconnect:
        return
    except HTTPException as exc:
        await websocket.close(code=status.WS_1008_POLICY_VIOLATION, reason=str(exc.detail))
    finally:
        db.close()
