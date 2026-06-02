from datetime import date
from decimal import Decimal

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, require_roles
from app.db.session import get_db
from app.models import LeaveRequest, StaffAttendance, StaffProfile, StaffSalary, StaffTask, User, UserRole
from app.modules.tenant import resolve_school_id


router = APIRouter(prefix="/staff", tags=["staff"])
STAFF_OPERATIONS_ROLES = (UserRole.ADMIN, UserRole.PRINCIPAL, UserRole.HR, UserRole.STAFF)
STAFF_DASHBOARD_ROLES = (
    UserRole.ADMIN,
    UserRole.PRINCIPAL,
    UserRole.HR,
    UserRole.STAFF,
    UserRole.ACCOUNTANT,
    UserRole.LIBRARIAN,
    UserRole.TRANSPORT_MANAGER,
    UserRole.BUS_OPERATOR,
    UserRole.SECURITY_GUARD,
)
STAFF_SELF_ROLES = {
    UserRole.STAFF.value,
    UserRole.HR.value,
    UserRole.ACCOUNTANT.value,
    UserRole.LIBRARIAN.value,
    UserRole.TRANSPORT_MANAGER.value,
    UserRole.BUS_OPERATOR.value,
    UserRole.SECURITY_GUARD.value,
}
SALARY_VIEW_ROLES = {
    UserRole.ADMIN.value,
    UserRole.PRINCIPAL.value,
    UserRole.HR.value,
    UserRole.ACCOUNTANT.value,
}


def _money(value: object) -> float:
    if isinstance(value, Decimal):
        return float(value)
    return float(value or 0)


@router.get("")
def list_staff(
    school_id: int | None = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(*STAFF_DASHBOARD_ROLES)),
) -> list[dict]:
    scoped_school_id = resolve_school_id(db, current_user, school_id)
    can_view_salary = current_user.role in SALARY_VIEW_ROLES
    rows = db.execute(
        select(StaffProfile, User.name, User.email)
        .join(User, User.id == StaffProfile.user_id)
        .where(StaffProfile.school_id == scoped_school_id)
        .order_by(User.name)
    ).all()
    return [
        {
            "id": staff.id,
            "userId": staff.user_id,
            "name": name,
            "email": email,
            "department": staff.department,
            "designation": staff.designation,
            "employeeCode": staff.employee_code,
            "baseSalary": _money(staff.base_salary) if can_view_salary else None,
            "active": staff.active,
        }
        for staff, name, email in rows
    ]


@router.post("/attendance", status_code=status.HTTP_201_CREATED)
def mark_attendance(
    payload: dict,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(*STAFF_OPERATIONS_ROLES)),
) -> dict:
    staff_id = int(payload.get("staff_id") or payload.get("staffId"))
    staff = db.get(StaffProfile, staff_id)
    if not staff:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Staff member not found")
    resolve_school_id(db, current_user, staff.school_id)
    attendance_date = date.fromisoformat((payload.get("date") or date.today().isoformat())[:10])
    status_value = payload.get("status") or "present"
    record = db.scalar(
        select(StaffAttendance).where(
            StaffAttendance.staff_id == staff_id,
            StaffAttendance.attendance_date == attendance_date,
        )
    )
    if record:
        record.status = status_value
    else:
        record = StaffAttendance(
            staff_id=staff_id,
            school_id=staff.school_id,
            attendance_date=attendance_date,
            status=status_value,
        )
        db.add(record)
    db.commit()
    return {"id": record.id, "staffId": staff_id, "date": attendance_date.isoformat(), "status": status_value}


@router.post("/tasks", status_code=status.HTTP_201_CREATED)
def assign_task(
    payload: dict,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(UserRole.ADMIN, UserRole.PRINCIPAL, UserRole.HR)),
) -> dict:
    staff_id = int(payload.get("staff_id") or payload.get("staffId"))
    staff = db.get(StaffProfile, staff_id)
    if not staff:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Staff member not found")
    resolve_school_id(db, current_user, staff.school_id)
    title = (payload.get("title") or "").strip()
    if not title:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="Task title is required")
    task = StaffTask(
        staff_id=staff.id,
        school_id=staff.school_id,
        title=title,
        description=payload.get("description"),
        due_date=date.fromisoformat(payload["dueDate"][:10]) if payload.get("dueDate") else None,
    )
    db.add(task)
    db.commit()
    db.refresh(task)
    return {"id": task.id, "staffId": task.staff_id, "title": task.title, "status": task.status}


@router.post("/leave", status_code=status.HTTP_201_CREATED)
def request_leave(
    payload: dict,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> dict:
    staff_id = int(payload.get("staff_id") or payload.get("staffId"))
    staff = db.get(StaffProfile, staff_id)
    if not staff:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Staff member not found")
    if current_user.role in STAFF_SELF_ROLES and staff.user_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Staff can only request their own leave")
    resolve_school_id(db, current_user, staff.school_id)
    leave = LeaveRequest(
        staff_id=staff.id,
        school_id=staff.school_id,
        starts_on=date.fromisoformat(payload["startsOn"][:10]),
        ends_on=date.fromisoformat(payload["endsOn"][:10]),
        reason=payload.get("reason"),
        status="pending",
    )
    db.add(leave)
    db.commit()
    db.refresh(leave)
    return {"id": leave.id, "staffId": staff.id, "status": leave.status}


@router.put("/leave/{leave_id}")
def review_leave(
    leave_id: int,
    payload: dict,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(UserRole.ADMIN, UserRole.PRINCIPAL, UserRole.HR)),
) -> dict:
    leave = db.get(LeaveRequest, leave_id)
    if not leave:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Leave request not found")
    resolve_school_id(db, current_user, leave.school_id)
    leave.status = payload.get("status") or leave.status
    db.commit()
    return {"id": leave.id, "status": leave.status}


@router.get("/dashboard")
def staff_dashboard(
    school_id: int | None = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(*STAFF_DASHBOARD_ROLES)),
) -> dict:
    scoped_school_id = resolve_school_id(db, current_user, school_id)
    total_staff = db.scalar(select(func.count()).select_from(StaffProfile).where(StaffProfile.school_id == scoped_school_id)) or 0
    present_today = db.scalar(
        select(func.count()).select_from(StaffAttendance).where(
            StaffAttendance.school_id == scoped_school_id,
            StaffAttendance.attendance_date == date.today(),
            StaffAttendance.status == "present",
        )
    ) or 0
    open_tasks = db.scalar(
        select(func.count()).select_from(StaffTask).where(
            StaffTask.school_id == scoped_school_id,
            StaffTask.status != "closed",
        )
    ) or 0
    pending_leaves = db.scalar(
        select(func.count()).select_from(LeaveRequest).where(
            LeaveRequest.school_id == scoped_school_id,
            LeaveRequest.status == "pending",
        )
    ) or 0
    payroll = None
    if current_user.role in SALARY_VIEW_ROLES:
        payroll = db.scalar(
            select(func.coalesce(func.sum(StaffSalary.net_amount), 0)).where(StaffSalary.school_id == scoped_school_id)
        )
    performance = 0 if total_staff == 0 else round((present_today / total_staff) * 100, 2)
    return {
        "schoolId": scoped_school_id,
        "totalStaff": total_staff,
        "presentToday": present_today,
        "openTasks": open_tasks,
        "pendingLeaves": pending_leaves,
        "payrollTotal": _money(payroll) if payroll is not None else None,
        "attendancePerformance": performance,
    }
