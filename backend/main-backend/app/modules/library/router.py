from datetime import datetime, timedelta, timezone
from decimal import Decimal

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, require_roles
from app.db.session import get_db
from app.models import BookInventory, IssueReturn, Student, User, UserRole
from app.modules.tenant import can_monitor_library, resolve_school_id


router = APIRouter(prefix="/library", tags=["library"])
FINE_PER_DAY = Decimal("5.00")


def _money(value: object) -> float:
    return float(value or 0)


@router.get("/books")
def list_books(
    school_id: int | None = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> list[dict]:
    if not can_monitor_library(current_user):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Insufficient permissions")
    scoped_school_id = resolve_school_id(db, current_user, school_id)
    books = db.scalars(
        select(BookInventory).where(BookInventory.school_id == scoped_school_id).order_by(BookInventory.title)
    ).all()
    return [
        {
            "id": book.id,
            "isbn": book.isbn,
            "title": book.title,
            "author": book.author,
            "category": book.category,
            "totalCopies": book.total_copies,
            "availableCopies": book.available_copies,
        }
        for book in books
    ]


@router.post("/books", status_code=status.HTTP_201_CREATED)
def create_book(
    payload: dict,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(UserRole.LIBRARIAN)),
) -> dict:
    school_id = resolve_school_id(db, current_user, payload.get("school_id") or payload.get("schoolId"))
    title = (payload.get("title") or "").strip()
    if not title:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="Book title is required")
    copies = int(payload.get("totalCopies") or payload.get("total_copies") or 1)
    book = BookInventory(
        school_id=school_id,
        isbn=payload.get("isbn"),
        title=title,
        author=payload.get("author"),
        category=payload.get("category"),
        total_copies=copies,
        available_copies=copies,
    )
    db.add(book)
    db.commit()
    db.refresh(book)
    return {"id": book.id, "title": book.title, "availableCopies": book.available_copies}


@router.get("/issues")
def list_issues(
    school_id: int | None = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> list[dict]:
    if not can_monitor_library(current_user):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Insufficient permissions")
    scoped_school_id = resolve_school_id(db, current_user, school_id)
    rows = db.execute(
        select(IssueReturn, BookInventory.title, Student.full_name)
        .join(BookInventory, BookInventory.id == IssueReturn.book_id)
        .join(Student, Student.id == IssueReturn.student_id)
        .where(IssueReturn.school_id == scoped_school_id)
        .order_by(IssueReturn.issued_at.desc())
    ).all()
    return [
        {
            "id": issue.id,
            "bookId": issue.book_id,
            "bookTitle": title,
            "studentId": issue.student_id,
            "studentName": student_name,
            "issuedAt": issue.issued_at.isoformat() if issue.issued_at else None,
            "dueAt": issue.due_at.isoformat(),
            "returnedAt": issue.returned_at.isoformat() if issue.returned_at else None,
            "fineAmount": _money(issue.fine_amount),
            "status": issue.status,
        }
        for issue, title, student_name in rows
    ]


@router.post("/issues", status_code=status.HTTP_201_CREATED)
def issue_book(
    payload: dict,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(UserRole.LIBRARIAN)),
) -> dict:
    school_id = resolve_school_id(db, current_user, payload.get("school_id") or payload.get("schoolId"))
    book = db.get(BookInventory, int(payload.get("book_id") or payload.get("bookId")))
    student = db.get(Student, int(payload.get("student_id") or payload.get("studentId")))
    if not book or book.school_id != school_id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Book not found")
    if not student or student.school_id != school_id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Student not found")
    if book.available_copies < 1:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="No copies available")
    days = int(payload.get("days") or 14)
    book.available_copies -= 1
    issue = IssueReturn(
        school_id=school_id,
        book_id=book.id,
        student_id=student.id,
        issued_by=current_user.id,
        due_at=datetime.now(timezone.utc) + timedelta(days=days),
        status="issued",
    )
    db.add(issue)
    db.commit()
    db.refresh(issue)
    return {"id": issue.id, "bookId": book.id, "studentId": student.id, "status": issue.status}


@router.post("/issues/{issue_id}/return")
def return_book(
    issue_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(UserRole.LIBRARIAN)),
) -> dict:
    issue = db.get(IssueReturn, issue_id)
    if not issue:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Issue record not found")
    resolve_school_id(db, current_user, issue.school_id)
    if issue.returned_at:
        return {"id": issue.id, "status": issue.status, "fineAmount": _money(issue.fine_amount)}
    returned_at = datetime.now(timezone.utc)
    overdue_days = max(0, (returned_at.date() - issue.due_at.date()).days)
    issue.returned_at = returned_at
    issue.fine_amount = overdue_days * FINE_PER_DAY
    issue.status = "returned"
    book = db.get(BookInventory, issue.book_id)
    if book:
        book.available_copies = min(book.total_copies, book.available_copies + 1)
    db.commit()
    return {"id": issue.id, "status": issue.status, "fineAmount": _money(issue.fine_amount)}
