# ERP API

Base URL is configured with `API_BASE_URL` for Flutter and `VITE_API_URL` for web.

## Auth

- `POST /auth/login` with `{ "email": "...", "password": "..." }`
- `POST /auth/refresh` with `{ "refresh_token": "..." }`
- `POST /auth/register` requires an authenticated `ADMIN`; public self-registration is disabled
- `GET /users/me`

Roles: `SUPER_ADMIN`, `ADMIN`, `PRINCIPAL`, `MANAGEMENT`, `TEACHER`, `ACCOUNTANT`, `HR`, `STAFF`, `STUDENT`, `PARENT`, `LIBRARIAN`, `TRANSPORT_MANAGER`, `BUS_OPERATOR`, `SECURITY_GUARD`.

`SUPER_ADMIN` is platform-only. It can manage institutes and institute admins, view aggregate counts, and inspect structural hierarchy. It cannot access finance, fee collection, payroll, salaries, liabilities, assets, report-card details, or internal school operations.

## Schools And Academics

- `GET /schools`
- `POST /schools`
- `GET /classes?school_id=1`
- `POST /classes`
- `GET /sections?class_id=1`
- `POST /sections`
- `GET /attendance/students?section_id=1&attendance_date=2026-05-09`
- `POST /attendance/students`

Student hierarchy is `Class -> Section -> Students`.

## Students

- `GET /students?section_id=1`
- `GET /students/{student_id}`
- `POST /students`

Create student payload:

```json
{
  "name": "Aanya Sharma",
  "email": "aanya@example.com",
  "phone": "9000012345",
  "sectionId": 1,
  "bloodGroup": "B+",
  "parentName": "Rajesh Sharma",
  "parentPhone": "8800012345",
  "address": "Delhi"
}
```

Valid blood groups: `A+`, `A-`, `B+`, `B-`, `AB+`, `AB-`, `O+`, `O-`.

For `SUPER_ADMIN`, student endpoints return structure-safe fields only when an explicit `school_id` is supplied.

## Exams And Report Cards

- `GET /exams?section_id=1`
- `POST /exams`
- `POST /exams/{exam_id}/marks`
- `GET /exams/{exam_id}/marks`
- `POST /report-cards/generate`
- `GET /report-cards`
- `GET /report-cards/{card_id}/pdf`

Teachers enter subject-wise marks. The backend calculates totals, percentages, grades, GPA/CGPA, ranks, attendance summary, analytics payload, and downloadable PDF output.

## Finance

- `GET /finance/dashboard`
- `GET /finance/fees`
- `POST /finance/fees/{fee_id}/collect`
- `GET /finance/my-fees`
- `POST /finance/payments/initiate`
- `POST /finance/payments/verify`
- `POST /finance/payments/webhook`
- `GET /finance/payments`
- `GET /finance/fees/{fee_id}/invoice.pdf`
- `GET /finance/payments/{transaction_id}/receipt.pdf`
- `POST /finance/payroll/generate`
- `GET /finance/payroll`
- `GET /finance/payslips/{salary_id}`

Dashboard returns `totalRevenue`, `pendingDues`, and `salaryExpenses`. Verified online transactions are stored in `payment_transactions`; fee records expose `Paid`, `Pending`, `Partial`, and `Overdue` status labels. The gateway integration supports HMAC verification with `PAYMENT_GATEWAY_SECRET` and demo mode when no secret is configured.

Payment flow:

1. Parent or student calls `POST /finance/payments/initiate` with `{ "feeId": 1 }`.
2. Gateway checkout uses the returned `gatewayCheckout.orderId`.
3. Client or gateway calls `POST /finance/payments/verify` or `POST /finance/payments/webhook`.
4. Backend verifies the signature, updates `student_fees`, creates receipt metadata, queues notifications, and emits realtime `fee.status_updated`.

## Realtime

- `WS /realtime/ws?token=<jwt>&channels=analytics,attendance,fee_status`
- `GET /realtime/events?after_id=0&channels=analytics`

Messages are tenant scoped. `SUPER_ADMIN` receives platform or structure-level events only and never receives finance/payment channels.

## Analytics

- `GET /dashboard`
- `GET /analytics/dashboard`
- `GET /analytics/platform` requires `SUPER_ADMIN`
- `GET /analytics/operations` requires an institute-scoped role

Platform analytics include institute-wise student/teacher/staff histograms, role usage, institute growth, student distribution, transport usage, daily active users, attendance overview, and heatmap data. Operational analytics include academic, staff, transport, library, and system charts.

## Library

- `GET /library/books`
- `POST /library/books` requires `LIBRARIAN`
- `GET /library/issues`
- `POST /library/issues` requires `LIBRARIAN`
- `POST /library/issues/{issue_id}/return` requires `LIBRARIAN`

Admins can monitor library data; librarians control writes.

## Transport

- `GET /transport/routes`
- `POST /transport/routes`
- `GET /transport/locations?school_id=1`
- `POST /transport/locations`
- `POST /transport/optimize`

Optimization uses student lat/lng, school location, K-Means clustering, and nearest-neighbor stop ordering. The response includes route allocations and ordered stop points.

`SUPER_ADMIN` can see vehicle and allocation structure only; route costs are redacted.

## Settings

- `GET /settings`
- `PUT /settings/school`
- `PUT /settings/logo`
- `PUT /settings/roles-permissions`
- `PUT /settings/academic-year`

Settings persist per school and apply globally through `school_id`.

## Student And Parent Portal

- `GET /portal/timetable?section_id=1`
- `GET /portal/exams?section_id=1`
- `GET /portal/homework?section_id=1`
- `POST /portal/homework`
- `GET /portal/notifications`

Teacher homework creation queues in-app notifications for students and parents.

## Staff

- `GET /staff`
- `POST /staff/attendance`
- `POST /staff/tasks`
- `POST /staff/leave`
- `PUT /staff/leave/{leave_id}`
- `GET /staff/dashboard`

Salary totals and base salary fields are returned only to salary-authorized institute roles.

## AI Assistant

- `POST /ai/assistant`
- `POST /ai/recommend`
- `GET /ai/predict/student/{student_id}`
- `POST /nlp/query`
- `POST /nlp/chat`

The assistant receives role, school scope, permissions, and a minimal context payload. It blocks cross-school data and denies finance/payroll/internal-operation requests for unauthorized roles.

The AI service also exposes:

- `GET /models/metrics`
- `POST /predict/performance`
- `POST /predict/attendance`
- `POST /predict/fee-default`
- `POST /predict/student-risk`
