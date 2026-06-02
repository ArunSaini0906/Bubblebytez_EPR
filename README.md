# Bubblebytez Education System

Production-oriented full-stack education platform with:

- FastAPI backend with JWT auth, refresh tokens, strict tenant isolation, role-based access, SQLAlchemy ORM, validation, logging, and error handling
- PostgreSQL data model for schools, users, academics, report cards, finance, transport, library, notifications, and AI audit context
- Python AI service for recommendations, role-aware assistance, RAG-style memory, transport optimization, and NLP intent/entity parsing
- React Vite dashboard connected to backend APIs
- Flutter mobile app connected to backend login, dashboard, report cards, transport, and role-aware AI APIs
- Docker Compose stack for backend, frontend, AI service, and PostgreSQL

## Architecture

```mermaid
flowchart LR
  Web[React Vite Web] --> API[FastAPI Backend]
  Mobile[Flutter App] --> API
  API --> DB[(PostgreSQL)]
  API --> AI[AI Service]
  AI --> Rec[Recommendation Logic]
  AI --> Transport[KMeans Route Optimizer]
  AI --> NLP[spaCy NLP Resolver]
```

## Services

- Backend: `backend/main-backend`
- AI service: `ai-services`
- Web app: `app`
- Flutter app: `app/mobile-app`
- SQL schema reference: `database/main_backend_schema.sql`

## Main API Endpoints

- `POST /auth/login`
- `POST /auth/refresh`
- `GET /users`
- `GET /courses`
- `POST /courses`
- `GET /dashboard`
- `POST /exams/{exam_id}/marks`
- `POST /report-cards/generate`
- `GET /report-cards`
- `POST /transport/optimize`
- `POST /ai/assistant`
- `POST /ai/recommend`
- `GET /ai/predict/student/{student_id}`
- `POST /nlp/query`
- `GET /analytics/platform`
- `GET /analytics/operations`
- `WS /realtime/ws`

Compatibility endpoints for the existing web student UI are also available under `/students`.

## Run With Docker

```sh
docker compose up --build
```

Postgres uses the named Docker volume `bubblebytez-postgres-data`, so normal Docker restarts and `docker compose down` keep the database. Do not use `docker compose down -v` unless you intentionally want to delete the database volume.

Open:

- Web: `http://localhost:8080`
- Super admin institute portal: `http://localhost:8080/super-admin/institutes`
- Institute admin portal: `http://localhost:8080/admin`
- Backend docs: `http://localhost:8000/docs`
- AI health: `http://localhost:8001/health`

Known demo logins:

```txt
Platform super admin: admin@bubblebytez.local / Platform@123
Institute admin: admin1.delhi@bubblebytez.local / Admin@123
Teacher: teacher1.delhi@bubblebytez.local / Teacher@123
Student: student01a01.delhi@bubblebytez.local / Student@123
Parent: parent0001.delhi@bubblebytez.local / Parent@123
Librarian: librarian1.delhi@bubblebytez.local / Library@123
Accountant: accountant.delhi@bubblebytez.local / Account@123
HR: hr.delhi@bubblebytez.local / Hr@123
Transport manager: transportmanager.delhi@bubblebytez.local / Transport@123
```

Large demo seed:

```sh
docker compose up -d postgres backend db-seed
```

Manual seed or intentional reseed:

```sh
docker compose exec -T postgres psql -U bubblebytez -d bubblebytez < database/seed/institutes_demo_seed.sql
```

The Docker stack runs `db-seed` automatically on first startup. The seed is guarded by the `seed_runs` table, so later Docker restarts keep the existing Postgres data unchanged.

The large seed file is `database/seed/institutes_demo_seed.sql`. It creates 15 institutes with 1,000 students each, classes 1-10, 4 sections per class, 15 teachers, 5 non-teaching staff, parents, attendance for session 2026-27, marks, report cards, fees, payments, staff salary/attendance/tasks, finance expenses, assets, scholarships, courses, enrollments, progress, library, transport, optimized routes, notifications, and analytics rows.
See `database/seed/institutes_demo_logins.md` for the account patterns.
To intentionally reseed the same persisted database, remove the `institutes_15x1000_2026_27` row from `seed_runs` and run the seed command again. On a fresh database, generated primary keys start at 1.

Set a strong `JWT_SECRET` before deploying.

## Run Locally

Start PostgreSQL:

```sh
docker compose up -d postgres
```

Backend:

```sh
cd backend/main-backend
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

AI service:

```sh
cd ai-services
pip install -r requirements.txt
uvicorn app:app --reload --port 8001
```

Web:

```sh
cd app
npm install
npm run dev
```

Flutter:

```sh
cd app/mobile-app
flutter pub get
flutter run --dart-define=API_BASE_URL=http://10.0.2.2:8000
```

Use `http://localhost:8000` for desktop Flutter. Use `http://10.0.2.2:8000` for Android emulator.

## Environment

Copy `.env.example` and set:

```txt
DATABASE_URL=postgresql+psycopg://bubblebytez:bubblebytez@localhost:5432/bubblebytez
JWT_SECRET=replace-with-a-long-random-secret
JWT_REFRESH_EXPIRE_DAYS=30
PAYMENT_GATEWAY_SECRET=replace-with-gateway-webhook-secret
AI_SERVICE_URL=http://localhost:8001
API_BASE_URL=http://10.0.2.2:8000
VITE_API_URL=http://localhost:8000
```

## Privacy Boundary

`SUPER_ADMIN` is a platform role, not a school role. It can manage institute lifecycle, assign institute admins, and view aggregate structure counts only. Finance, fees, salaries, payroll, liabilities, assets, report-card details, and internal school operations are blocked at API and assistant layers.

## Enterprise Upgrade Notes

See `docs/enterprise_erp_upgrade.md` for the realtime analytics, automated fee payment, large seed dataset, AI/ML pipeline, WebSocket, and deployment map.
