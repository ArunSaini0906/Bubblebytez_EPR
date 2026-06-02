from __future__ import annotations

import html
import json
import math
import os
import re
import shutil
import zipfile
from collections import Counter, defaultdict
from datetime import datetime
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont, ImageFilter


ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "presentation_output"
ASSETS = OUT / "assets"
DIAGRAMS = ASSETS / "diagrams"
REPO_IMAGES = ASSETS / "repo_images"
SCREENSHOTS = ASSETS / "screenshots"
SLIDE_IMAGES = ASSETS / "slides"

PPTX_PATH = OUT / "Education_ERP_Project_Presentation.pptx"
HTML_PATH = OUT / "presentation_preview.html"
ANALYSIS_PATH = OUT / "project_repository_analysis.json"

SLIDE_W = 1600
SLIDE_H = 900
PPTX_CX = 12192000
PPTX_CY = 6858000

BG = "#F8FAFC"
SURFACE = "#FFFFFF"
INK = "#0F172A"
MUTED = "#64748B"
BORDER = "#DCE4F2"
BLUE = "#2563EB"
CYAN = "#0891B2"
GREEN = "#16A34A"
AMBER = "#F59E0B"
RED = "#DC2626"
VIOLET = "#7C3AED"
SLATE = "#334155"


def ensure_dirs() -> None:
    for path in [OUT, ASSETS, DIAGRAMS, REPO_IMAGES, SCREENSHOTS, SLIDE_IMAGES]:
        path.mkdir(parents=True, exist_ok=True)


def font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont:
    candidates = [
        Path("C:/Windows/Fonts/segoeuib.ttf" if bold else "C:/Windows/Fonts/segoeui.ttf"),
        Path("C:/Windows/Fonts/arialbd.ttf" if bold else "C:/Windows/Fonts/arial.ttf"),
        Path("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"),
    ]
    for candidate in candidates:
        if candidate.exists():
            return ImageFont.truetype(str(candidate), size)
    return ImageFont.load_default()


F_TITLE = font(54, True)
F_H1 = font(42, True)
F_H2 = font(28, True)
F_H3 = font(22, True)
F_BODY = font(21)
F_BODY_B = font(21, True)
F_SMALL = font(16)
F_SMALL_B = font(16, True)
F_TINY = font(13)


def read(path: Path) -> str:
    try:
        return path.read_text(encoding="utf-8", errors="ignore")
    except OSError:
        return ""


def lighten(hex_color: str, amount: float = 0.9) -> str:
    color = hex_color.lstrip("#")
    r, g, b = [int(color[i:i + 2], 16) for i in (0, 2, 4)]
    r = int(r + (255 - r) * amount)
    g = int(g + (255 - g) * amount)
    b = int(b + (255 - b) * amount)
    return f"#{r:02X}{g:02X}{b:02X}"


def text_size(draw: ImageDraw.ImageDraw, text: str, fnt: ImageFont.ImageFont) -> tuple[int, int]:
    if not text:
        return 0, 0
    box = draw.textbbox((0, 0), text, font=fnt)
    return box[2] - box[0], box[3] - box[1]


def wrap_text(draw: ImageDraw.ImageDraw, text: str, fnt: ImageFont.ImageFont, max_width: int) -> list[str]:
    result: list[str] = []
    for paragraph in str(text).split("\n"):
        words = paragraph.split()
        if not words:
            result.append("")
            continue
        line = words[0]
        for word in words[1:]:
            candidate = f"{line} {word}"
            if text_size(draw, candidate, fnt)[0] <= max_width:
                line = candidate
            else:
                result.append(line)
                line = word
        result.append(line)
    return result


def draw_wrapped(
    draw: ImageDraw.ImageDraw,
    text: str,
    xy: tuple[int, int],
    fnt: ImageFont.ImageFont,
    fill: str,
    max_width: int,
    line_gap: int = 8,
) -> int:
    x, y = xy
    for line in wrap_text(draw, text, fnt, max_width):
        draw.text((x, y), line, font=fnt, fill=fill)
        y += text_size(draw, line or "Ag", fnt)[1] + line_gap
    return y


def rounded(draw: ImageDraw.ImageDraw, box: tuple[int, int, int, int], fill: str, outline: str | None = None, width: int = 1, radius: int = 18) -> None:
    draw.rounded_rectangle(box, radius=radius, fill=fill, outline=outline, width=width)


def arrow(draw: ImageDraw.ImageDraw, start: tuple[int, int], end: tuple[int, int], color: str = BLUE, width: int = 5) -> None:
    draw.line([start, end], fill=color, width=width)
    angle = math.atan2(end[1] - start[1], end[0] - start[0])
    size = 16
    p1 = (end[0] - size * math.cos(angle - math.pi / 6), end[1] - size * math.sin(angle - math.pi / 6))
    p2 = (end[0] - size * math.cos(angle + math.pi / 6), end[1] - size * math.sin(angle + math.pi / 6))
    draw.polygon([end, p1, p2], fill=color)


def card(draw: ImageDraw.ImageDraw, box: tuple[int, int, int, int], title: str, body: str, color: str = BLUE, icon: str | None = None) -> None:
    rounded(draw, box, SURFACE, BORDER, 1, 18)
    x1, y1, x2, _ = box
    if icon:
        rounded(draw, (x1 + 22, y1 + 22, x1 + 70, y1 + 70), lighten(color, 0.88), None, radius=14)
        draw.text((x1 + 40, y1 + 35), icon[:1].upper(), font=F_SMALL_B, fill=color, anchor="mm")
        tx = x1 + 88
    else:
        tx = x1 + 24
    draw.text((tx, y1 + 23), title, font=F_H3, fill=INK)
    draw_wrapped(draw, body, (x1 + 24, y1 + 75), F_SMALL, MUTED, x2 - x1 - 48, 6)


def base_slide(title: str, subtitle: str | None = None, slide_no: int | None = None) -> tuple[Image.Image, ImageDraw.ImageDraw]:
    img = Image.new("RGB", (SLIDE_W, SLIDE_H), BG)
    draw = ImageDraw.Draw(img)
    draw.rectangle((0, 0, 18, SLIDE_H), fill=BLUE)
    draw.text((70, 48), title, font=F_H1, fill=INK)
    if subtitle:
        draw_wrapped(draw, subtitle, (72, 102), F_SMALL, MUTED, 980, 5)
    draw.line((70, 142, 1530, 142), fill=BORDER, width=2)
    draw.text((70, 850), "Bubblebytez Education System | Repository-generated academic presentation", font=F_TINY, fill=MUTED)
    if slide_no is not None:
        draw.text((1530, 850), f"{slide_no:02d}", font=F_TINY, fill=MUTED, anchor="ra")
    return img, draw


def apply_base(img: Image.Image, title: str, subtitle: str | None, slide_no: int) -> ImageDraw.ImageDraw:
    base, _ = base_slide(title, subtitle, slide_no)
    img.paste(base)
    return ImageDraw.Draw(img)


def fit_image(src: Path, box: tuple[int, int, int, int], bg: str = SURFACE, radius: int = 16) -> Image.Image:
    x1, y1, x2, y2 = box
    canvas = Image.new("RGB", (x2 - x1, y2 - y1), bg)
    if not src.exists():
        d = ImageDraw.Draw(canvas)
        d.rectangle((0, 0, canvas.width - 1, canvas.height - 1), outline=BORDER)
        d.text((canvas.width // 2, canvas.height // 2), "Image not detected", font=F_SMALL, fill=MUTED, anchor="mm")
        return canvas
    image = Image.open(src).convert("RGB")
    image.thumbnail((canvas.width - 24, canvas.height - 24), Image.Resampling.LANCZOS)
    x = (canvas.width - image.width) // 2
    y = (canvas.height - image.height) // 2
    canvas.paste(image, (x, y))
    return canvas


def paste_image(img: Image.Image, src: Path, box: tuple[int, int, int, int], outline: bool = True) -> None:
    fitted = fit_image(src, box)
    x1, y1, x2, y2 = box
    mask = Image.new("L", fitted.size, 0)
    md = ImageDraw.Draw(mask)
    md.rounded_rectangle((0, 0, fitted.width - 1, fitted.height - 1), radius=18, fill=255)
    img.paste(fitted, (x1, y1), mask)
    if outline:
        d = ImageDraw.Draw(img)
        rounded(d, box, fill=(0, 0, 0, 0) if img.mode == "RGBA" else None, outline=BORDER, width=2, radius=18)


def list_files() -> list[Path]:
    ignored = {".git", "node_modules", "__pycache__", ".vscode", "build", "dist", ".dart_tool", ".gradle"}
    files: list[Path] = []
    for path in ROOT.rglob("*"):
        parts = set(path.relative_to(ROOT).parts)
        if parts & ignored:
            continue
        if path.is_file():
            files.append(path)
    return files


def parse_package(path: Path) -> dict:
    try:
        return json.loads(read(path))
    except json.JSONDecodeError:
        return {}


def parse_pubspec(path: Path) -> dict[str, str]:
    deps: dict[str, str] = {}
    text = read(path)
    in_deps = False
    for line in text.splitlines():
        if re.match(r"^dependencies:\s*$", line):
            in_deps = True
            continue
        if in_deps and re.match(r"^[a-zA-Z_]+:", line):
            break
        match = re.match(r"\s{2}([a-zA-Z0-9_]+):\s*(.*)", line)
        if in_deps and match:
            deps[match.group(1)] = match.group(2).strip()
    return deps


def discover() -> dict:
    files = list_files()
    ext_counts = Counter(path.suffix.lower() or path.name.lower() for path in files)
    package = parse_package(ROOT / "app" / "package.json")
    node_api_package = parse_package(ROOT / "backend" / "api-server" / "package.json")
    mobile_deps = parse_pubspec(ROOT / "app" / "mobile-app" / "pubspec.yaml")
    backend_req = read(ROOT / "backend" / "main-backend" / "requirements.txt").splitlines()
    ai_req = read(ROOT / "ai-services" / "requirements.txt").splitlines()
    docs_arch = read(ROOT / "docs" / "architecture.md")
    docs_api = read(ROOT / "docs" / "api.md")
    readme = read(ROOT / "README.md")
    model_text = read(ROOT / "backend" / "main-backend" / "app" / "models" / "education.py")

    tables = re.findall(r'__tablename__\s*=\s*"([^"]+)"', model_text)
    roles = re.findall(r'([A-Z_]+)\s*=\s*"([A-Z_]+)"', model_text)

    endpoints: list[dict[str, str]] = []
    prefix_by_file: dict[str, str] = {}
    for router_path in (ROOT / "backend" / "main-backend" / "app" / "modules").rglob("router.py"):
        text = read(router_path)
        prefix_match = re.search(r"APIRouter\((?:.|\n)*?prefix\s*=\s*['\"]([^'\"]+)['\"]", text)
        prefix = prefix_match.group(1) if prefix_match else ""
        prefix_by_file[str(router_path.relative_to(ROOT))] = prefix
        for match in re.finditer(r"@router\.(get|post|put|patch|delete|websocket)\(\s*['\"]([^'\"]*)['\"]", text):
            endpoints.append({
                "method": match.group(1).upper(),
                "path": prefix + match.group(2),
                "file": str(router_path.relative_to(ROOT)),
            })

    app_routes = re.findall(r'<Route\s+path="([^"]+)"', read(ROOT / "app" / "web-app" / "src" / "App.tsx"))
    mobile_routes = re.findall(r"GoRoute\(path:\s*'([^']+)'", read(ROOT / "app" / "mobile-app" / "lib" / "core" / "router.dart"))
    docker_compose = read(ROOT / "docker-compose.yml")
    services = re.findall(r"^\s{2}([a-zA-Z0-9_-]+):\s*$", docker_compose, flags=re.MULTILINE)
    migration_files = sorted((ROOT / "database" / "migrations").glob("*.sql"))
    image_files = [
        path for path in files
        if path.suffix.lower() in {".png", ".jpg", ".jpeg", ".svg", ".webp"}
    ]
    video_files = [
        path for path in files
        if path.suffix.lower() in {".mp4", ".mov", ".avi", ".mkv", ".webm"}
    ]

    deps = set(package.get("dependencies", {}).keys()) | set(package.get("devDependencies", {}).keys())
    node_deps = set(node_api_package.get("dependencies", {}).keys())
    req_names = {item.split("==")[0].split(">=")[0].split("<")[0].strip() for item in backend_req + ai_req if item and not item.startswith("#")}

    tech = []
    def add(label: str, reason: str) -> None:
        tech.append({"name": label, "reason": reason})

    if "fastapi" in req_names:
        add("Python + FastAPI", "main backend and AI service requirements")
    if "SQLAlchemy" in req_names or "SQLAlchemy".lower() in {r.lower() for r in req_names}:
        add("SQLAlchemy ORM", "runtime education data model")
    if "psycopg" in req_names or "postgres" in docker_compose.lower():
        add("PostgreSQL", "Docker Compose database and SQL migrations")
    if "react" in deps and "vite" in deps:
        add("React 18 + Vite + TypeScript", "web dashboard package manifest")
    if "tailwindcss" in deps:
        add("Tailwind CSS + shadcn/Radix UI", "component system and styling")
    if "recharts" in deps:
        add("Recharts", "analytics dashboards")
    if "zustand" in deps:
        add("Zustand", "auth, tenant, and theme stores")
    if "@tanstack/react-query" in deps:
        add("TanStack Query", "frontend data orchestration")
    if "@playwright/test" in deps:
        add("Playwright", "browser automation and generated screenshots")
    if "vitest" in deps:
        add("Vitest + jsdom", "frontend unit test configuration")
    if mobile_deps:
        add("Flutter + Dart", "mobile app with Android, iOS, web, desktop targets")
    if "go_router" in mobile_deps:
        add("go_router + Provider", "mobile routing and auth state")
    if "flutter_secure_storage" in mobile_deps:
        add("Flutter Secure Storage", "mobile token/session persistence")
    if "express" in node_deps:
        add("Node.js + Express", "secondary API server scaffold")
    if "jsonwebtoken" in node_deps or "python-jose[cryptography]" in "\n".join(backend_req):
        add("JWT Authentication", "access and refresh token flow")
    if any(path.name.startswith("Dockerfile") for path in (ROOT / "infrastructure" / "docker").glob("*")):
        add("Docker + Docker Compose", "backend, frontend, AI, database stack")
    if list((ROOT / "infrastructure" / "kubernetes").glob("*.yaml")):
        add("Kubernetes manifests", "deployment descriptors for backend and AI")
    if {"scikit-learn", "numpy", "pandas"} & req_names:
        add("AI/ML Python stack", "sklearn, numpy, pandas, spaCy, LangChain, OpenAI")
    if "@supabase/supabase-js" in deps:
        add("Supabase client", "frontend integration package detected")

    return {
        "project_title": "Bubblebytez Education System",
        "generated_at": datetime.now().isoformat(timespec="seconds"),
        "file_count": len(files),
        "language_counts": {
            "Python": ext_counts[".py"],
            "TypeScript/TSX": ext_counts[".ts"] + ext_counts[".tsx"],
            "JavaScript/JSX": ext_counts[".js"] + ext_counts[".jsx"],
            "Dart": ext_counts[".dart"],
            "SQL": ext_counts[".sql"],
            "YAML": ext_counts[".yml"] + ext_counts[".yaml"],
            "Dockerfiles": sum(1 for path in files if path.name.lower().startswith("dockerfile")),
        },
        "tech_stack": tech,
        "backend_requirements": backend_req,
        "ai_requirements": ai_req,
        "web_dependencies": sorted(deps),
        "mobile_dependencies": mobile_deps,
        "node_api_dependencies": sorted(node_deps),
        "tables": tables,
        "roles": sorted({value for _, value in roles}),
        "endpoints": endpoints,
        "app_routes": app_routes,
        "mobile_routes": mobile_routes,
        "docker_services": services,
        "migrations": [str(path.relative_to(ROOT)) for path in migration_files],
        "image_assets": [str(path.relative_to(ROOT)) for path in image_files],
        "video_assets": [str(path.relative_to(ROOT)) for path in video_files],
        "docs_summary": {
            "readme_lines": len(readme.splitlines()),
            "architecture_lines": len(docs_arch.splitlines()),
            "api_lines": len(docs_api.splitlines()),
        },
    }


def copy_repo_images() -> dict[str, Path]:
    copied: dict[str, Path] = {}
    candidates = {
        "logo": ROOT / "app" / "public" / "logo.png",
        "mobile_logo": ROOT / "app" / "mobile-app" / "assets" / "logo.png",
        "confusion_matrix": ROOT / "confusion_matrix.png",
        "roc_curve": ROOT / "roc_curve.png",
    }
    for key, src in candidates.items():
        if src.exists():
            dst = REPO_IMAGES / src.name if key == "logo" else REPO_IMAGES / f"{key}{src.suffix}"
            shutil.copy2(src, dst)
            copied[key] = dst
    return copied


def diagram_canvas(title: str, subtitle: str) -> tuple[Image.Image, ImageDraw.ImageDraw]:
    img = Image.new("RGB", (1200, 680), "#FFFFFF")
    draw = ImageDraw.Draw(img)
    rounded(draw, (0, 0, 1199, 679), "#FFFFFF", BORDER, 2, 24)
    draw.text((36, 28), title, font=font(30, True), fill=INK)
    draw.text((38, 70), subtitle, font=font(16), fill=MUTED)
    return img, draw


def diagram_box(draw: ImageDraw.ImageDraw, box: tuple[int, int, int, int], title: str, lines: list[str], color: str) -> None:
    rounded(draw, box, lighten(color, 0.92), color, 2, 18)
    x1, y1, x2, _ = box
    draw.text((x1 + 18, y1 + 15), title, font=font(19, True), fill=INK)
    y = y1 + 48
    for line in lines[:4]:
        draw.text((x1 + 18, y), line, font=font(14), fill=SLATE)
        y += 24


def generate_diagrams(analysis: dict) -> dict[str, Path]:
    outputs: dict[str, Path] = {}

    img, draw = diagram_canvas("System Architecture", "Repository-detected clients, services, data, and AI components")
    diagram_box(draw, (50, 145, 285, 275), "Web App", ["React + Vite", "Role dashboards", "Realtime UI"], BLUE)
    diagram_box(draw, (50, 375, 285, 505), "Mobile App", ["Flutter", "Secure token store", "Portals"], CYAN)
    diagram_box(draw, (420, 175, 770, 475), "FastAPI Backend", ["JWT + RBAC", "Tenant isolation", "ERP modules", "PDF reports"], VIOLET)
    diagram_box(draw, (900, 130, 1140, 280), "PostgreSQL", ["Schools", "Users", "Finance", "Attendance"], GREEN)
    diagram_box(draw, (900, 360, 1140, 535), "AI Service", ["Recommendations", "Risk prediction", "NLP + RAG", "Transport optimizer"], AMBER)
    arrow(draw, (285, 210), (420, 255), BLUE)
    arrow(draw, (285, 440), (420, 395), CYAN)
    arrow(draw, (770, 270), (900, 205), GREEN)
    arrow(draw, (770, 380), (900, 450), AMBER)
    arrow(draw, (910, 450), (780, 410), AMBER)
    outputs["architecture"] = DIAGRAMS / "system_architecture.png"
    img.save(outputs["architecture"])

    img, draw = diagram_canvas("Database ER Overview", f"{len(analysis['tables'])} SQLAlchemy tables detected in education.py")
    groups = [
        ("Tenant & Users", ["schools", "users", "audit_logs", "app_settings"], BLUE),
        ("Academics", ["classes", "sections", "students", "courses", "enrollments", "progress"], VIOLET),
        ("Attendance & Exams", ["student_attendance", "exams", "marks", "report_cards"], CYAN),
        ("Finance & HR", ["student_fees", "payment_transactions", "staff_profiles", "staff_salary", "expenses"], GREEN),
        ("Operations", ["transport_routes", "student_locations", "optimized_routes", "book_inventory", "issue_return"], AMBER),
        ("AI & Events", ["ai_predictions", "analytics_events", "notifications"], RED),
    ]
    positions = [(45, 130), (445, 130), (845, 130), (45, 405), (445, 405), (845, 405)]
    for (title, rows, color), (x, y) in zip(groups, positions):
        diagram_box(draw, (x, y, x + 305, y + 205), title, rows, color)
    for start, end in [((350, 220), (445, 220)), ((750, 220), (845, 220)), ((200, 335), (200, 405)), ((600, 335), (600, 405)), ((750, 510), (845, 510))]:
        arrow(draw, start, end, "#94A3B8", 3)
    outputs["er"] = DIAGRAMS / "database_er_overview.png"
    img.save(outputs["er"])

    img, draw = diagram_canvas("API Request Flow", "REST, JWT, SQLAlchemy sessions, WebSocket events, and AI fallbacks")
    steps = [
        ("1. Login", "POST /auth/login", BLUE),
        ("2. Token", "Access + refresh JWT", VIOLET),
        ("3. Protected API", "Role and tenant checks", CYAN),
        ("4. Data Layer", "PostgreSQL transaction", GREEN),
        ("5. Events", "analytics_events + WS", AMBER),
        ("6. AI Call", "AI_SERVICE_URL or fallback", RED),
    ]
    x = 60
    for index, (title, body, color) in enumerate(steps):
        y = 170 if index % 2 == 0 else 385
        diagram_box(draw, (x, y, x + 155, y + 125), title, [body], color)
        if index < len(steps) - 1:
            arrow(draw, (x + 155, y + 62), (x + 205, 277 if index % 2 == 0 else 447), "#94A3B8", 3)
        x += 185
    outputs["api_flow"] = DIAGRAMS / "api_request_flow.png"
    img.save(outputs["api_flow"])

    img, draw = diagram_canvas("Authentication & Privacy Flow", "Security implementation from backend dependencies and auth modules")
    boxes = [
        ((65, 170, 295, 310), "Credentials", ["Email + password", "bcrypt verify"], BLUE),
        ((380, 170, 610, 310), "JWT Issued", ["HS256 access token", "Refresh token"], VIOLET),
        ((695, 170, 925, 310), "RBAC", ["require_roles()", "Protected routes"], CYAN),
        ((380, 410, 610, 550), "Tenant Scope", ["resolve_school_id", "Cross-school blocked"], GREEN),
        ((695, 410, 925, 550), "Privacy Boundary", ["Super admin redaction", "Finance restrictions"], RED),
    ]
    for box, title, lines, color in boxes:
        diagram_box(draw, box, title, lines, color)
    arrow(draw, (295, 240), (380, 240), "#94A3B8", 3)
    arrow(draw, (610, 240), (695, 240), "#94A3B8", 3)
    arrow(draw, (810, 310), (810, 410), "#94A3B8", 3)
    arrow(draw, (695, 480), (610, 480), "#94A3B8", 3)
    outputs["auth_flow"] = DIAGRAMS / "auth_security_flow.png"
    img.save(outputs["auth_flow"])

    img, draw = diagram_canvas("Docker & Deployment Map", "Compose services, Dockerfiles, Kubernetes manifests, and CI/CD")
    for idx, (service, color) in enumerate(zip(analysis["docker_services"], [GREEN, AMBER, VIOLET, BLUE, CYAN])):
        x = 70 + idx * 220
        diagram_box(draw, (x, 170, x + 180, 300), service, ["Docker service", "Health/dependency"], color)
    diagram_box(draw, (150, 430, 420, 565), "Dockerfiles", ["frontend", "backend", "ai"], BLUE)
    diagram_box(draw, (470, 430, 740, 565), "Kubernetes", ["backend deployment", "AI deployment", "ingress"], VIOLET)
    diagram_box(draw, (790, 430, 1060, 565), "GitHub Actions", ["checkout", "npm ci", "docker build"], GREEN)
    outputs["deployment"] = DIAGRAMS / "deployment_map.png"
    img.save(outputs["deployment"])

    img, draw = diagram_canvas("AI Data Pipeline", "Educational signals converted into predictions and safe assistant responses")
    pipeline = [
        ("ERP Data", ["attendance", "marks", "fees"], BLUE),
        ("Features", ["engagement", "delay count", "scores"], CYAN),
        ("Models", ["RandomForest", "LogisticRegression", "IsolationForest"], VIOLET),
        ("Outputs", ["risk label", "recommendation", "route plan"], GREEN),
        ("Assistant", ["role context", "moderation", "RAG memory"], AMBER),
    ]
    x = 60
    for title, lines, color in pipeline:
        diagram_box(draw, (x, 250, x + 180, 390), title, lines, color)
        if x < 900:
            arrow(draw, (x + 180, 320), (x + 230, 320), "#94A3B8", 3)
        x += 230
    outputs["ai_pipeline"] = DIAGRAMS / "ai_data_pipeline.png"
    img.save(outputs["ai_pipeline"])

    img, draw = diagram_canvas("Module Interaction Map", "ERP modules connected through the tenant-aware FastAPI layer")
    center = (600, 340)
    rounded(draw, (475, 265, 725, 415), lighten(BLUE, 0.88), BLUE, 3, 24)
    draw.text(center, "FastAPI ERP Core", font=font(21, True), fill=INK, anchor="mm")
    modules = [
        ("Auth", 230, 130, BLUE),
        ("Academics", 525, 115, VIOLET),
        ("Finance", 835, 130, GREEN),
        ("Reports", 930, 360, CYAN),
        ("Transport", 730, 540, AMBER),
        ("Library", 415, 540, RED),
        ("Staff", 185, 360, SLATE),
    ]
    for name, x, y, color in modules:
        rounded(draw, (x, y, x + 150, y + 70), lighten(color, 0.9), color, 2, 16)
        draw.text((x + 75, y + 35), name, font=font(16, True), fill=INK, anchor="mm")
        arrow(draw, (x + 75, y + 70 if y < center[1] else y), center, "#CBD5E1", 2)
    outputs["modules"] = DIAGRAMS / "module_interaction.png"
    img.save(outputs["modules"])

    img, draw = diagram_canvas("User Flow", "Role-based path from login to dashboards and operational workflows")
    roles = ["Super Admin", "Admin", "Teacher", "Student", "Parent", "Staff"]
    for idx, role in enumerate(roles):
        x = 60 + idx * 185
        diagram_box(draw, (x, 175, x + 145, 285), role, ["Login", "Protected route"], [BLUE, VIOLET, CYAN, GREEN, AMBER, RED][idx])
        arrow(draw, (x + 72, 285), (x + 72, 380), "#94A3B8", 3)
        rounded(draw, (x, 380, x + 145, 495), "#F8FAFC", BORDER, 1, 16)
        draw_wrapped(draw, {
            "Super Admin": "Institute lifecycle and aggregate analytics",
            "Admin": "Students, finance, transport, settings",
            "Teacher": "Classes, attendance, assignments",
            "Student": "Attendance, homework, exams, timetable",
            "Parent": "Fees, results, notifications",
            "Staff": "Tasks, logistics, reports",
        }[role], (x + 14, 405), font(13), SLATE, 116, 5)
    outputs["user_flow"] = DIAGRAMS / "user_flow.png"
    img.save(outputs["user_flow"])

    return outputs


def bullet_list(draw: ImageDraw.ImageDraw, items: list[str], x: int, y: int, width: int, fnt: ImageFont.ImageFont = F_BODY, color: str = INK, gap: int = 15) -> int:
    for item in items:
        draw.ellipse((x, y + 9, x + 9, y + 18), fill=BLUE)
        y = draw_wrapped(draw, item, (x + 24, y), fnt, color, width - 24, 6) + gap
    return y


def paste_panel_image(slide: Image.Image, img_path: Path, box: tuple[int, int, int, int], title: str | None = None) -> None:
    draw = ImageDraw.Draw(slide)
    rounded(draw, box, SURFACE, BORDER, 2, 20)
    inner = (box[0] + 14, box[1] + (54 if title else 14), box[2] - 14, box[3] - 14)
    if title:
        draw.text((box[0] + 24, box[1] + 20), title, font=F_SMALL_B, fill=INK)
    fitted = fit_image(img_path, inner)
    slide.paste(fitted, (inner[0], inner[1]))


def make_slides(analysis: dict, diagrams: dict[str, Path], repo_imgs: dict[str, Path]) -> list[dict]:
    slide_defs: list[dict] = []
    slide_no = 0

    def add(title: str, subtitle: str | None, notes: str, builder):
        nonlocal slide_no
        slide_no += 1
        img, draw = (Image.new("RGB", (SLIDE_W, SLIDE_H), BG), None)
        builder(img, ImageDraw.Draw(img), slide_no)
        path = SLIDE_IMAGES / f"slide_{slide_no:02d}.png"
        img.save(path, quality=95)
        slide_defs.append({"title": title, "subtitle": subtitle or "", "notes": notes, "image": path})

    def notes(technical: str, viva: str, script: str) -> str:
        return f"Technical explanation: {technical}\n\nViva explanation: {viva}\n\nShort presentation script: {script}"

    logo = repo_imgs.get("logo")
    screenshot = lambda name: SCREENSHOTS / name

    def title_slide(img, draw, n):
        draw.rectangle((0, 0, SLIDE_W, SLIDE_H), fill="#EFF6FF")
        draw.rectangle((0, 0, 620, SLIDE_H), fill=BLUE)
        draw.rectangle((0, 0, 620, SLIDE_H), fill=BLUE)
        for i, color in enumerate([CYAN, GREEN, AMBER]):
            draw.ellipse((80 + i * 110, 650 - i * 38, 260 + i * 110, 830 - i * 38), fill=lighten(color, 0.45))
        if logo:
            mark = Image.open(logo).convert("RGBA")
            mark.thumbnail((118, 118), Image.Resampling.LANCZOS)
            img.paste(mark, (95, 95), mark)
        draw.text((95, 245), "Bubblebytez", font=font(34, True), fill="#FFFFFF")
        draw.text((95, 292), "Education System", font=font(34, True), fill="#FFFFFF")
        draw.text((95, 360), "AI-Powered ERP for\nEducational Institutes", font=font(30, True), fill="#DBEAFE", spacing=10)
        draw.text((710, 170), "ERP System for Educational Institutes", font=font(28, True), fill=BLUE)
        draw_wrapped(draw, "Complete Project Repository Presentation", (710, 250), F_TITLE, INK, 760, 10)
        draw_wrapped(draw, "Academic project submission, viva presentation, and technical demonstration deck generated from repository content.", (715, 430), F_BODY, SLATE, 730, 8)
        stats = [
            ("Files", analysis["file_count"]),
            ("DB Tables", len(analysis["tables"])),
            ("API Routes", len(analysis["endpoints"])),
            ("Docker Services", len(analysis["docker_services"])),
        ]
        for idx, (label, value) in enumerate(stats):
            x = 710 + idx * 185
            rounded(draw, (x, 620, x + 155, 730), SURFACE, BORDER, 1, 16)
            draw.text((x + 20, 642), str(value), font=font(30, True), fill=INK)
            draw.text((x + 20, 690), label, font=F_SMALL, fill=MUTED)
        draw.text((710, 805), f"Generated from local repository on {datetime.now().strftime('%d %b %Y')}", font=F_SMALL, fill=MUTED)

    add(
        "Title Slide",
        "Complete Project Repository Presentation",
        notes(
            "This deck was generated by scanning the repository structure, source code, docs, migrations, assets, and generated UI screenshots.",
            "The project is a full-stack educational ERP with web, mobile, backend, database, AI service, and deployment layers.",
            "I will present Bubblebytez Education System as a complete ERP platform for educational institutes.",
        ),
        title_slide,
    )

    def intro(img, draw, n):
        d = apply_base(img, "Introduction", "Production-oriented full-stack education platform detected from README and architecture docs.", n)
        cards = [
            ("What It Is", "A multi-tenant ERP platform for schools and institutes, covering academics, finance, staff, transport, library, portals, analytics, and AI assistance.", BLUE, "W"),
            ("Primary Users", "Platform super admin, institute admin, principal, management, teacher, student, parent, accountant, HR, librarian, transport manager, and staff.", GREEN, "U"),
            ("Core Output", "Responsive web app, Flutter mobile app, FastAPI APIs, PostgreSQL schema, AI service, Docker stack, and demo seed data.", VIOLET, "O"),
        ]
        for i, item in enumerate(cards):
            card(d, (90 + i * 490, 230, 520 + i * 490, 520), *item)
        bullet_list(d, [
            "Repository includes 15-institute demo seed with students, teachers, staff, parents, marks, fees, payroll, assets, transport, library, and analytics records.",
            "The system is designed for academic operations and enterprise-style institute management.",
            "Docs define architecture, API surface, privacy boundary, deployment steps, and demo credentials.",
        ], 110, 610, 1350, F_BODY)

    add("Introduction", None, notes(
        "The README and docs describe a production-oriented education platform with web, mobile, backend, AI, and deployment services.",
        "This slide explains the scope before going into modules and implementation.",
        "The project is not only a student portal. It covers institute-level administration, analytics, finance, and AI features.",
    ), intro)

    def problem(img, draw, n):
        d = apply_base(img, "Problem Definition", "Existing system limitations addressed by the repository.", n)
        left = [
            "Manual attendance, fees, report cards, and staff processes create duplicate work.",
            "Data is fragmented across registers, spreadsheets, isolated tools, and messaging apps.",
            "Parents and students receive delayed updates about fees, exams, homework, and results.",
            "School leadership lacks real-time operational dashboards and risk analytics.",
            "Traditional admin tools rarely enforce role-safe access or multi-institute tenant isolation.",
        ]
        bullet_list(d, left, 100, 230, 620, F_BODY)
        d.text((860, 230), "Impact", font=F_H2, fill=INK)
        impacts = [("Slow decisions", RED), ("Fee leakage", AMBER), ("Weak tracking", VIOLET), ("Privacy risk", BLUE)]
        for i, (label, color) in enumerate(impacts):
            x = 840 + (i % 2) * 300
            y = 300 + (i // 2) * 170
            rounded(d, (x, y, x + 245, y + 110), lighten(color, 0.9), color, 2, 20)
            d.text((x + 122, y + 42), label, font=F_H3, fill=INK, anchor="mm")
        d.text((840, 665), "Need: a centralized, secure, role-aware ERP that brings operations and analytics into one platform.", font=F_BODY_B, fill=SLATE)

    add("Problem Definition", None, notes(
        "The limitations are inferred from the modules implemented: attendance, fees, reports, dashboards, portals, and AI risk analytics.",
        "In viva, connect the problem to pain points in educational institutes: manual work, delayed communication, and fragmented data.",
        "Existing systems are manual and disconnected; this project centralizes them with secure, real-time ERP workflows.",
    ), problem)

    def objectives(img, draw, n):
        d = apply_base(img, "Objectives", "Functional and technical targets extracted from implemented modules.", n)
        objs = [
            ("Centralized ERP", "Manage schools, users, classes, sections, students, staff, teachers, courses, and enrollments."),
            ("Academic Automation", "Attendance, timetable, exams, marks entry, grading rules, report-card generation, and PDF export."),
            ("Finance Operations", "Fees, online payment initiation, verification/webhook, receipts, invoices, expenses, payroll, and analytics."),
            ("Role Portals", "Dedicated admin, teacher, student, parent, staff, librarian, accountant, HR, and transport workflows."),
            ("AI Assistance", "Role-aware assistant, NLP routing, recommendations, risk prediction, and transport optimization."),
            ("Deployment Ready", "Docker Compose, Dockerfiles, Kubernetes descriptors, env config, and CI/CD scaffold."),
        ]
        for idx, (title, body) in enumerate(objs):
            x = 90 + (idx % 3) * 490
            y = 220 + (idx // 3) * 250
            card(d, (x, y, x + 420, y + 185), title, body, [BLUE, GREEN, VIOLET, CYAN, AMBER, RED][idx], title[:1])

    add("Objectives", None, notes(
        "Objectives are mapped directly to source modules and API docs.",
        "Explain that each objective has matching implementation evidence in the repository.",
        "The goal is to provide a complete, secure, and deployable ERP that supports day-to-day institute operations.",
    ), objectives)

    def solution(img, draw, n):
        d = apply_base(img, "Proposed Solution", "Integrated web, mobile, API, database, AI, realtime, and deployment design.", n)
        paste_panel_image(img, diagrams["architecture"], (80, 190, 820, 760), "Solution Architecture")
        bullet_list(d, [
            "React/Vite dashboard for institutional roles and operational analytics.",
            "Flutter mobile application for admin and portal workflows.",
            "FastAPI backend exposes REST APIs, WebSocket realtime events, and PDF outputs.",
            "PostgreSQL data model maintains tenant-aware institute records.",
            "AI service handles predictions, recommendations, NLP, RAG memory, and transport optimization.",
        ], 900, 240, 560, F_BODY)

    add("Proposed Solution", None, notes(
        "The solution follows a service-based full-stack design: clients call FastAPI, FastAPI persists to PostgreSQL and delegates AI tasks.",
        "In viva, emphasize how the architecture solves fragmentation and delayed visibility.",
        "The proposed solution is a unified ERP where web and mobile clients consume one tenant-aware API layer.",
    ), solution)

    def modules(img, draw, n):
        d = apply_base(img, "Modules Overview", "Functional coverage detected from backend routers, web routes, mobile routes, and database tables.", n)
        paste_panel_image(img, diagrams["modules"], (80, 185, 770, 735), "Module Interaction")
        modules_list = [
            "Authentication, RBAC, audit logs, tenant isolation",
            "Institute/school lifecycle, classes, sections, users",
            "Student and teacher management",
            "Attendance, timetable, homework, exams, marks, report cards",
            "Fees, payments, invoices, receipts, payroll, expenses, assets",
            "Library, transport routes, student locations, route optimization",
            "Dashboards, platform analytics, operational analytics, realtime events",
            "AI assistant, NLP chat/query, recommendations, student risk prediction",
        ]
        bullet_list(d, modules_list, 845, 205, 620, F_SMALL, INK, 12)
        d.text((845, 720), f"Detected: {len(analysis['endpoints'])} FastAPI endpoints, {len(analysis['app_routes'])} web routes, {len(analysis['mobile_routes'])} mobile routes.", font=F_SMALL_B, fill=BLUE)

    add("Modules Overview", None, notes(
        "Modules are backed by router files under backend/main-backend/app/modules and pages under the React and Flutter apps.",
        "The viva explanation should make clear that modules are role-aware and tenant-scoped.",
        "The ERP covers academic, administrative, finance, operational, and AI modules in one system.",
    ), modules)

    def tech_stack(img, draw, n):
        d = apply_base(img, "Technology Stack", "Detected automatically from package manifests, requirements, Docker files, and source imports.", n)
        tech = [item["name"] for item in analysis["tech_stack"]]
        cols = [
            ("Backend/API", [t for t in tech if any(key in t for key in ["Python", "FastAPI", "SQLAlchemy", "Node", "JWT"])], BLUE),
            ("Frontend/Web", [t for t in tech if any(key in t for key in ["React", "Tailwind", "Recharts", "Zustand", "TanStack", "Vitest", "Playwright", "Supabase"])], VIOLET),
            ("Mobile", [t for t in tech if any(key in t for key in ["Flutter", "go_router", "Secure"])], CYAN),
            ("Data/AI/DevOps", [t for t in tech if any(key in t for key in ["PostgreSQL", "AI/ML", "Docker", "Kubernetes"])], GREEN),
        ]
        for idx, (title, values, color) in enumerate(cols):
            x = 85 + idx * 370
            rounded(d, (x, 205, x + 320, 790), SURFACE, BORDER, 2, 20)
            d.text((x + 24, 230), title, font=F_H3, fill=color)
            y = 285
            for value in values[:9]:
                rounded(d, (x + 24, y, x + 295, y + 48), lighten(color, 0.92), None, radius=14)
                d.text((x + 42, y + 13), value, font=F_SMALL_B, fill=INK)
                y += 62
        d.text((95, 815), "Also present: REST APIs, WebSocket realtime stream, Docker Compose health checks, Kubernetes descriptors, GitHub Actions scaffold.", font=F_SMALL, fill=MUTED)

    add("Technology Stack", None, notes(
        "Technologies were detected from app/package.json, backend requirements, ai-services requirements, mobile pubspec, Docker, and Kubernetes files.",
        "Mention exact frameworks during viva: FastAPI, React/Vite, Flutter, PostgreSQL, Docker, JWT, REST, WebSockets, scikit-learn.",
        "The stack is modern and production-oriented, with separate web, mobile, backend, AI, and deployment layers.",
    ), tech_stack)

    def architecture_slide(img, draw, n):
        d = apply_base(img, "System Architecture", "Client applications, FastAPI modules, PostgreSQL persistence, AI service, and realtime events.", n)
        paste_panel_image(img, diagrams["architecture"], (90, 190, 1500, 775), None)

    add("System Architecture", None, notes(
        "This diagram is generated from docs/architecture.md and the repository services.",
        "Explain the request path: web/mobile clients call backend, backend stores data in Postgres and calls AI service when needed.",
        "The architecture separates user interface, business APIs, data storage, and AI processing.",
    ), architecture_slide)

    def database_slide(img, draw, n):
        d = apply_base(img, "Database Design", "Runtime SQLAlchemy data model plus SQL migrations for provisioning.", n)
        paste_panel_image(img, diagrams["er"], (80, 185, 930, 760), "ER Overview")
        top_tables = ["schools", "users", "classes", "sections", "students", "student_fees", "payment_transactions", "student_attendance", "exams", "marks", "report_cards", "staff_profiles", "book_inventory", "analytics_events", "ai_predictions"]
        d.text((1000, 205), "Core Tables", font=F_H2, fill=INK)
        bullet_list(d, top_tables, 1000, 265, 440, F_SMALL, INK, 9)
        d.text((1000, 700), f"{len(analysis['migrations'])} migration files detected under database/migrations.", font=F_SMALL_B, fill=BLUE)

    add("Database Design", None, notes(
        "The runtime source of truth is backend/main-backend/app/models/education.py; migrations mirror production ERP provisioning.",
        "In viva, explain table grouping: tenant/users, academics, finance, operations, AI/events.",
        "The database supports multi-school isolation through school_id across major tables.",
    ), database_slide)

    def backend_slide(img, draw, n):
        d = apply_base(img, "Backend Implementation", "FastAPI application with module routers, SQLAlchemy sessions, validation, logging, and rate limiting.", n)
        left = [
            f"{len(analysis['endpoints'])} FastAPI endpoints discovered across module routers.",
            "Routers include auth, academics, users, courses, enrollments, analytics, assets, transport, finance, library, settings, staff, portal, realtime, reports, AI, NLP, workspace, students.",
            "Middleware implements CORS, structured request logging, per-IP rate limiting, and global exception handling.",
            "Startup lifespan creates schema and seeds required records.",
            "Secondary Node/Express API scaffold is present under backend/api-server.",
        ]
        bullet_list(d, left, 105, 215, 670, F_BODY)
        methods = Counter(item["method"] for item in analysis["endpoints"])
        d.text((870, 215), "Endpoint Distribution", font=F_H2, fill=INK)
        max_count = max(methods.values() or [1])
        y = 290
        colors = {"GET": BLUE, "POST": GREEN, "PUT": VIOLET, "PATCH": CYAN, "DELETE": RED, "WEBSOCKET": AMBER}
        for method, count in sorted(methods.items()):
            d.text((880, y), method, font=F_SMALL_B, fill=INK)
            d.rounded_rectangle((1000, y + 2, 1000 + int(360 * count / max_count), y + 30), radius=9, fill=colors.get(method, SLATE))
            d.text((1375, y), str(count), font=F_SMALL_B, fill=INK, anchor="ra")
            y += 55
        samples = [f"{e['method']} {e['path']}" for e in analysis["endpoints"][:8]]
        d.text((870, 575), "Sample Routes", font=F_H3, fill=INK)
        bullet_list(d, samples, 875, 620, 560, F_TINY, MUTED, 4)

    add("Backend Implementation", None, notes(
        "FastAPI is the primary backend. It registers routers in app/main.py and uses SQLAlchemy models from app/models/education.py.",
        "Mention middleware, JWT dependency injection, module separation, and REST/WebSocket endpoints.",
        "The backend organizes ERP logic into focused routers and protects access with dependency-based auth checks.",
    ), backend_slide)

    def frontend_slide(img, draw, n):
        d = apply_base(img, "Frontend Implementation", "React/Vite web dashboard with role-protected routes and reusable UI components.", n)
        paste_panel_image(img, screenshot("admin_dashboard.png"), (80, 190, 850, 760), "Generated Admin Dashboard Screenshot")
        bullets = [
            "React 18, TypeScript, Vite, Tailwind CSS, Radix/shadcn UI, lucide icons, and Recharts.",
            "ProtectedRoute maps users to role-specific dashboards.",
            "Zustand stores auth, tenant, theme, and subscription state.",
            "FeatureGate and SubscriptionGuard support plan-based access control.",
            f"{len(analysis['app_routes'])} route declarations detected in App.tsx.",
        ]
        bullet_list(d, bullets, 920, 230, 530, F_BODY)

    add("Frontend Implementation", None, notes(
        "The web app is under app/web-app/src and is served by Vite from app.",
        "In viva, highlight role dashboards, charts, guards, and API client integration.",
        "The frontend renders dashboards for institute operations and consumes backend APIs through lib/api.ts.",
    ), frontend_slide)

    def mobile_slide(img, draw, n):
        d = apply_base(img, "Mobile App Implementation", "Flutter app with Material routing, secure auth, admin modules, and user portals.", n)
        paste_panel_image(img, screenshot("mobile_student_portal.png"), (95, 190, 525, 785), "Mobile View Screenshot")
        bullets = [
            "Flutter/Dart app uses MaterialApp.router and go_router.",
            "AuthProvider controls redirects for admin, teacher, student, parent, and staff roles.",
            "API client calls the same FastAPI endpoints used by the web app.",
            "flutter_secure_storage is included for session persistence.",
            "Admin screens include dashboard, students, teachers, staff, finance, library, transport, chatbot, and report cards.",
            f"{len(analysis['mobile_routes'])} GoRouter routes detected in the mobile app.",
        ]
        bullet_list(d, bullets, 640, 215, 760, F_BODY)

    add("Mobile App Implementation", None, notes(
        "The mobile app source is under app/mobile-app/lib with route definitions in core/router.dart.",
        "Explain that mobile and web share backend endpoints, which reduces duplicated business logic.",
        "The Flutter app provides mobile access to admin and portal workflows.",
    ), mobile_slide)

    def security_slide(img, draw, n):
        d = apply_base(img, "Authentication & Security", "JWT, RBAC, tenant isolation, privacy rules, HMAC verification, and rate limiting.", n)
        paste_panel_image(img, diagrams["auth_flow"], (80, 185, 870, 760), "Auth Flow")
        security = [
            "Access and refresh JWT tokens created in app/core/security.py.",
            "OAuth2 bearer dependency resolves current user from token.",
            "require_roles() protects module endpoints by role.",
            "Tenant-aware checks block cross-school access through school_id.",
            "Super admin can manage institute lifecycle but is blocked from confidential institute operations.",
            "Payment verification supports HMAC using PAYMENT_GATEWAY_SECRET.",
            "FastAPI middleware enforces per-IP request rate limiting.",
        ]
        bullet_list(d, security, 940, 215, 530, F_SMALL, INK, 11)

    add("Authentication & Security", None, notes(
        "Security is implemented in core/security.py, api/deps.py, auth router, and module-level role checks.",
        "For viva, stress that SUPER_ADMIN is platform-only and cannot view sensitive school operations.",
        "The system uses JWT authentication, RBAC, tenant isolation, and payment signature verification.",
    ), security_slide)

    def api_slide(img, draw, n):
        d = apply_base(img, "API Integration", "REST endpoints and WebSocket flow across web, mobile, backend, database, and AI service.", n)
        paste_panel_image(img, diagrams["api_flow"], (80, 190, 940, 760), "API Workflow")
        endpoints = [
            "POST /auth/login, POST /auth/refresh, GET /users/me",
            "GET/POST /classes, /sections, /students",
            "GET/POST /exams, /marks, /report-cards",
            "GET/POST /finance fees, payments, receipts, payroll",
            "GET /dashboard, /analytics/platform, /analytics/operations",
            "POST /transport/optimize, POST /ai/assistant, POST /nlp/query",
            "WS /realtime/ws and GET /realtime/events",
        ]
        bullet_list(d, endpoints, 995, 220, 445, F_SMALL, INK, 12)

    add("API Integration", None, notes(
        "API details come from docs/api.md and router parsing.",
        "Explain the sequence from login to protected API calls, database updates, event emission, and AI calls.",
        "The same REST API supports both web and Flutter clients, with realtime updates through WebSockets.",
    ), api_slide)

    def ai_slide(img, draw, n):
        d = apply_base(img, "AI/ML Features", "Detected AI services, ML models, NLP resolver, RAG memory, and generated model plots.", n)
        paste_panel_image(img, diagrams["ai_pipeline"], (80, 185, 840, 500), "AI Data Pipeline")
        if repo_imgs.get("confusion_matrix"):
            paste_panel_image(img, repo_imgs["confusion_matrix"], (875, 185, 1190, 500), "Confusion Matrix")
        if repo_imgs.get("roc_curve"):
            paste_panel_image(img, repo_imgs["roc_curve"], (1210, 185, 1525, 500), "ROC Curve")
        bullets = [
            "AI service exposes /recommend, /assistant, /nlp/query, /models/metrics, and prediction endpoints.",
            "Student performance uses RandomForestClassifier when dependencies are available.",
            "Attendance prediction uses LogisticRegression and an LSTM-ready sequence contract.",
            "Fee default prediction uses RandomForestClassifier.",
            "Student risk combines score-based rules and IsolationForest anomaly detection.",
            "Transport optimization uses K-Means clustering and nearest-neighbor route ordering.",
            "Assistant includes role prompts, moderation guard, school memory, and deterministic fallback if OpenAI is unavailable.",
        ]
        bullet_list(d, bullets, 105, 555, 1340, F_SMALL, INK, 8)

    add("AI/ML Features", None, notes(
        "AI code exists in ai-services and backend/ai-engine, with generated ML output images in the repository root.",
        "For viva, explain inputs, algorithms, and how AI responses remain role-safe.",
        "The project integrates predictive analytics, recommendations, NLP, role-aware assistance, and transport optimization.",
    ), ai_slide)

    def deploy_slide(img, draw, n):
        d = apply_base(img, "Docker & Deployment", "Docker Compose services, Dockerfiles, Kubernetes manifests, CI/CD, and environment variables.", n)
        paste_panel_image(img, diagrams["deployment"], (85, 190, 1500, 635), None)
        bullets = [
            "docker-compose.yml defines postgres, ai-service, backend, db-seed, and frontend.",
            "Backend depends on healthy Postgres and AI service; frontend depends on backend and db-seed completion.",
            "Postgres volume bubblebytez-postgres-data preserves data between restarts.",
            "Dockerfiles exist for frontend, backend, and AI service.",
            "Kubernetes deployment descriptors are present for backend and AI.",
            "Environment settings include DATABASE_URL, JWT_SECRET, AI_SERVICE_URL, VITE_API_URL, CORS_ORIGINS, and payment secret.",
        ]
        bullet_list(d, bullets, 110, 685, 1360, F_SMALL, INK, 7)

    add("Docker & Deployment", None, notes(
        "Deployment evidence comes from docker-compose.yml, infrastructure/docker, infrastructure/kubernetes, and .env.example.",
        "In viva, describe local Docker startup and production-oriented environment configuration.",
        "The system can be run as a service stack with database, API, AI, frontend, and seed initialization.",
    ), deploy_slide)

    def testing_slide(img, draw, n):
        d = apply_base(img, "Testing & Validation", "Test configuration and validation mechanisms detected across the repository.", n)
        cols = [
            ("Frontend Tests", ["Vitest config uses jsdom", "Test include: web-app/src/**/*.{test,spec}.{ts,tsx}", "Existing example test verifies test harness"], BLUE),
            ("Browser Checks", ["Playwright package and config present", "Generated UI screenshots from running Vite app", "Routes rendered with API mocks"], VIOLET),
            ("Mobile Tests", ["Flutter widget test verifies login screen startup", "App routing checks auth redirects", "Provider controls auth state"], CYAN),
            ("Backend Validation", ["Pydantic schemas", "JWT dependencies", "Role guards", "Rate limiting", "Health checks"], GREEN),
        ]
        for i, (title, rows, color) in enumerate(cols):
            x = 90 + (i % 2) * 710
            y = 205 + (i // 2) * 265
            card(d, (x, y, x + 620, y + 205), title, "\n".join(rows), color, title[:1])
        d.text((95, 780), "Validation surface can be expanded with API integration tests and migration checks before production deployment.", font=F_SMALL, fill=MUTED)

    add("Testing", None, notes(
        "Testing evidence comes from vitest.config.ts, web-app test setup, Flutter widget test, Playwright config, and backend validation code.",
        "If asked, mention that current tests are starter-level and should be expanded for production.",
        "The project has frontend, browser, mobile, backend validation, and Docker health-check coverage points.",
    ), testing_slide)

    def results_slide(img, draw, n):
        d = apply_base(img, "Results & Outputs", "Actual UI screenshots generated from the running React application with mocked API data.", n)
        paste_panel_image(img, screenshot("admin_dashboard.png"), (80, 185, 615, 520), "Admin Dashboard")
        paste_panel_image(img, screenshot("analytics_dashboard.png"), (655, 185, 1190, 520), "Analytics")
        paste_panel_image(img, screenshot("mobile_student_portal.png"), (1245, 185, 1515, 780), "Mobile Portal")
        bullets = [
            "Admin overview renders students, teachers, courses, routes, enrollments, completion, and optimized distance.",
            "Analytics dashboard visualizes attendance, subject performance, transport occupancy, and library usage.",
            "Mobile view confirms responsive student portal experience with attendance, GPA, homework, and timetable output.",
            "AI outputs include confusion matrix and ROC curve images generated by the model registry.",
        ]
        bullet_list(d, bullets, 90, 575, 1070, F_BODY)

    add("Results & Outputs", None, notes(
        "Screenshots were captured from the actual React app running locally through Vite. API calls were mocked to avoid requiring the full database stack.",
        "Explain that outputs demonstrate dashboard rendering, analytics visualization, and mobile responsive portal behavior.",
        "The implemented system produces operational dashboards, analytics charts, portal screens, and AI evaluation plots.",
    ), results_slide)

    def screenshots_slide(img, draw, n):
        d = apply_base(img, "Screenshots Demonstration", "Generated screens from web, admin, finance, transport, teacher, and mobile workflows.", n)
        items = [
            ("web_login.png", "Login"),
            ("finance_dashboard.png", "Finance"),
            ("transport_optimization.png", "Transport"),
            ("teacher_dashboard.png", "Teacher"),
        ]
        for idx, (name, title) in enumerate(items):
            x = 80 + (idx % 2) * 725
            y = 185 + (idx // 2) * 305
            paste_panel_image(img, screenshot(name), (x, y, x + 665, y + 260), title)
        d.text((100, 815), "All screenshots are stored under presentation_output/assets/screenshots.", font=F_SMALL, fill=MUTED)

    add("Screenshots Demonstration", None, notes(
        "This slide showcases the captured UI output files generated specifically for the deck.",
        "In viva, use this slide to demonstrate the breadth of user-facing workflows.",
        "The screenshots prove that core screens render with professional dashboards and role-specific navigation.",
    ), screenshots_slide)

    def challenges_slide(img, draw, n):
        d = apply_base(img, "Challenges Faced", "Engineering challenges implied by the repository design and implemented safeguards.", n)
        challenges = [
            ("Multi-Tenant Privacy", "Keeping SUPER_ADMIN aggregate-only while institute roles access school-scoped operational data."),
            ("Realtime Consistency", "Emitting analytics events after mutating workflows while filtering WebSocket channels by role and tenant."),
            ("AI Safety", "Providing assistant and prediction features without leaking finance, payroll, or student-level data to unauthorized roles."),
            ("Cross-Platform UX", "Maintaining consistent workflows across React web and Flutter mobile clients."),
            ("Large Demo Data", "Seeding 15 institutes with 15,000 students while preserving persistent Docker database state."),
            ("Operational Breadth", "Integrating academics, finance, HR, transport, library, reports, and analytics without over-coupling modules."),
        ]
        for idx, (title, body) in enumerate(challenges):
            x = 90 + (idx % 3) * 490
            y = 215 + (idx // 3) * 255
            card(d, (x, y, x + 420, y + 190), title, body, [RED, AMBER, VIOLET, BLUE, GREEN, CYAN][idx], title[:1])

    add("Challenges Faced", None, notes(
        "Challenges are derived from implemented features: tenant isolation, realtime, AI safety, mobile/web consistency, seed data, and module breadth.",
        "For viva, show that the project addresses realistic production concerns, not only CRUD screens.",
        "The main challenges were keeping the ERP broad, secure, and role-safe while supporting web, mobile, realtime, and AI features.",
    ), challenges_slide)

    def future_slide(img, draw, n):
        d = apply_base(img, "Future Enhancements", "Practical extension paths for university evaluation and placement showcase.", n)
        roadmap = [
            ("Production Payments", "Integrate real Razorpay/Stripe gateway keys, settlement reports, and reconciliation dashboards."),
            ("Biometric/IoT Attendance", "Add RFID/QR/biometric devices and bus GPS feeds for live monitoring."),
            ("Offline Mobile Mode", "Cache attendance, homework, and fee views for low-connectivity school environments."),
            ("Advanced Analytics", "Add model drift tracking, principal scorecards, predictive timetable optimization, and alerts."),
            ("Notification Channels", "Push notifications, SMS, email, WhatsApp templates, and escalation workflows."),
            ("Hardening", "Add more API tests, migration tests, observability, audit dashboards, backups, and secrets management."),
        ]
        for idx, (title, body) in enumerate(roadmap):
            x = 95 + (idx % 2) * 700
            y = 205 + (idx // 2) * 180
            card(d, (x, y, x + 610, y + 130), title, body, [BLUE, GREEN, VIOLET, CYAN, AMBER, RED][idx], str(idx + 1))

    add("Future Enhancements", None, notes(
        "Future scope focuses on realistic next steps beyond the current repository.",
        "In viva, present these as incremental enhancements, not missing core features.",
        "The system can be extended with production payments, IoT attendance, offline mobile support, richer analytics, notifications, and production hardening.",
    ), future_slide)

    def conclusion_slide(img, draw, n):
        d = apply_base(img, "Conclusion", "Repository evidence shows a complete full-stack ERP foundation for educational institutes.", n)
        paste_panel_image(img, diagrams["user_flow"], (80, 190, 875, 715), "Role-Based User Flow")
        bullets = [
            "The project implements a full-stack ERP with web, mobile, backend, database, AI, and deployment layers.",
            "It centralizes academic, administrative, finance, staff, transport, library, dashboard, and analytics workflows.",
            "Security is addressed through JWT, RBAC, tenant isolation, role-specific privacy boundaries, and rate limiting.",
            "AI/ML modules improve decision support through predictions, recommendations, NLP, assistant replies, and transport optimization.",
            "Docker and Kubernetes files make the project suitable for technical demonstration and deployment discussion.",
        ]
        bullet_list(d, bullets, 950, 220, 505, F_BODY)

    add("Conclusion", None, notes(
        "Conclusion ties together repository evidence and user-facing outputs.",
        "In viva, summarize business value, technical depth, and deployment readiness.",
        "Bubblebytez Education System is a complete educational ERP implementation with strong technical coverage and clear future scope.",
    ), conclusion_slide)

    def references_slide(img, draw, n):
        d = apply_base(img, "References", "Repository files used as the primary source of truth.", n)
        refs = [
            "README.md",
            "docs/architecture.md",
            "docs/api.md",
            "docs/enterprise_erp_upgrade.md",
            "backend/main-backend/app/main.py",
            "backend/main-backend/app/models/education.py",
            "backend/main-backend/app/core/security.py",
            "backend/main-backend/app/api/deps.py",
            "backend/main-backend/app/modules/*/router.py",
            "ai-services/app.py and ai-services/services/*.py",
            "app/package.json, app/web-app/src/App.tsx, app/web-app/src/lib/api.ts",
            "app/mobile-app/pubspec.yaml, lib/core/router.dart, lib/services/api_client.dart",
            "database/migrations/*.sql and database/seed/*.sql",
            "docker-compose.yml, infrastructure/docker/*, infrastructure/kubernetes/*",
            "confusion_matrix.png, roc_curve.png, generated screenshots",
        ]
        bullet_list(d, refs, 115, 200, 1320, F_SMALL, INK, 7)

    add("References", None, notes(
        "All content is based on local repository files rather than external placeholder material.",
        "If an evaluator asks for proof, these paths can be opened directly in the repo.",
        "The deck references source files, docs, schemas, deployment files, and generated app screenshots.",
    ), references_slide)

    video_files = [ROOT / item for item in analysis["video_assets"]]
    video = next((path for path in video_files if path.exists()), None)

    def demo_slide(img, draw, n):
        d = apply_base(img, "Project Demonstration Video", "Local demo media scan and run instructions.", n)
        if video:
            d.text((110, 220), "Demo video detected", font=F_H2, fill=GREEN)
            d.text((110, 275), str(video.relative_to(ROOT)), font=F_BODY, fill=SLATE)
            button_text = "Watch Demo"
            note = "The button links to the local demo video file."
        else:
            draw_wrapped(d, "No local demo video was detected in the repository.", (110, 220), F_H2, INK, 680, 8)
            draw_wrapped(d, "The presentation links to README demo steps and the Docker command for running the system.", (110, 310), F_BODY, SLATE, 680, 8)
            button_text = "Open Demo Guide"
            note = "The button links to README.md because no local video file was found."
        rounded(d, (110, 395, 440, 485), BLUE, None, radius=18)
        d.text((275, 440), button_text, font=F_H3, fill="#FFFFFF", anchor="mm")
        d.text((110, 540), "Demo stack command:", font=F_H3, fill=INK)
        rounded(d, (110, 590, 710, 665), "#0F172A", None, radius=16)
        d.text((140, 616), "docker compose up --build", font=font(22, True), fill="#FFFFFF")
        paste_panel_image(img, screenshot("web_login.png"), (860, 220, 1490, 705), "Demo Entry Screen")
        d.text((110, 735), note, font=F_SMALL, fill=MUTED)

    add("Demo Video Slide", None, notes(
        "The generator scanned for local video files. It links to the detected video if present; otherwise it links to README demo instructions.",
        "For viva, explain how to run the project through Docker Compose and open the web, backend docs, and AI health endpoints.",
        "This slide is used to transition from presentation to live project demonstration.",
    ), demo_slide)
    slide_defs[-1]["hyperlink"] = (video.as_uri() if video else (ROOT / "README.md").as_uri())
    slide_defs[-1]["hyperlink_box"] = (110, 395, 440, 485)

    def thanks_slide(img, draw, n):
        draw.rectangle((0, 0, SLIDE_W, SLIDE_H), fill=INK)
        for i, color in enumerate([BLUE, GREEN, AMBER, CYAN, VIOLET]):
            draw.rounded_rectangle((100 + i * 245, 175 + i * 20, 320 + i * 245, 230 + i * 20), radius=26, fill=color)
        if logo:
            mark = Image.open(logo).convert("RGBA")
            mark.thumbnail((115, 115), Image.Resampling.LANCZOS)
            img.paste(mark, (742, 190), mark)
        draw.text((800, 360), "Thank You", font=font(72, True), fill="#FFFFFF", anchor="mm")
        draw.text((800, 460), "Questions and Project Demonstration", font=font(30), fill="#CBD5E1", anchor="mm")
        draw.text((800, 575), "Bubblebytez Education System | AI-Powered Educational ERP", font=F_BODY_B, fill="#E2E8F0", anchor="mm")
        rounded(draw, (545, 675, 1055, 745), "#1E293B", "#334155", 1, 18)
        draw.text((800, 710), "Web: localhost:8080 | Backend Docs: localhost:8000/docs", font=F_SMALL_B, fill="#DBEAFE", anchor="mm")

    add("Thank You Slide", None, notes(
        "Close with readiness for viva questions and live demonstration.",
        "Invite questions about modules, architecture, security, database, AI, and deployment.",
        "Thank you. I am ready to demonstrate the project and answer questions.",
    ), thanks_slide)

    return slide_defs


def xml_escape(value: str) -> str:
    return html.escape(value, quote=True)


def rels_xml(rels: list[tuple[str, str, str, str | None]]) -> str:
    rows = []
    for rid, typ, target, mode in rels:
        extra = f' TargetMode="{mode}"' if mode else ""
        rows.append(f'<Relationship Id="{rid}" Type="{typ}" Target="{xml_escape(target)}"{extra}/>')
    return '<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">' + "".join(rows) + "</Relationships>"


def slide_xml(idx: int, has_link: bool = False, link_box: tuple[int, int, int, int] | None = None) -> str:
    link_shape = ""
    if has_link and link_box:
        x1, y1, x2, y2 = link_box
        x = int(x1 / SLIDE_W * PPTX_CX)
        y = int(y1 / SLIDE_H * PPTX_CY)
        cx = int((x2 - x1) / SLIDE_W * PPTX_CX)
        cy = int((y2 - y1) / SLIDE_H * PPTX_CY)
        link_shape = f"""
        <p:sp>
          <p:nvSpPr><p:cNvPr id="3" name="Demo Hyperlink"><a:hlinkClick r:id="rId3"/></p:cNvPr><p:cNvSpPr/><p:nvPr/></p:nvSpPr>
          <p:spPr><a:xfrm><a:off x="{x}" y="{y}"/><a:ext cx="{cx}" cy="{cy}"/></a:xfrm><a:prstGeom prst="rect"><a:avLst/></a:prstGeom><a:solidFill><a:srgbClr val="FFFFFF"><a:alpha val="0"/></a:srgbClr></a:solidFill><a:ln><a:noFill/></a:ln></p:spPr>
          <p:txBody><a:bodyPr/><a:lstStyle/><a:p/></p:txBody>
        </p:sp>
        """
    return f'''<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<p:sld xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships" xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main">
  <p:cSld>
    <p:spTree>
      <p:nvGrpSpPr><p:cNvPr id="1" name=""/><p:cNvGrpSpPr/><p:nvPr/></p:nvGrpSpPr>
      <p:grpSpPr><a:xfrm><a:off x="0" y="0"/><a:ext cx="0" cy="0"/><a:chOff x="0" y="0"/><a:chExt cx="0" cy="0"/></a:xfrm></p:grpSpPr>
      <p:pic>
        <p:nvPicPr><p:cNvPr id="2" name="Slide {idx}"/><p:cNvPicPr/><p:nvPr/></p:nvPicPr>
        <p:blipFill><a:blip r:embed="rId1"/><a:stretch><a:fillRect/></a:stretch></p:blipFill>
        <p:spPr><a:xfrm><a:off x="0" y="0"/><a:ext cx="{PPTX_CX}" cy="{PPTX_CY}"/></a:xfrm><a:prstGeom prst="rect"><a:avLst/></a:prstGeom></p:spPr>
      </p:pic>
      {link_shape}
    </p:spTree>
  </p:cSld>
  <p:transition spd="fast"><p:fade/></p:transition>
  <p:clrMapOvr><a:masterClrMapping/></p:clrMapOvr>
</p:sld>'''


def notes_xml(notes_text: str) -> str:
    paragraphs = []
    for line in notes_text.splitlines():
        if not line:
            paragraphs.append("<a:p/>")
        else:
            paragraphs.append(f'<a:p><a:r><a:rPr lang="en-US" sz="1200"/><a:t>{xml_escape(line)}</a:t></a:r></a:p>')
    return f'''<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<p:notes xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships" xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main">
  <p:cSld><p:spTree>
    <p:nvGrpSpPr><p:cNvPr id="1" name=""/><p:cNvGrpSpPr/><p:nvPr/></p:nvGrpSpPr>
    <p:grpSpPr><a:xfrm><a:off x="0" y="0"/><a:ext cx="0" cy="0"/><a:chOff x="0" y="0"/><a:chExt cx="0" cy="0"/></a:xfrm></p:grpSpPr>
    <p:sp>
      <p:nvSpPr><p:cNvPr id="2" name="Notes Placeholder 2"/><p:cNvSpPr><a:spLocks noGrp="1"/></p:cNvSpPr><p:nvPr><p:ph type="body" idx="1"/></p:nvPr></p:nvSpPr>
      <p:spPr><a:xfrm><a:off x="685800" y="685800"/><a:ext cx="5486400" cy="7772400"/></a:xfrm><a:prstGeom prst="rect"><a:avLst/></a:prstGeom></p:spPr>
      <p:txBody><a:bodyPr wrap="square"/><a:lstStyle/>{"".join(paragraphs)}</p:txBody>
    </p:sp>
  </p:spTree></p:cSld>
  <p:clrMapOvr><a:masterClrMapping/></p:clrMapOvr>
</p:notes>'''


def write_pptx(slides: list[dict]) -> None:
    CT = "http://schemas.openxmlformats.org/package/2006/content-types"
    RT = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
    PR = "http://schemas.openxmlformats.org/package/2006/relationships"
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

    root_rels = rels_xml([
        ("rId1", f"{RT}/officeDocument", "ppt/presentation.xml", None),
        ("rId2", f"{PR}/metadata/core-properties", "docProps/core.xml", None),
        ("rId3", f"{RT}/extended-properties", "docProps/app.xml", None),
    ])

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

    slide_master = f'''<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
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
<a:theme xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" name="Education ERP Theme">
  <a:themeElements>
    <a:clrScheme name="ERP"><a:dk1><a:srgbClr val="0F172A"/></a:dk1><a:lt1><a:srgbClr val="FFFFFF"/></a:lt1><a:dk2><a:srgbClr val="334155"/></a:dk2><a:lt2><a:srgbClr val="F8FAFC"/></a:lt2><a:accent1><a:srgbClr val="2563EB"/></a:accent1><a:accent2><a:srgbClr val="16A34A"/></a:accent2><a:accent3><a:srgbClr val="F59E0B"/></a:accent3><a:accent4><a:srgbClr val="0891B2"/></a:accent4><a:accent5><a:srgbClr val="7C3AED"/></a:accent5><a:accent6><a:srgbClr val="DC2626"/></a:accent6><a:hlink><a:srgbClr val="2563EB"/></a:hlink><a:folHlink><a:srgbClr val="7C3AED"/></a:folHlink></a:clrScheme>
    <a:fontScheme name="Segoe UI"><a:majorFont><a:latin typeface="Segoe UI"/></a:majorFont><a:minorFont><a:latin typeface="Segoe UI"/></a:minorFont></a:fontScheme>
    <a:fmtScheme name="ERP"><a:fillStyleLst><a:solidFill><a:schemeClr val="phClr"/></a:solidFill></a:fillStyleLst><a:lnStyleLst><a:ln w="9525"><a:solidFill><a:schemeClr val="phClr"/></a:solidFill></a:ln></a:lnStyleLst><a:effectStyleLst><a:effectStyle><a:effectLst/></a:effectStyle></a:effectStyleLst><a:bgFillStyleLst><a:solidFill><a:schemeClr val="phClr"/></a:solidFill></a:bgFillStyleLst></a:fmtScheme>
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
  <dc:title>Education ERP Project Presentation</dc:title>
  <dc:creator>Codex repository presentation generator</dc:creator>
  <cp:lastModifiedBy>Codex</cp:lastModifiedBy>
  <dcterms:created xsi:type="dcterms:W3CDTF">{now}</dcterms:created>
  <dcterms:modified xsi:type="dcterms:W3CDTF">{now}</dcterms:modified>
</cp:coreProperties>'''
    app = f'''<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Properties xmlns="http://schemas.openxmlformats.org/officeDocument/2006/extended-properties" xmlns:vt="http://schemas.openxmlformats.org/officeDocument/2006/docPropsVTypes"><Application>Codex</Application><PresentationFormat>On-screen Show (16:9)</PresentationFormat><Slides>{len(slides)}</Slides><Notes>{len(slides)}</Notes></Properties>'''

    with zipfile.ZipFile(PPTX_PATH, "w", zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("[Content_Types].xml", content_types)
        zf.writestr("_rels/.rels", root_rels)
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
        for idx, slide in enumerate(slides, start=1):
            media_name = f"slide_{idx:02d}.png"
            zf.write(slide["image"], f"ppt/media/{media_name}")
            has_link = bool(slide.get("hyperlink"))
            zf.writestr(f"ppt/slides/slide{idx}.xml", slide_xml(idx, has_link, slide.get("hyperlink_box")))
            slide_rels = [
                ("rId1", f"{RT}/image", f"../media/{media_name}", None),
                ("rId2", f"{RT}/notesSlide", f"../notesSlides/notesSlide{idx}.xml", None),
            ]
            if has_link:
                slide_rels.append(("rId3", f"{RT}/hyperlink", slide["hyperlink"], "External"))
            zf.writestr(f"ppt/slides/_rels/slide{idx}.xml.rels", rels_xml(slide_rels))
            zf.writestr(f"ppt/notesSlides/notesSlide{idx}.xml", notes_xml(slide["notes"]))
            zf.writestr(f"ppt/notesSlides/_rels/notesSlide{idx}.xml.rels", rels_xml([
                ("rId1", f"{RT}/slide", f"../slides/slide{idx}.xml", None),
                ("rId2", f"{RT}/notesMaster", "../notesMasters/notesMaster1.xml", None),
            ]))


def write_html(slides: list[dict]) -> None:
    rows = []
    for slide in slides:
        rel = slide["image"].relative_to(OUT).as_posix()
        rows.append(f'<section class="slide"><img src="{xml_escape(rel)}" alt="{xml_escape(slide["title"])}"></section>')
    HTML_PATH.write_text(f'''<!doctype html>
<html>
<head>
  <meta charset="utf-8">
  <title>Education ERP Presentation Preview</title>
  <style>
    @page {{ size: 13.333333in 7.5in; margin: 0; }}
    html, body {{ margin: 0; padding: 0; background: #f8fafc; }}
    .slide {{ width: 13.333333in; height: 7.5in; page-break-after: always; overflow: hidden; }}
    .slide img {{ width: 100%; height: 100%; display: block; }}
  </style>
</head>
<body>
  {''.join(rows)}
</body>
</html>
''', encoding="utf-8")


def main() -> None:
    ensure_dirs()
    analysis = discover()
    ANALYSIS_PATH.write_text(json.dumps(analysis, indent=2), encoding="utf-8")
    repo_imgs = copy_repo_images()
    diagrams = generate_diagrams(analysis)
    slides = make_slides(analysis, diagrams, repo_imgs)
    write_pptx(slides)
    write_html(slides)
    print(json.dumps({
        "pptx": str(PPTX_PATH),
        "html": str(HTML_PATH),
        "slides": len(slides),
        "analysis": str(ANALYSIS_PATH),
    }, indent=2))


if __name__ == "__main__":
    main()
