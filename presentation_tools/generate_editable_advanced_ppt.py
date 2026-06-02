from __future__ import annotations

import html
import re
import zipfile
from datetime import datetime
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "presentation_output"
ASSETS = OUT / "assets"
DIAGRAMS = ASSETS / "diagrams"
SCREENSHOTS = ASSETS / "screenshots"
REPO_IMAGES = ASSETS / "repo_images"
PPTX_PATH = OUT / "Bubblebytez_Editable_Advanced_Presentation.pptx"
REPORT_TEXT = OUT / "AI_powered_ERP_report_text.txt"

RT = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
PR = "http://schemas.openxmlformats.org/package/2006/relationships"
CT = "http://schemas.openxmlformats.org/package/2006/content-types"

EMU = 914400
SLIDE_W = 13.333333
SLIDE_H = 7.5
PPTX_CX = 12192000
PPTX_CY = 6858000

BG = "F8FAFC"
SURFACE = "FFFFFF"
INK = "0F172A"
MUTED = "64748B"
BORDER = "DCE4F2"
BLUE = "2563EB"
CYAN = "0891B2"
GREEN = "16A34A"
AMBER = "F59E0B"
RED = "DC2626"
VIOLET = "7C3AED"
SLATE = "334155"
SOFT_BLUE = "EFF6FF"
SOFT_GREEN = "F0FDF4"
SOFT_VIOLET = "F5F3FF"
SOFT_AMBER = "FFFBEB"
SOFT_CYAN = "ECFEFF"
SOFT_RED = "FEF2F2"


def esc(value: str) -> str:
    return html.escape(str(value), quote=True)


def emu(value: float) -> int:
    return int(round(value * EMU))


def rels_xml(rels: list[tuple[str, str, str, str | None]]) -> str:
    rows = []
    for rid, typ, target, mode in rels:
        extra = f' TargetMode="{mode}"' if mode else ""
        rows.append(f'<Relationship Id="{rid}" Type="{typ}" Target="{esc(target)}"{extra}/>')
    return (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        + "".join(rows)
        + "</Relationships>"
    )


class Slide:
    def __init__(self, title: str, notes: str = "") -> None:
        self.title = title
        self.notes = notes
        self.parts: list[str] = []
        self.images: list[Path] = []
        self._shape_id = 1

    def next_id(self) -> int:
        self._shape_id += 1
        return self._shape_id

    def add(self, xml: str) -> None:
        self.parts.append(xml)

    def image_rel(self, path: Path) -> str:
        self.images.append(path)
        return f"rId{len(self.images)}"


def solid(color: str) -> str:
    return f'<a:solidFill><a:srgbClr val="{color}"/></a:solidFill>'


def line_xml(color: str = BORDER, width: int = 12700) -> str:
    if not color:
        return "<a:ln><a:noFill/></a:ln>"
    return f'<a:ln w="{width}"><a:solidFill><a:srgbClr val="{color}"/></a:solidFill></a:ln>'


def xfrm(x: float, y: float, w: float, h: float) -> str:
    return f'<a:xfrm><a:off x="{emu(x)}" y="{emu(y)}"/><a:ext cx="{emu(w)}" cy="{emu(h)}"/></a:xfrm>'


def text_body(
    text: str,
    size: int = 18,
    color: str = INK,
    bold: bool = False,
    align: str = "l",
    margin: float = 0.08,
    line_spacing: int = 108,
) -> str:
    paras = []
    for raw in str(text).split("\n"):
        line = raw.strip()
        if not line:
            paras.append("<a:p/>")
            continue
        b_attr = ' b="1"' if bold else ""
        paras.append(
            f'<a:p><a:pPr algn="{align}"><a:lnSpc><a:spcPct val="{line_spacing}000"/></a:lnSpc></a:pPr>'
            f'<a:r><a:rPr lang="en-US" sz="{size * 100}"{b_attr}>'
            f'<a:solidFill><a:srgbClr val="{color}"/></a:solidFill>'
            f'<a:latin typeface="Segoe UI"/></a:rPr><a:t>{esc(line)}</a:t></a:r></a:p>'
        )
    return (
        f'<p:txBody><a:bodyPr wrap="square" lIns="{emu(margin)}" tIns="{emu(margin)}" '
        f'rIns="{emu(margin)}" bIns="{emu(margin)}"/><a:lstStyle/>'
        + "".join(paras)
        + "</p:txBody>"
    )


def shape(
    slide: Slide,
    x: float,
    y: float,
    w: float,
    h: float,
    fill: str = SURFACE,
    outline: str = BORDER,
    preset: str = "roundRect",
    shadow: bool = False,
    name: str = "Shape",
) -> None:
    sid = slide.next_id()
    effects = ""
    if shadow:
        effects = (
            '<a:effectLst><a:outerShdw blurRad="40000" dist="18000" dir="5400000" algn="ctr" rotWithShape="0">'
            '<a:srgbClr val="94A3B8"><a:alpha val="16000"/></a:srgbClr>'
            "</a:outerShdw></a:effectLst>"
        )
    slide.add(
        f"""
        <p:sp>
          <p:nvSpPr><p:cNvPr id="{sid}" name="{esc(name)}"/><p:cNvSpPr/><p:nvPr/></p:nvSpPr>
          <p:spPr>{xfrm(x, y, w, h)}<a:prstGeom prst="{preset}"><a:avLst/></a:prstGeom>{solid(fill)}{line_xml(outline)}{effects}</p:spPr>
          <p:txBody><a:bodyPr/><a:lstStyle/><a:p/></p:txBody>
        </p:sp>
        """
    )


def textbox(
    slide: Slide,
    x: float,
    y: float,
    w: float,
    h: float,
    text: str,
    size: int = 18,
    color: str = INK,
    bold: bool = False,
    align: str = "l",
    margin: float = 0.02,
    name: str = "Text",
) -> None:
    sid = slide.next_id()
    slide.add(
        f"""
        <p:sp>
          <p:nvSpPr><p:cNvPr id="{sid}" name="{esc(name)}"/><p:cNvSpPr txBox="1"/><p:nvPr/></p:nvSpPr>
          <p:spPr>{xfrm(x, y, w, h)}<a:prstGeom prst="rect"><a:avLst/></a:prstGeom><a:noFill/>{line_xml("")}</p:spPr>
          {text_body(text, size=size, color=color, bold=bold, align=align, margin=margin)}
        </p:sp>
        """
    )


def add_image(
    slide: Slide,
    path: Path,
    x: float,
    y: float,
    w: float,
    h: float,
    border: bool = True,
    shadow: bool = True,
) -> None:
    if not path.exists():
        shape(slide, x, y, w, h, fill="F1F5F9", outline=BORDER, shadow=False)
        textbox(slide, x + 0.2, y + h / 2 - 0.15, w - 0.4, 0.3, f"Image missing: {path.name}", 13, MUTED, align="c")
        return
    if shadow:
        shape(slide, x, y, w, h, fill=SURFACE, outline=BORDER if border else "", shadow=True)
    rid = slide.image_rel(path)
    sid = slide.next_id()
    slide.add(
        f"""
        <p:pic>
          <p:nvPicPr><p:cNvPr id="{sid}" name="{esc(path.name)}"/><p:cNvPicPr/><p:nvPr/></p:nvPicPr>
          <p:blipFill><a:blip r:embed="{rid}"/><a:stretch><a:fillRect/></a:stretch></p:blipFill>
          <p:spPr>{xfrm(x, y, w, h)}<a:prstGeom prst="rect"><a:avLst/></a:prstGeom>{line_xml(BORDER if border else "")}</p:spPr>
        </p:pic>
        """
    )


def bullet_text(items: list[str]) -> str:
    return "\n".join(f"• {item}" for item in items)


def base_slide(slide: Slide, title: str, subtitle: str, num: int) -> None:
    shape(slide, 0, 0, SLIDE_W, SLIDE_H, fill=BG, outline="", preset="rect")
    shape(slide, 0, 0, 0.15, SLIDE_H, fill=BLUE, outline="", preset="rect")
    textbox(slide, 0.62, 0.34, 8.7, 0.52, title, size=30, bold=True, color=INK, name="Slide Title")
    if subtitle:
        textbox(slide, 0.64, 0.86, 9.6, 0.32, subtitle, size=11, color=MUTED, name="Slide Subtitle")
    shape(slide, 0.62, 1.18, 12.1, 0.012, fill=BORDER, outline="", preset="rect")
    textbox(slide, 0.65, 7.12, 6.4, 0.22, "Bubblebytez Education System | AI-Powered Educational ERP", size=8, color=MUTED)
    textbox(slide, 12.28, 7.12, 0.5, 0.22, f"{num:02d}", size=8, color=MUTED, align="r")


def card(
    slide: Slide,
    x: float,
    y: float,
    w: float,
    h: float,
    title: str,
    body: str,
    accent: str = BLUE,
    fill: str = SURFACE,
) -> None:
    shape(slide, x, y, w, h, fill=fill, outline=BORDER, shadow=True)
    shape(slide, x + 0.18, y + 0.2, 0.34, 0.34, fill=accent, outline="", preset="roundRect")
    textbox(slide, x + 0.62, y + 0.17, w - 0.78, 0.35, title, size=15, bold=True, color=INK, name=f"{title} Card Title")
    textbox(slide, x + 0.24, y + 0.65, w - 0.48, h - 0.82, body, size=10, color=MUTED, name=f"{title} Card Body")


def stat_card(slide: Slide, x: float, y: float, label: str, value: str, color: str) -> None:
    shape(slide, x, y, 1.55, 0.88, fill=SURFACE, outline=BORDER, shadow=True)
    textbox(slide, x + 0.15, y + 0.11, 1.25, 0.32, value, size=20, bold=True, color=color)
    textbox(slide, x + 0.15, y + 0.52, 1.25, 0.2, label, size=8, color=MUTED)


def title_slide(num: int) -> Slide:
    slide = Slide("Title Slide", "Opening slide for project presentation.")
    shape(slide, 0, 0, SLIDE_W, SLIDE_H, fill="EFF6FF", outline="", preset="rect")
    shape(slide, 0, 0, 4.7, SLIDE_H, fill=BLUE, outline="", preset="rect")
    shape(slide, 0.7, 5.65, 1.75, 1.75, fill="93C5FD", outline="", preset="ellipse")
    shape(slide, 1.7, 5.25, 1.45, 1.45, fill="67E8F9", outline="", preset="ellipse")
    shape(slide, 2.65, 5.75, 1.2, 1.2, fill="BBF7D0", outline="", preset="ellipse")
    textbox(slide, 0.78, 0.82, 3.2, 0.42, "Bubblebytez", size=22, bold=True, color="FFFFFF")
    textbox(slide, 0.78, 1.24, 3.45, 0.42, "Education System", size=22, bold=True, color="FFFFFF")
    textbox(slide, 0.78, 2.18, 3.35, 1.1, "AI-Powered ERP\nfor Educational Institutes", size=20, bold=True, color="DBEAFE")
    textbox(slide, 5.35, 1.28, 6.9, 0.32, "FINAL PROJECT PRESENTATION", size=11, bold=True, color=BLUE)
    textbox(slide, 5.32, 1.82, 7.0, 1.25, "AI-Powered ERP for\nEducational Institutes", size=36, bold=True, color=INK)
    textbox(
        slide,
        5.36,
        3.35,
        6.3,
        0.65,
        "Full-stack web, mobile, backend, database, and AI solution for multi-tenant school and institute management.",
        size=16,
        color=SLATE,
    )
    stat_card(slide, 5.35, 5.18, "Frontend", "React", BLUE)
    stat_card(slide, 7.12, 5.18, "Mobile", "Flutter", CYAN)
    stat_card(slide, 8.89, 5.18, "Backend", "FastAPI", GREEN)
    stat_card(slide, 10.66, 5.18, "Database", "PostgreSQL", VIOLET)
    textbox(slide, 5.38, 6.78, 5.8, 0.28, "Reference report: AI_powered_ERP.pdf.pdf | Repository-backed editable deck", size=9, color=MUTED)
    textbox(slide, 12.28, 7.12, 0.5, 0.22, f"{num:02d}", size=8, color=MUTED, align="r")
    return slide


def content_slide(num: int, title: str, subtitle: str, bullets: list[str], side_cards: list[tuple[str, str, str]] | None = None) -> Slide:
    slide = Slide(title, bullet_text(bullets))
    base_slide(slide, title, subtitle, num)
    shape(slide, 0.82, 1.72, 7.0, 4.85, fill=SURFACE, outline=BORDER, shadow=True)
    textbox(slide, 1.15, 2.02, 6.25, 4.1, bullet_text(bullets), size=17, color=INK)
    if side_cards:
        y = 1.72
        for ctitle, body, color in side_cards:
            card(slide, 8.28, y, 3.95, 1.42, ctitle, body, color)
            y += 1.58
    return slide


def cards_slide(num: int, title: str, subtitle: str, cards: list[tuple[str, str, str]]) -> Slide:
    slide = Slide(title, "\n".join(f"{t}: {b}" for t, b, _ in cards))
    base_slide(slide, title, subtitle, num)
    for idx, item in enumerate(cards):
        x = 0.82 + (idx % 3) * 4.08
        y = 1.65 + (idx // 3) * 2.12
        card(slide, x, y, 3.68, 1.72, item[0], item[1], item[2])
    return slide


def diagram_slide(
    num: int,
    title: str,
    subtitle: str,
    image: Path,
    callouts: list[tuple[str, str, str]],
    large: bool = True,
) -> Slide:
    slide = Slide(title, "\n".join(f"{a}: {b}" for a, b, _ in callouts))
    base_slide(slide, title, subtitle, num)
    if large:
        add_image(slide, image, 0.8, 1.55, 11.75, 4.65)
        for idx, (ctitle, body, color) in enumerate(callouts[:3]):
            card(slide, 0.86 + idx * 4.04, 6.34, 3.65, 0.62, ctitle, body, color)
    else:
        add_image(slide, image, 0.82, 1.62, 7.3, 5.1)
        y = 1.68
        for ctitle, body, color in callouts:
            card(slide, 8.45, y, 3.85, 1.2, ctitle, body, color)
            y += 1.35
    return slide


def split_image_slide(
    num: int,
    title: str,
    subtitle: str,
    image: Path,
    bullets: list[str],
    image_left: bool = True,
) -> Slide:
    slide = Slide(title, bullet_text(bullets))
    base_slide(slide, title, subtitle, num)
    if image_left:
        add_image(slide, image, 0.82, 1.62, 6.4, 5.0)
        shape(slide, 7.62, 1.62, 4.95, 5.0, fill=SURFACE, outline=BORDER, shadow=True)
        textbox(slide, 7.95, 1.95, 4.25, 4.15, bullet_text(bullets), size=14, color=INK)
    else:
        shape(slide, 0.82, 1.62, 5.45, 5.0, fill=SURFACE, outline=BORDER, shadow=True)
        textbox(slide, 1.15, 1.95, 4.75, 4.15, bullet_text(bullets), size=14, color=INK)
        add_image(slide, image, 6.65, 1.62, 5.9, 5.0)
    return slide


def image_grid_slide(num: int, title: str, subtitle: str, images: list[tuple[str, Path]], bullets: list[str]) -> Slide:
    slide = Slide(title, bullet_text(bullets))
    base_slide(slide, title, subtitle, num)
    positions = [(0.82, 1.58), (4.78, 1.58), (8.74, 1.58)]
    for (label, path), (x, y) in zip(images[:3], positions):
        shape(slide, x, y, 3.45, 2.42, fill=SURFACE, outline=BORDER, shadow=True)
        textbox(slide, x + 0.18, y + 0.13, 3.05, 0.24, label, size=10, bold=True, color=INK)
        add_image(slide, path, x + 0.18, y + 0.42, 3.08, 1.85, border=False, shadow=False)
    shape(slide, 0.82, 4.38, 11.87, 1.9, fill=SURFACE, outline=BORDER, shadow=True)
    textbox(slide, 1.15, 4.7, 11.0, 1.2, bullet_text(bullets), size=15, color=INK)
    return slide


def report_summary() -> str:
    if not REPORT_TEXT.exists():
        return "Provided report PDF: AI_powered_ERP.pdf.pdf"
    text = REPORT_TEXT.read_text(encoding="utf-8", errors="ignore")
    author = re.search(r"\bby\s+(.+)", text)
    date = re.search(r"Submission date:\s*(.+)", text)
    words = re.search(r"Word count:\s*(\d+)", text)
    parts = ["Provided PDF report: AI_powered_ERP.pdf.pdf"]
    if author:
        parts.append(f"author/source: {author.group(1).strip()}")
    if date:
        parts.append(f"submission: {date.group(1).strip()}")
    if words:
        parts.append(f"word count: {words.group(1)}")
    return "; ".join(parts)


def make_slides() -> list[Slide]:
    diagram = lambda name: DIAGRAMS / name
    shot = lambda name: SCREENSHOTS / name
    repo_img = lambda name: (REPO_IMAGES / name if (REPO_IMAGES / name).exists() else ROOT / name)

    slides: list[Slide] = [title_slide(1)]
    slides.append(content_slide(2, "Introduction", "A multi-tenant ERP platform for schools and institutes.", [
        "Centralizes academics, finance, staff, transport, library, portals, analytics, and AI assistance.",
        "Supports both web dashboard and Flutter mobile access.",
        "Designed around role-based workflows for administrators, teachers, students, parents, and operations staff.",
        "Uses a service-oriented architecture with backend APIs, database persistence, AI service, and realtime events.",
    ], [("ERP Scope", "Academic + administrative + operational workflows", BLUE), ("Users", "Super admin, institute roles, students, parents", GREEN), ("AI Layer", "Predictions, assistant, NLP, route optimization", VIOLET)]))
    slides.append(content_slide(3, "Problem Statement", "Operational pain points addressed by the project.", [
        "Manual records cause repeated data entry and inconsistent information.",
        "Fragmented tools delay decisions for management, teachers, parents, and students.",
        "Fee status, attendance, marks, homework, and report-card updates are often not visible in real time.",
        "Admins need centralized dashboards for academics, finance, staff, transport, and library operations.",
    ], [("Data Duplication", "Manual registers and spreadsheets repeat the same records.", RED), ("Slow Visibility", "Delayed updates reduce parent and admin awareness.", AMBER), ("Privacy Risk", "Unclear access boundaries can expose sensitive institute data.", VIOLET)]))
    slides.append(content_slide(4, "Literature Survey", "Background study from LMS, SIS, ERP, and AI-in-education systems.", [
        "Learning Management Systems focus mainly on course delivery, assignments, and learning content.",
        "Student Information Systems manage student records, admissions, attendance, and academic history.",
        "ERP systems integrate departments such as academics, accounts, HR, library, transport, and reporting.",
        "AI in education supports prediction, recommendation, early intervention, and decision support.",
        "The provided report PDF was used as a reference document alongside repository documentation.",
    ], [("LMS", "Learning and course management", BLUE), ("SIS", "Student data and academic records", CYAN), ("AI", "Prediction and assistance for better decisions", GREEN)]))
    slides.append(content_slide(5, "Gap Analysis", "Why a unified AI-powered ERP is needed.", [
        "Many systems solve only one part of school operations instead of the full institute workflow.",
        "Unified web and mobile access is not always available for all roles.",
        "Tenant-safe privacy boundaries are essential for multi-institute platforms.",
        "Realtime analytics, finance automation, and AI-driven support are rarely combined in one academic ERP.",
    ], [("Unified Access", "One backend for web and mobile clients", BLUE), ("Tenant Safety", "school_id isolation and role checks", VIOLET), ("Realtime + AI", "Analytics, assistant, predictions, and alerts", GREEN)]))
    slides.append(cards_slide(6, "Objectives", "Functional and technical targets for the project.", [
        ("Centralized ERP", "Manage institutes, users, classes, sections, students, staff, courses, and enrollments.", BLUE),
        ("Academic Automation", "Attendance, timetable, exams, marks entry, grading, report cards, and PDF outputs.", GREEN),
        ("Finance Operations", "Fees, payments, receipts, invoices, payroll, expenses, assets, and dashboards.", AMBER),
        ("Role Portals", "Dedicated workflows for admin, teacher, student, parent, HR, accountant, librarian, and transport roles.", VIOLET),
        ("AI/ML Support", "Prediction, recommendation, NLP assistant, student risk analysis, and transport optimization.", RED),
        ("Deployment Ready", "Docker Compose, Dockerfiles, Kubernetes descriptors, env config, and CI/CD scaffold.", CYAN),
    ]))
    slides.append(content_slide(7, "Scope Of Project", "Users, platforms, and services covered by the implementation.", [
        "Roles: super admin, institute admin, principal/management, teacher, student, parent, accountant, HR, librarian, and transport manager.",
        "Platforms: React Vite web dashboard and Flutter mobile application.",
        "Backend: FastAPI REST APIs, WebSocket realtime stream, validation, logging, and authentication.",
        "Data and AI: PostgreSQL schema, migrations, seed data, AI service, NLP resolver, and ML model registry.",
    ], [("Web", "Admin dashboards and role-based screens", BLUE), ("Mobile", "Portal and operational access", CYAN), ("API", "Shared backend contract for all clients", GREEN)]))
    slides.append(content_slide(8, "Methodology", "Development process followed for the system.", [
        "Requirement analysis based on institute workflows and user roles.",
        "Modular backend design with FastAPI routers for each ERP domain.",
        "API-first implementation so React and Flutter share the same business logic.",
        "PostgreSQL schema design with SQLAlchemy models and SQL migration files.",
        "AI service integration, UI implementation, testing, Dockerization, and deployment preparation.",
    ], [("Design", "Architecture, use cases, database, and UML model", VIOLET), ("Build", "Backend, frontend, mobile, and AI modules", BLUE), ("Validate", "Screenshots, tests, health checks, and demo seed data", GREEN)]))
    slides.append(diagram_slide(9, "System Architecture", "Client applications, backend, database, realtime engine, and AI service.", diagram("system_architecture.png"), [
        ("Clients", "React Vite web app and Flutter mobile app", BLUE),
        ("Backend", "FastAPI APIs, RBAC, modules, WebSocket events", GREEN),
        ("Data + AI", "PostgreSQL persistence and AI prediction service", VIOLET),
    ]))
    slides.append(diagram_slide(10, "Use Case Diagram", "Role-based interactions inside the ERP system boundary.", diagram("use_case_diagram.png"), [
        ("Actors", "Admin, teacher, student, parent, staff, operations", BLUE),
        ("Use Cases", "Academics, finance, portal, analytics, AI, transport", GREEN),
        ("Access Control", "JWT, RBAC, and tenant-specific permissions", VIOLET),
    ]))
    slides.append(diagram_slide(11, "Database Schema", "Entity-relationship view of the core PostgreSQL schema.", diagram("database_er_overview.png"), [
        ("Tenant Core", "schools, users, classes, sections, students", BLUE),
        ("Operations", "fees, payments, attendance, exams, marks, staff", GREEN),
        ("Analytics", "events, predictions, transport, library records", AMBER),
    ]))
    slides.append(diagram_slide(12, "UML Class Diagram", "Simplified object model from SQLAlchemy runtime entities.", diagram("uml_class_diagram.png"), [
        ("Core Classes", "School, User, SchoolClass, Section, Student", BLUE),
        ("Finance", "StudentFee and PaymentTransaction", GREEN),
        ("AI/Analytics", "AiPrediction, AnalyticsEvent, OptimizedRoute", VIOLET),
    ]))
    slides.append(diagram_slide(13, "Backend Implementation", "FastAPI module architecture and request handling.", diagram("api_request_flow.png"), [
        ("FastAPI", "Modular routers for each ERP domain", BLUE),
        ("ORM", "SQLAlchemy sessions and Pydantic validation", GREEN),
        ("Realtime", "REST APIs plus WebSocket event stream", CYAN),
        ("Security", "JWT auth, refresh tokens, RBAC, tenant checks", VIOLET),
    ], large=False))
    slides.append(split_image_slide(14, "Frontend And Mobile App", "Role-based dashboard experience across web and mobile.", shot("admin_dashboard.png"), [
        "React 18, Vite, TypeScript, Tailwind CSS, shadcn/Radix UI, Recharts, Zustand, and TanStack Query.",
        "Protected routes map users to role-specific dashboards and workflows.",
        "Flutter mobile app uses go_router, Provider, HTTP client, and secure storage.",
        "Both clients consume the same FastAPI backend APIs.",
    ]))
    slides.append(split_image_slide(15, "AI/ML Features", "Prediction, assistant, NLP, and optimization capabilities.", diagram("ai_data_pipeline.png"), [
        "Student performance prediction with RandomForestClassifier when dependencies are available.",
        "Attendance prediction with LogisticRegression and an LSTM-ready sequence contract.",
        "Fee default prediction, student risk detection, and IsolationForest anomaly analysis.",
        "Role-aware AI assistant, NLP query resolver, and K-Means transport route optimization.",
    ], image_left=False))
    slides.append(diagram_slide(16, "Security And Privacy", "Authentication, authorization, and multi-tenant privacy boundary.", diagram("auth_security_flow.png"), [
        ("JWT Auth", "Access tokens and refresh token workflow", BLUE),
        ("RBAC", "Role-based route and permission checks", GREEN),
        ("Tenant Isolation", "school_id scoping prevents cross-school access", VIOLET),
        ("Payment Safety", "HMAC verification and rate limiting", AMBER),
    ], large=False))
    slides.append(cards_slide(17, "Core Modules", "Functional modules implemented in the ERP.", [
        ("Academics", "Classes, sections, subjects, timetable, homework, exams, marks, report cards.", BLUE),
        ("Finance", "Fees, payments, invoices, receipts, payroll, expenses, scholarships, and assets.", AMBER),
        ("People", "Students, teachers, staff profiles, attendance, leave, tasks, and role portals.", GREEN),
        ("Operations", "Library inventory, issue/return, transport routes, student locations, route optimization.", CYAN),
        ("Analytics", "Platform dashboards, institute operations analytics, realtime event history.", VIOLET),
        ("AI", "Assistant, NLP, recommendation, prediction, risk scoring, and transport optimization.", RED),
    ]))
    slides.append(content_slide(18, "Testing And Validation", "Validation surface detected in the repository.", [
        "Vitest with jsdom is configured for React frontend tests.",
        "Pydantic schemas validate request and response payloads in the backend.",
        "Docker Compose health checks verify Postgres, backend, AI service, seed job, and frontend startup.",
        "Generated screenshots validate dashboard, login, finance, transport, teacher, analytics, and mobile portal screens.",
        "API and role-flow validation are supported through modular endpoints and RBAC dependencies.",
    ], [("Frontend", "Vitest + jsdom test harness", BLUE), ("Backend", "Pydantic, JWT dependencies, role guards", GREEN), ("Deployment", "Docker health checks and generated screenshots", CYAN)]))
    slides.append(image_grid_slide(19, "Discussion", "Implemented outputs and technical discussion.", [
        ("Analytics Dashboard", shot("analytics_dashboard.png")),
        ("Finance Dashboard", shot("finance_dashboard.png")),
        ("Transport Optimization", shot("transport_optimization.png")),
    ], [
        "The project combines ERP breadth with a modern multi-service architecture.",
        "Large seeded demo data supports institute-scale demonstration and analytics.",
        "Realtime events and AI predictions improve visibility, automation, and decision-making.",
    ]))
    slides.append(cards_slide(20, "Milestones Achieved", "Completed project milestones and implementation evidence.", [
        ("Backend Completed", "FastAPI modules, auth, validation, API routes, realtime stream, and AI integration.", BLUE),
        ("Web Dashboard Built", "React Vite admin, analytics, finance, teacher, transport, and login screens.", GREEN),
        ("Flutter App Integrated", "Mobile routes, API client, auth provider, and portal workflows.", CYAN),
        ("Database Ready", "PostgreSQL schema, SQLAlchemy models, migrations, and large seed data.", VIOLET),
        ("AI Service Added", "Prediction registry, NLP, assistant, recommendations, and transport optimizer.", RED),
        ("Deployment Prepared", "Docker Compose, Dockerfiles, Kubernetes manifests, and environment configuration.", AMBER),
    ]))
    slides.append(content_slide(21, "Conclusion", "A complete ERP foundation for educational institutes.", [
        "Bubblebytez Education System implements a full-stack educational ERP with web, mobile, backend, database, AI, and deployment layers.",
        "It centralizes academic, administrative, finance, staff, transport, library, dashboard, and analytics workflows.",
        "Security is addressed through JWT, RBAC, tenant isolation, role-specific privacy boundaries, and rate limiting.",
        "AI/ML features add decision support through predictions, recommendations, NLP, assistant replies, and route optimization.",
    ], [("Business Value", "One platform for institute operations", BLUE), ("Technical Value", "Modern full-stack architecture", GREEN), ("Presentation Value", "Diagrams, screenshots, and deployable demo", VIOLET)]))
    slides.append(cards_slide(22, "Future Work", "Practical extensions for production and research.", [
        ("Real Payments", "Integrate production Razorpay/Stripe keys, settlements, reconciliation, and audit reports.", AMBER),
        ("IoT Attendance", "Add biometric, RFID, QR, and bus GPS feeds for live tracking.", CYAN),
        ("Offline Mobile Mode", "Cache attendance, homework, fee, and portal data for low-connectivity environments.", BLUE),
        ("Notification Channels", "Push, SMS, email, and WhatsApp templates with escalation workflows.", GREEN),
        ("Advanced Analytics", "Model drift tracking, principal scorecards, alerting, and predictive timetable optimization.", VIOLET),
        ("Hardening", "More API tests, migration tests, monitoring, backup strategy, and secrets management.", RED),
    ]))
    slides.append(content_slide(23, "References", "Primary sources used to build the presentation.", [
        report_summary(),
        "Repository docs: README.md, docs/architecture.md, docs/api.md, docs/enterprise_erp_upgrade.md.",
        "Backend source: backend/main-backend/app/main.py, app/models/education.py, app/core/security.py, app/api/deps.py, app/modules/*/router.py.",
        "AI source: ai-services/app.py and ai-services/services/*.py including prediction_service.py.",
        "Frontend/mobile source: app/package.json, app/vitest.config.ts, React app routes, Flutter pubspec.yaml, router, and API client.",
        "Database/deployment source: database/migrations/*.sql, database/seed/*.sql, docker-compose.yml, infrastructure/docker, infrastructure/kubernetes.",
        "Technology references: FastAPI, React, Flutter, PostgreSQL, Docker, scikit-learn, spaCy, SQLAlchemy documentation.",
    ], [("Editable PPTX", "All headings, bullets, cards, and shapes can be edited in PowerPoint.", BLUE), ("Diagrams", "Architecture, use case, ER, UML, API, AI, auth, and screenshots are inserted as visuals.", GREEN), ("Report", "The provided PDF was parsed and included as a reference artifact.", VIOLET)]))
    return slides


def notes_xml(notes_text: str) -> str:
    paragraphs = []
    for line in notes_text.splitlines():
        if not line:
            paragraphs.append("<a:p/>")
        else:
            paragraphs.append(f'<a:p><a:r><a:rPr lang="en-US" sz="1200"/><a:t>{esc(line)}</a:t></a:r></a:p>')
    return f'''<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<p:notes xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships" xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main">
  <p:cSld><p:spTree>
    <p:nvGrpSpPr><p:cNvPr id="1" name=""/><p:cNvGrpSpPr/><p:nvPr/></p:nvGrpSpPr>
    <p:grpSpPr><a:xfrm><a:off x="0" y="0"/><a:ext cx="0" cy="0"/><a:chOff x="0" y="0"/><a:chExt cx="0" cy="0"/></a:xfrm></p:grpSpPr>
    <p:sp>
      <p:nvSpPr><p:cNvPr id="2" name="Notes Placeholder"/><p:cNvSpPr/><p:nvPr><p:ph type="body" idx="1"/></p:nvPr></p:nvSpPr>
      <p:spPr><a:xfrm><a:off x="685800" y="685800"/><a:ext cx="5486400" cy="7772400"/></a:xfrm><a:prstGeom prst="rect"><a:avLst/></a:prstGeom></p:spPr>
      <p:txBody><a:bodyPr wrap="square"/><a:lstStyle/>{"".join(paragraphs)}</p:txBody>
    </p:sp>
  </p:spTree></p:cSld>
  <p:clrMapOvr><a:masterClrMapping/></p:clrMapOvr>
</p:notes>'''


def slide_xml(slide: Slide) -> str:
    return f'''<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<p:sld xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships" xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main">
  <p:cSld>
    <p:spTree>
      <p:nvGrpSpPr><p:cNvPr id="1" name=""/><p:cNvGrpSpPr/><p:nvPr/></p:nvGrpSpPr>
      <p:grpSpPr><a:xfrm><a:off x="0" y="0"/><a:ext cx="0" cy="0"/><a:chOff x="0" y="0"/><a:chExt cx="0" cy="0"/></a:xfrm></p:grpSpPr>
      {"".join(slide.parts)}
    </p:spTree>
  </p:cSld>
  <p:clrMapOvr><a:masterClrMapping/></p:clrMapOvr>
</p:sld>'''


def write_pptx(slides: list[Slide]) -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    now = datetime.utcnow().strftime("%Y-%m-%dT%H:%M:%SZ")
    slide_overrides = "".join(
        f'<Override PartName="/ppt/slides/slide{i}.xml" ContentType="application/vnd.openxmlformats-officedocument.presentationml.slide+xml"/>'
        f'<Override PartName="/ppt/notesSlides/notesSlide{i}.xml" ContentType="application/vnd.openxmlformats-officedocument.presentationml.notesSlide+xml"/>'
        for i in range(1, len(slides) + 1)
    )
    content_types = f'''<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Types xmlns="{CT}">
  <Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>
  <Default Extension="xml" ContentType="application/xml"/>
  <Default Extension="png" ContentType="image/png"/>
  <Override PartName="/docProps/core.xml" ContentType="application/vnd.openxmlformats-package.core-properties+xml"/>
  <Override PartName="/docProps/app.xml" ContentType="application/vnd.openxmlformats-officedocument.extended-properties+xml"/>
  <Override PartName="/ppt/presentation.xml" ContentType="application/vnd.openxmlformats-officedocument.presentationml.presentation.main+xml"/>
  <Override PartName="/ppt/slideMasters/slideMaster1.xml" ContentType="application/vnd.openxmlformats-officedocument.presentationml.slideMaster+xml"/>
  <Override PartName="/ppt/slideLayouts/slideLayout1.xml" ContentType="application/vnd.openxmlformats-officedocument.presentationml.slideLayout+xml"/>
  <Override PartName="/ppt/notesMasters/notesMaster1.xml" ContentType="application/vnd.openxmlformats-officedocument.presentationml.notesMaster+xml"/>
  <Override PartName="/ppt/theme/theme1.xml" ContentType="application/vnd.openxmlformats-officedocument.theme+xml"/>
  {slide_overrides}
</Types>'''
    slide_ids = "".join(f'<p:sldId id="{255 + i}" r:id="rId{i + 2}"/>' for i in range(1, len(slides) + 1))
    presentation = f'''<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<p:presentation xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships" xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main">
  <p:sldMasterIdLst><p:sldMasterId id="2147483648" r:id="rId1"/></p:sldMasterIdLst>
  <p:notesMasterIdLst><p:notesMasterId r:id="rId2"/></p:notesMasterIdLst>
  <p:sldIdLst>{slide_ids}</p:sldIdLst>
  <p:sldSz cx="{PPTX_CX}" cy="{PPTX_CY}" type="wide"/>
  <p:notesSz cx="6858000" cy="9144000"/>
  <p:defaultTextStyle><a:defPPr><a:defRPr lang="en-US"/></a:defPPr></p:defaultTextStyle>
</p:presentation>'''
    pres_rels = [
        ("rId1", f"{RT}/slideMaster", "slideMasters/slideMaster1.xml", None),
        ("rId2", f"{RT}/notesMaster", "notesMasters/notesMaster1.xml", None),
    ]
    for i in range(1, len(slides) + 1):
        pres_rels.append((f"rId{i + 2}", f"{RT}/slide", f"slides/slide{i}.xml", None))
    slide_master = '''<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<p:sldMaster xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships" xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main">
  <p:cSld><p:spTree><p:nvGrpSpPr><p:cNvPr id="1" name=""/><p:cNvGrpSpPr/><p:nvPr/></p:nvGrpSpPr><p:grpSpPr><a:xfrm><a:off x="0" y="0"/><a:ext cx="0" cy="0"/><a:chOff x="0" y="0"/><a:chExt cx="0" cy="0"/></a:xfrm></p:grpSpPr></p:spTree></p:cSld>
  <p:clrMap bg1="lt1" tx1="dk1" bg2="lt2" tx2="dk2" accent1="accent1" accent2="accent2" accent3="accent3" accent4="accent4" accent5="accent5" accent6="accent6" hlink="hlink" folHlink="folHlink"/>
  <p:sldLayoutIdLst><p:sldLayoutId id="2147483649" r:id="rId1"/></p:sldLayoutIdLst>
  <p:txStyles><p:titleStyle/><p:bodyStyle/><p:otherStyle/></p:txStyles>
</p:sldMaster>'''
    slide_layout = '''<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<p:sldLayout xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships" xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main" type="blank" preserve="1">
  <p:cSld name="Blank"><p:spTree><p:nvGrpSpPr><p:cNvPr id="1" name=""/><p:cNvGrpSpPr/><p:nvPr/></p:nvGrpSpPr><p:grpSpPr><a:xfrm><a:off x="0" y="0"/><a:ext cx="0" cy="0"/><a:chOff x="0" y="0"/><a:chExt cx="0" cy="0"/></a:xfrm></p:grpSpPr></p:spTree></p:cSld>
  <p:clrMapOvr><a:masterClrMapping/></p:clrMapOvr>
</p:sldLayout>'''
    theme = '''<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<a:theme xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" name="Bubblebytez Editable Theme">
  <a:themeElements>
    <a:clrScheme name="Bubblebytez"><a:dk1><a:srgbClr val="0F172A"/></a:dk1><a:lt1><a:srgbClr val="FFFFFF"/></a:lt1><a:dk2><a:srgbClr val="334155"/></a:dk2><a:lt2><a:srgbClr val="F8FAFC"/></a:lt2><a:accent1><a:srgbClr val="2563EB"/></a:accent1><a:accent2><a:srgbClr val="16A34A"/></a:accent2><a:accent3><a:srgbClr val="F59E0B"/></a:accent3><a:accent4><a:srgbClr val="0891B2"/></a:accent4><a:accent5><a:srgbClr val="7C3AED"/></a:accent5><a:accent6><a:srgbClr val="DC2626"/></a:accent6><a:hlink><a:srgbClr val="2563EB"/></a:hlink><a:folHlink><a:srgbClr val="7C3AED"/></a:folHlink></a:clrScheme>
    <a:fontScheme name="Segoe UI"><a:majorFont><a:latin typeface="Segoe UI"/></a:majorFont><a:minorFont><a:latin typeface="Segoe UI"/></a:minorFont></a:fontScheme>
    <a:fmtScheme name="Bubblebytez"><a:fillStyleLst><a:solidFill><a:schemeClr val="phClr"/></a:solidFill></a:fillStyleLst><a:lnStyleLst><a:ln w="9525"><a:solidFill><a:schemeClr val="phClr"/></a:solidFill></a:ln></a:lnStyleLst><a:effectStyleLst><a:effectStyle><a:effectLst/></a:effectStyle></a:effectStyleLst><a:bgFillStyleLst><a:solidFill><a:schemeClr val="phClr"/></a:solidFill></a:bgFillStyleLst></a:fmtScheme>
  </a:themeElements>
</a:theme>'''
    notes_master = '''<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<p:notesMaster xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships" xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main">
  <p:cSld><p:spTree><p:nvGrpSpPr><p:cNvPr id="1" name=""/><p:cNvGrpSpPr/><p:nvPr/></p:nvGrpSpPr><p:grpSpPr><a:xfrm><a:off x="0" y="0"/><a:ext cx="0" cy="0"/><a:chOff x="0" y="0"/><a:chExt cx="0" cy="0"/></a:xfrm></p:grpSpPr></p:spTree></p:cSld>
  <p:clrMap bg1="lt1" tx1="dk1" bg2="lt2" tx2="dk2" accent1="accent1" accent2="accent2" accent3="accent3" accent4="accent4" accent5="accent5" accent6="accent6" hlink="hlink" folHlink="folHlink"/>
  <p:notesStyle/>
</p:notesMaster>'''
    core = f'''<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<cp:coreProperties xmlns:cp="http://schemas.openxmlformats.org/package/2006/metadata/core-properties" xmlns:dc="http://purl.org/dc/elements/1.1/" xmlns:dcterms="http://purl.org/dc/terms/" xmlns:dcmitype="http://purl.org/dc/dcmitype/" xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance">
  <dc:title>Bubblebytez Editable Advanced Presentation</dc:title>
  <dc:creator>Codex</dc:creator>
  <cp:lastModifiedBy>Codex</cp:lastModifiedBy>
  <dcterms:created xsi:type="dcterms:W3CDTF">{now}</dcterms:created>
  <dcterms:modified xsi:type="dcterms:W3CDTF">{now}</dcterms:modified>
</cp:coreProperties>'''
    app = f'''<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Properties xmlns="http://schemas.openxmlformats.org/officeDocument/2006/extended-properties" xmlns:vt="http://schemas.openxmlformats.org/officeDocument/2006/docPropsVTypes"><Application>Codex</Application><PresentationFormat>On-screen Show (16:9)</PresentationFormat><Slides>{len(slides)}</Slides><Notes>{len(slides)}</Notes></Properties>'''
    with zipfile.ZipFile(PPTX_PATH, "w", zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("[Content_Types].xml", content_types)
        zf.writestr("_rels/.rels", rels_xml([
            ("rId1", f"{RT}/officeDocument", "ppt/presentation.xml", None),
            ("rId2", f"{PR}/metadata/core-properties", "docProps/core.xml", None),
            ("rId3", f"{RT}/extended-properties", "docProps/app.xml", None),
        ]))
        zf.writestr("docProps/core.xml", core)
        zf.writestr("docProps/app.xml", app)
        zf.writestr("ppt/presentation.xml", presentation)
        zf.writestr("ppt/_rels/presentation.xml.rels", rels_xml(pres_rels))
        zf.writestr("ppt/slideMasters/slideMaster1.xml", slide_master)
        zf.writestr("ppt/slideMasters/_rels/slideMaster1.xml.rels", rels_xml([
            ("rId1", f"{RT}/slideLayout", "../slideLayouts/slideLayout1.xml", None),
            ("rId2", f"{RT}/theme", "../theme/theme1.xml", None),
        ]))
        zf.writestr("ppt/slideLayouts/slideLayout1.xml", slide_layout)
        zf.writestr("ppt/slideLayouts/_rels/slideLayout1.xml.rels", rels_xml([
            ("rId1", f"{RT}/slideMaster", "../slideMasters/slideMaster1.xml", None),
        ]))
        zf.writestr("ppt/theme/theme1.xml", theme)
        zf.writestr("ppt/notesMasters/notesMaster1.xml", notes_master)
        zf.writestr("ppt/notesMasters/_rels/notesMaster1.xml.rels", rels_xml([
            ("rId1", f"{RT}/theme", "../theme/theme1.xml", None),
        ]))
        media_counter = 1
        for idx, slide in enumerate(slides, start=1):
            zf.writestr(f"ppt/slides/slide{idx}.xml", slide_xml(slide))
            slide_rels: list[tuple[str, str, str, str | None]] = []
            for image_index, image in enumerate(slide.images, start=1):
                media_name = f"image{media_counter}.png"
                media_counter += 1
                zf.write(image, f"ppt/media/{media_name}")
                slide_rels.append((f"rId{image_index}", f"{RT}/image", f"../media/{media_name}", None))
            notes_rid = f"rId{len(slide.images) + 1}"
            slide_rels.append((notes_rid, f"{RT}/notesSlide", f"../notesSlides/notesSlide{idx}.xml", None))
            slide_rels.append((f"rId{len(slide.images) + 2}", f"{RT}/slideLayout", "../slideLayouts/slideLayout1.xml", None))
            zf.writestr(f"ppt/slides/_rels/slide{idx}.xml.rels", rels_xml(slide_rels))
            zf.writestr(f"ppt/notesSlides/notesSlide{idx}.xml", notes_xml(slide.notes))
            zf.writestr(f"ppt/notesSlides/_rels/notesSlide{idx}.xml.rels", rels_xml([
                ("rId1", f"{RT}/slide", f"../slides/slide{idx}.xml", None),
                ("rId2", f"{RT}/notesMaster", "../notesMasters/notesMaster1.xml", None),
            ]))


def main() -> None:
    slides = make_slides()
    write_pptx(slides)
    print(f"Created {PPTX_PATH}")
    print(f"Slides: {len(slides)}")


if __name__ == "__main__":
    main()
