# Architecture

```mermaid
flowchart TD
  subgraph Clients
    Web[React Vite Web App]
    Mobile[Flutter Mobile App]
  end

  subgraph Backend
    API[FastAPI API Layer]
    Auth[JWT Auth and RBAC]
    Modules[Academics, Students, Exams, Report Cards, Finance, Library, Staff, Settings, Portal, Transport, AI, NLP]
    Realtime[WebSocket Event Stream]
  end

  subgraph Data
    Postgres[(PostgreSQL)]
    Events[(analytics_events)]
    Payments[(payment_transactions)]
  end

  subgraph AI
    AIService[AI FastAPI Service]
    Recommender[Course Recommendation]
    Assistant[Role-Aware Assistant and RAG Memory]
    Predictors[Predictive Model Registry]
    Optimizer[KMeans Transport Optimizer]
    NLP[spaCy Intent and Entity Resolver]
  end

  Web --> API
  Mobile --> API
  API --> Auth
  API --> Modules
  API --> Realtime
  Modules --> Postgres
  Modules --> Events
  Modules --> Payments
  Modules --> AIService
  AIService --> Recommender
  AIService --> Assistant
  AIService --> Predictors
  AIService --> Optimizer
  AIService --> NLP
  Realtime --> Web
  Realtime --> Mobile
```

## Backend Modules

- `auth`: login, registration, password hashing, JWT generation
- `academics`: multi-school, class, and section APIs
- `students`: class -> section -> student hierarchy and student profile writes
- `users`: user listing, creation, profile lookup, role checks, school isolation
- `courses`: course listing and teacher-owned creation
- `enrollments`: student course enrollment and progress tracking
- `analytics`: live dashboard aggregates
- `realtime`: tenant-scoped WebSocket snapshots and persisted event history
- `reports`: exams, marks entry, grading rules, report-card generation, and PDF export
- `finance`: online payment initiation, webhook verification, fee status sync, receipts, invoices, salary generation, dashboard metrics, payslip PDF export
- `library`: librarian-owned inventory, issue/return tracking, fine calculation
- `staff`: attendance, tasks, leave, payroll-linked staff dashboard
- `settings`: school profile, logo URL, permissions, academic year configuration
- `portal`: aligned student/parent timetable, exams, homework, and notifications
- `transport`: route fleet records, student locations, K-Means clustering, nearest-neighbor route optimization persistence
- `ai`: backend-to-AI service recommendation and role-aware assistant integration
- `nlp`: query parsing and backend action resolution

## Data Model

The SQLAlchemy models in `backend/main-backend/app/models/education.py` are the runtime source of truth. `database/migrations/016_production_erp.sql` mirrors the production ERP tables for review and manual provisioning.

Core tables:

- `schools`
- `users`
- `classes`
- `sections`
- `students`
- `student_fees`
- `payment_transactions`
- `student_attendance`
- `analytics_events`
- `exams`
- `marks`
- `grading_rules`
- `report_cards`
- `staff_profiles`
- `staff_salary`
- `book_inventory`
- `issue_return`
- `app_settings`
- `academic_years`
- `notifications`
- `timetables`
- `exam_schedules`
- `homework`
- `staff_attendance`
- `staff_tasks`
- `leave_requests`
- `courses`
- `enrollments`
- `progress`
- `transport_routes`
- `student_locations`
- `optimized_routes`

## Request Flow

1. Client authenticates through `/auth/login`.
2. Backend validates the JWT and role for protected endpoints.
3. CRUD and dashboard endpoints read/write PostgreSQL through SQLAlchemy sessions.
4. Mutating workflows publish to `analytics_events`; connected clients receive `dashboard.snapshot`, `fee.status_updated`, `attendance.updated`, and other tenant-scoped events over `/realtime/ws`.
5. AI-backed endpoints call `AI_SERVICE_URL`.
6. If the AI service is unavailable, the backend keeps recommendations, role-aware assistant replies, and NLP available through local deterministic fallbacks.
7. Transport optimization persists each route plan to `optimized_routes`.

## Multi-Tenant Rules

- `SUPER_ADMIN` is not attached to any school. It can create/manage institutes, activate/deactivate institutes, assign institute admins, and view aggregate counts and structure only.
- `SUPER_ADMIN` cannot view finance, fees, payroll, salaries, liabilities, assets, confidential academic records, or internal institute operations.
- `ADMIN`, `TEACHER`, `STAFF`, `STUDENT`, `PARENT`, and `LIBRARIAN` are scoped to one `school_id`.
- Tenant-aware endpoints call `resolve_school_id`, which rejects cross-school access and requires an explicit `school_id` for platform structure views.
- Seed data creates 15 Indian institutes, each with admins, 15 teachers, 5 non-teaching staff, classes 1-10, 40 sections, 1,000 students, shared parent accounts for student pairs, session 2026-27 attendance, fees, payment transactions, payroll, finance expenses, assets, books, library issues, timetable, exams, marks, report cards, homework, transport, analytics events, and settings records.

## Realtime Analytics Engine

- `payment_transactions`, `student_attendance`, report-card generation, and transport optimization emit persisted events.
- `/realtime/ws` authenticates with JWT, resolves tenant scope, filters channels by role, and streams snapshots.
- `SUPER_ADMIN` can subscribe to platform analytics and institute structure signals, but finance/payment channels are filtered even when a `school_id` is supplied.
- Institute roles receive only their own `school_id` events.

## Predictive AI/ML

The AI service includes a model registry in `ai-services/services/prediction_service.py`.

- Student performance: sklearn `RandomForestClassifier`, with optional XGBoost/CatBoost detection when installed.
- Attendance prediction: sklearn `LogisticRegression` plus LSTM-ready sequence contract.
- Fee default prediction: sklearn `RandomForestClassifier`.
- Student risk detection: combined model scores plus `IsolationForest` anomaly detection.
- Transport optimization: K-Means capacity clustering and shortest-stop ordering.

`GET /models/metrics` returns accuracy, precision, recall, F1-score, and confusion matrix for trained demo models.

## Demo Credentials

- Platform super admin: `admin@bubblebytez.local` / `Platform@123`
- Institute admin: `admin1.delhi@bubblebytez.local` / `Admin@123`
- Teacher: `teacher1.delhi@bubblebytez.local` / `Teacher@123`
- Student: `student01a01.delhi@bubblebytez.local` / `Student@123`
- Parent: `parent0001.delhi@bubblebytez.local` / `Parent@123`

## Mobile APK

The Flutter APK reads `API_BASE_URL` via `--dart-define`. The current release build was generated with:

```bash
flutter build apk --release --dart-define=API_BASE_URL=http://192.168.1.8:8000
```

Use the machine or production API address reachable by the Android device; avoid `localhost` in physical APK builds.
