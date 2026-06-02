# Enterprise ERP Upgrade Map

This upgrade turns the existing education platform into a tenant-isolated, realtime, analytics-driven ERP demo with production-ready boundaries.

## Delivered Capabilities

1. Updated backend architecture: FastAPI modules now include realtime eventing, payment automation, operational analytics, predictive AI calls, and expanded tenant schema.
2. Realtime analytics engine: `analytics_events` persists events and `/realtime/ws` streams tenant-scoped dashboard snapshots.
3. Dashboard implementation: `/analytics/platform` powers super-admin charts; `/analytics/operations` powers institute operational dashboards; the web Analytics page renders bar, line, pie, area, and overview charts.
4. AI/ML pipeline: AI service exposes performance, attendance, fee-default, and student-risk prediction endpoints with metrics.
5. Seed scripts: `database/seed/institutes_demo_seed.sql` generates 1,000 students per institute across 15 institutes, with session 2026-27 attendance, marks, fees, payment transactions, finance, assets, library, staff, teachers, and transport data.
6. Multi-tenant middleware: `resolve_school_id` remains the enforcement point; new endpoints call it before reading or mutating tenant data.
7. Role-specific dashboards: existing role routes remain, and parent fee plus analytics screens now consume live APIs.
8. Automatic report cards: marks generate totals, percentage, grade, GPA, rank, PDF, attendance summary, teacher remarks, and AI insight text.
9. Realtime fee status sync: payment verification updates `student_fees`, student fee status, notifications, analytics, and connected clients.
10. WebSocket implementation: `/realtime/ws?token=<jwt>&channels=analytics,attendance,fee_status`.
11. Predictive analytics: backend `/ai/predict/student/{student_id}` calls the AI service risk model using attendance, homework/progress, marks, and fee-delay features.
12. API documentation: see `docs/api.md`.
13. Production deployment: Docker Compose includes Postgres, backend, AI service, and frontend; `PAYMENT_GATEWAY_SECRET` is configurable.

## Privacy Boundary

`SUPER_ADMIN` receives only institute-level analytics: counts, growth, role usage, transport capacity, active users, and attendance aggregates. Finance, fee collection, salaries, payroll, liabilities, report-card details, and school operations stay blocked.

## Payment Automation

Parent/student payment flow:

1. `GET /finance/my-fees`
2. `POST /finance/payments/initiate`
3. `POST /finance/payments/verify` or `POST /finance/payments/webhook`
4. Backend updates status to `Paid`, `Pending`, `Partial`, or `Overdue`
5. Realtime `fee.status_updated` refreshes parent, student, admin, accountant, finance reports, and analytics views

## Data Scale

The demo seed creates, per institute:

- 1,000 students
- Classes 1-12
- 40 sections
- 15 teacher accounts
- 5 staff profiles
- One parent login shared by every two students
- 2 years of biweekly attendance history
- 1,000 report cards for the seeded term
- 7,500 subject marks
- 1,000 fee records with verified, partial, pending, and overdue cases
- Verified payment transaction history
- Staff, payroll, library, transport, notifications, and analytics events
