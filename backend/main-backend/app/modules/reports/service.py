from collections import defaultdict
from datetime import datetime, timezone
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Exam, GradingRule, Mark, ReportCard, School, Student


DEFAULT_GRADES = [
    ("A+", 90, 100, 10.0, "Outstanding"),
    ("A", 80, 89.99, 9.0, "Excellent"),
    ("B+", 70, 79.99, 8.0, "Very good"),
    ("B", 60, 69.99, 7.0, "Good"),
    ("C", 50, 59.99, 6.0, "Needs steady practice"),
    ("D", 40, 49.99, 5.0, "Improvement required"),
    ("F", 0, 39.99, 0.0, "At risk"),
]


def _num(value: object) -> float:
    if isinstance(value, Decimal):
        return float(value)
    return float(value or 0)


def _grade_for_percentage(db: Session, school_id: int, percentage: float) -> tuple[str, float, str]:
    rules = list(
        db.scalars(
            select(GradingRule)
            .where(
                GradingRule.school_id == school_id,
                GradingRule.min_percentage <= percentage,
                GradingRule.max_percentage >= percentage,
            )
            .order_by(GradingRule.min_percentage.desc())
        ).all()
    )
    if rules:
        rule = rules[0]
        return rule.grade, _num(rule.gpa_value), rule.remarks or ""
    for grade, minimum, maximum, gpa, remarks in DEFAULT_GRADES:
        if minimum <= percentage <= maximum:
            return grade, gpa, remarks
    return "NA", 0.0, ""


def _analytics(subject_marks: list[Mark]) -> dict:
    subjects = []
    strengths = []
    improvements = []
    for mark in subject_marks:
        obtained = _num(mark.marks_obtained)
        maximum = max(_num(mark.max_marks), 1)
        percentage = round((obtained / maximum) * 100, 2)
        item = {
            "subject": mark.subject,
            "marks": obtained,
            "maxMarks": maximum,
            "percentage": percentage,
        }
        subjects.append(item)
        if percentage >= 80:
            strengths.append(mark.subject)
        elif percentage < 50:
            improvements.append(mark.subject)
    return {
        "subjectComparison": subjects,
        "strengths": strengths,
        "improvementAreas": improvements,
        "aiInsight": (
            "Strong performance is consistent across assessed subjects."
            if strengths and not improvements
            else "Targeted revision is recommended for the listed improvement areas."
            if improvements
            else "Performance is balanced; maintain regular practice and attendance."
        ),
    }


def generate_report_cards(
    db: Session,
    exam: Exam,
    *,
    publish: bool = True,
    teacher_remarks: str | None = None,
) -> list[ReportCard]:
    students = list(
        db.scalars(
            select(Student)
            .where(Student.school_id == exam.school_id, Student.section_id == exam.section_id)
            .order_by(Student.roll_no, Student.full_name)
        ).all()
    )
    marks = list(db.scalars(select(Mark).where(Mark.school_id == exam.school_id, Mark.exam_id == exam.id)).all())
    marks_by_student: dict[int, list[Mark]] = defaultdict(list)
    for mark in marks:
        marks_by_student[mark.student_id].append(mark)

    computed: list[tuple[Student, float, float, float, str, float, dict]] = []
    for student in students:
        subject_marks = marks_by_student.get(student.id, [])
        total = round(sum(_num(mark.marks_obtained) for mark in subject_marks), 2)
        maximum = round(sum(max(_num(mark.max_marks), 0) for mark in subject_marks), 2)
        percentage = round((total / maximum) * 100, 2) if maximum else 0.0
        grade, gpa, fallback_remarks = _grade_for_percentage(db, exam.school_id, percentage)
        computed.append((student, total, maximum, percentage, grade, gpa, _analytics(subject_marks) | {"fallbackRemarks": fallback_remarks}))

    ranked = sorted(computed, key=lambda row: (-row[1], row[0].roll_no or row[0].id))
    rank_by_student: dict[int, int] = {}
    last_total: float | None = None
    current_rank = 0
    for index, row in enumerate(ranked, start=1):
        total = row[1]
        if last_total is None or total < last_total:
            current_rank = index
            last_total = total
        rank_by_student[row[0].id] = current_rank

    cards: list[ReportCard] = []
    now = datetime.now(timezone.utc)
    for student, total, maximum, percentage, grade, gpa, analytics in computed:
        existing_cards = list(
            db.scalars(
                select(ReportCard).where(
                    ReportCard.school_id == exam.school_id,
                    ReportCard.student_id == student.id,
                    ReportCard.exam_id != exam.id,
                )
            ).all()
        )
        cgpa_values = [_num(card.gpa) for card in existing_cards] + [gpa]
        cgpa = round(sum(cgpa_values) / len(cgpa_values), 2) if cgpa_values else gpa
        card = db.scalar(
            select(ReportCard).where(
                ReportCard.school_id == exam.school_id,
                ReportCard.exam_id == exam.id,
                ReportCard.student_id == student.id,
            )
        )
        if not card:
            card = ReportCard(school_id=exam.school_id, exam_id=exam.id, student_id=student.id)
            db.add(card)
        card.total_marks = total
        card.max_marks = maximum
        card.percentage = percentage
        card.grade = grade
        card.gpa = gpa
        card.cgpa = cgpa
        card.rank = rank_by_student.get(student.id)
        card.teacher_remarks = teacher_remarks or analytics.get("fallbackRemarks") or "Keep practicing consistently."
        card.attendance_summary = {"attendance": student.attendance or "0%"}
        card.analytics_payload = analytics
        card.published_at = now if publish else None
        card.pdf_path = f"/report-cards/{exam.id}/{student.id}.pdf"
        cards.append(card)
    return cards


def report_card_pdf_bytes(db: Session, card: ReportCard) -> bytes:
    exam = db.get(Exam, card.exam_id)
    student = db.get(Student, card.student_id)
    school = db.get(School, card.school_id)
    subject_lines = []
    marks = db.scalars(
        select(Mark).where(Mark.school_id == card.school_id, Mark.exam_id == card.exam_id, Mark.student_id == card.student_id)
    ).all()
    for mark in marks:
        subject_lines.append(f"{mark.subject}: {_num(mark.marks_obtained):.1f}/{_num(mark.max_marks):.1f}")

    lines = [
        school.name if school else "Institute",
        f"Logo: {school.logo_url if school and school.logo_url else 'Not configured'}",
        f"Report Card: {exam.name if exam else card.exam_id}",
        f"Term: {exam.term if exam else ''}",
        f"Student: {student.full_name if student else card.student_id}",
        f"Admission No: {student.admission_number if student else ''}",
        f"Attendance: {card.attendance_summary.get('attendance', '0%')}",
        *subject_lines,
        f"Total: {_num(card.total_marks):.1f}/{_num(card.max_marks):.1f}",
        f"Percentage: {_num(card.percentage):.2f}%",
        f"Grade: {card.grade}  GPA: {_num(card.gpa):.2f}  CGPA: {_num(card.cgpa):.2f}",
        f"Rank: {card.rank or 'NA'}",
        f"Teacher Remarks: {card.teacher_remarks or ''}",
        f"AI Insight: {card.analytics_payload.get('aiInsight', '')}",
    ]
    safe_lines = [line.replace("\\", "\\\\").replace("(", "[").replace(")", "]")[:100] for line in lines]
    text_ops = ["BT /F1 12 Tf 72 740 Td"]
    for index, line in enumerate(safe_lines):
        if index:
            text_ops.append("0 -18 Td")
        text_ops.append(f"({line}) Tj")
    text_ops.append("ET")
    stream = "\n".join(text_ops)
    pdf = (
        "%PDF-1.4\n"
        "1 0 obj << /Type /Catalog /Pages 2 0 R >> endobj\n"
        "2 0 obj << /Type /Pages /Kids [3 0 R] /Count 1 >> endobj\n"
        "3 0 obj << /Type /Page /Parent 2 0 R /Resources << /Font << /F1 4 0 R >> >> "
        "/MediaBox [0 0 612 792] /Contents 5 0 R >> endobj\n"
        "4 0 obj << /Type /Font /Subtype /Type1 /BaseFont /Helvetica >> endobj\n"
        f"5 0 obj << /Length {len(stream.encode('latin-1', errors='ignore'))} >> stream\n"
        f"{stream}\n"
        "endstream endobj\n"
        "trailer << /Root 1 0 R >>\n%%EOF"
    )
    return pdf.encode("latin-1", errors="ignore")
