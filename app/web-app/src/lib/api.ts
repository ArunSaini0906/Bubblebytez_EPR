import type { ClassInfo, StudentRecord } from "@/data/schoolData";
import type { User, UserRole } from "@/store/authStore";

const API_URL = import.meta.env.VITE_API_URL || import.meta.env.VITE_API_BASE_URL || "http://localhost:8000";
const TOKEN_KEY = "bubblebytez-token";
const USER_KEY = "bubblebytez-user";

async function request<T>(path: string, options: RequestInit = {}): Promise<T> {
  const token = localStorage.getItem(TOKEN_KEY);
  console.info("[Bubblebytez API]", options.method || "GET", `${API_URL}${path}`);
  const response = await fetch(`${API_URL}${path}`, {
    ...options,
    headers: {
      "Content-Type": "application/json",
      ...(token ? { Authorization: `Bearer ${token}` } : {}),
      ...options.headers,
    },
  });

  const data = await response.json().catch(() => null);
  if (!response.ok) {
    const detail = Array.isArray(data?.detail)
      ? data.detail.map((item: { msg?: string }) => item.msg).join(", ")
      : data?.detail;
    const message = detail || data?.error || "Request failed";
    console.error("[Bubblebytez API]", options.method || "GET", path, response.status, message);
    throw new Error(message);
  }

  return data as T;
}

export function getStoredToken() {
  return localStorage.getItem(TOKEN_KEY);
}

export function setStoredToken(token: string) {
  localStorage.setItem(TOKEN_KEY, token);
}

export function clearStoredToken() {
  localStorage.removeItem(TOKEN_KEY);
  localStorage.removeItem(USER_KEY);
}

export function getStoredUser(): User | null {
  const raw = localStorage.getItem(USER_KEY);
  if (!raw) return null;
  try {
    return JSON.parse(raw) as User;
  } catch {
    return null;
  }
}

export function setStoredUser(user: User) {
  localStorage.setItem(USER_KEY, JSON.stringify(user));
}

export async function login(email: string, password: string) {
  return request<{ token: string; user: User }>("/auth/login", {
    method: "POST",
    body: JSON.stringify({ email, password }),
  });
}

export async function register(name: string, email: string, password: string, role: UserRole) {
  return request<User>("/auth/register", {
    method: "POST",
    body: JSON.stringify({ name, email, password, role }),
  });
}

export async function fetchUsers(role?: UserRole) {
  const query = role ? `?role=${encodeURIComponent(role)}` : "";
  return request<User[]>(`/users${query}`);
}

export interface SchoolTenant {
  id: string;
  name: string;
  slug: string;
  plan: string;
  status: string;
  active: boolean;
}

export interface SchoolRecord {
  id: number;
  name: string;
  address?: string | null;
  city?: string | null;
  board?: string | null;
  academicYear?: string | null;
  subscriptionPlan?: string | null;
  subscriptionStatus?: string | null;
  active: boolean;
  logoUrl?: string | null;
  studentCount: number;
  teacherCount: number;
  staffCount: number;
  staffMemberCount: number;
  adminCount: number;
  activePlan: SchoolTenant;
  tenant: SchoolTenant;
}

export interface StudentPortalRecord {
  id: number;
  studentId: string;
  schoolId: number;
  name: string;
  email: string;
  className: string;
  section: string;
  rollNo: number;
  status: string;
  academicStatus: string;
}

export interface StaffPortalRecord {
  id: number;
  userId: number;
  schoolId: number;
  name: string;
  email: string;
  role: UserRole;
  department: string;
  designation: string;
  employeeCode: string;
  active: boolean;
}

export interface InstitutePortalPayload {
  school: SchoolRecord;
  tenant: SchoolTenant;
  students: StudentPortalRecord[];
  teachers: User[];
  staff: StaffPortalRecord[];
  admins: User[];
}

export async function fetchSchools() {
  return request<SchoolRecord[]>("/schools");
}

export async function fetchInstitutePortal(schoolId: number) {
  return request<InstitutePortalPayload>(`/schools/${encodeURIComponent(schoolId)}/portal`);
}

export async function createUser(payload: {
  name: string;
  email: string;
  password?: string;
  role: UserRole;
  location?: string | null;
}) {
  return request<User>("/users", {
    method: "POST",
    body: JSON.stringify({
      ...payload,
      password: payload.password || "password123",
    }),
  });
}

export async function fetchClasses() {
  return request<ClassInfo[]>("/classes");
}

export interface SectionInfo {
  id: number;
  classId: number;
  name: string;
  capacity?: number | null;
  totalStudents: number;
}

export async function fetchSections(classId: number) {
  return request<SectionInfo[]>(`/sections?class_id=${encodeURIComponent(classId)}`);
}

export interface ExamRecord {
  id: number;
  schoolId: number;
  sectionId: number;
  name: string;
  term: string;
  academicYear?: string | null;
  examDate?: string | null;
  maxMarks: number;
  status: string;
}

export interface SectionStudentAttendance {
  studentId: number;
  studentName: string;
  sectionId: number;
  date: string;
  status: string;
  source?: string | null;
}

export interface MarkRecord {
  id: number;
  studentId: number;
  studentName: string;
  subject: string;
  marksObtained: number;
  maxMarks: number;
  remarks?: string | null;
}

export interface ReportCardRecord {
  id: number;
  schoolId: number;
  examId: number;
  examName?: string | null;
  term?: string | null;
  studentId: number;
  studentName?: string | null;
  totalMarks: number;
  maxMarks: number;
  percentage: number;
  grade: string;
  gpa: number;
  cgpa: number;
  rank?: number | null;
  teacherRemarks?: string | null;
  attendanceSummary: Record<string, unknown>;
  analytics: {
    subjectComparison?: Array<{ subject: string; marks: number; maxMarks: number; percentage: number }>;
    strengths?: string[];
    improvementAreas?: string[];
    aiInsight?: string;
  };
  publishedAt?: string | null;
  pdfUrl: string;
}

export async function fetchSectionStudents(sectionId: number) {
  return request<SectionStudentAttendance[]>(`/attendance/students?section_id=${encodeURIComponent(sectionId)}`);
}

export async function fetchExams(params: Record<string, string | number | undefined> = {}) {
  const query = new URLSearchParams();
  Object.entries(params).forEach(([key, value]) => {
    if (value !== undefined) query.set(key, String(value));
  });
  const queryString = query.toString();
  return request<ExamRecord[]>(`/exams${queryString ? `?${queryString}` : ""}`);
}

export async function createExam(payload: {
  sectionId: number;
  name: string;
  term?: string;
  academicYear?: string;
  examDate?: string;
  maxMarks?: number;
}) {
  return request<{ id: number; schoolId: number; sectionId: number; name: string; term: string }>("/exams", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export async function fetchExamMarks(examId: number) {
  return request<MarkRecord[]>(`/exams/${encodeURIComponent(examId)}/marks`);
}

export async function saveExamMarks(
  examId: number,
  marks: Array<{ studentId: number; subject: string; marksObtained: number; maxMarks?: number; remarks?: string }>,
) {
  return request<{ examId: number; saved: number; status: string }>(`/exams/${encodeURIComponent(examId)}/marks`, {
    method: "POST",
    body: JSON.stringify({ marks }),
  });
}

export async function generateReportCards(examId: number) {
  return request<{ examId: number; generated: number; published: boolean }>("/report-cards/generate", {
    method: "POST",
    body: JSON.stringify({ examId, publish: true }),
  });
}

export async function fetchReportCards(params: Record<string, string | number | undefined> = {}) {
  const query = new URLSearchParams();
  Object.entries(params).forEach(([key, value]) => {
    if (value !== undefined) query.set(key, String(value));
  });
  const queryString = query.toString();
  return request<ReportCardRecord[]>(`/report-cards${queryString ? `?${queryString}` : ""}`);
}

export async function fetchStudents(className?: string) {
  const query = className ? `?className=${encodeURIComponent(className)}` : "";
  return request<StudentRecord[]>(`/students${query}`);
}

export async function fetchStudent(id: string) {
  return request<StudentRecord>(`/students/${encodeURIComponent(id)}`);
}

export type CreateStudentInput = Partial<StudentRecord> & {
  name: string;
  className?: string;
  sectionId: number;
  email?: string;
  phone?: string;
  bloodGroup?: string;
};

export async function createStudent(student: CreateStudentInput) {
  return request<StudentRecord>("/students", {
    method: "POST",
    body: JSON.stringify(student),
  });
}

export interface DashboardPayload {
  scope?: "global" | "school";
  metrics: {
    school_id?: number | null;
    total_schools?: number;
    active_schools?: number;
    total_students: number;
    active_teachers: number;
    active_staff?: number;
    total_courses: number;
    total_enrollments: number;
    average_completion: number;
    active_routes: number;
    optimized_cost: number;
    optimized_distance: number;
    total_revenue?: number;
    pending_dues?: number;
    salary_expenses?: number;
  };
  course_progress: Array<{ course: string; completion: number }>;
  role_distribution: Array<{ role: string; count: number }>;
  schools?: Array<{ id: number; name: string; city?: string | null; students: number }>;
}

export async function fetchDashboard() {
  return request<DashboardPayload>("/dashboard");
}

export interface RealtimeMessage<T = unknown> {
  id?: number;
  event: string;
  channel: string;
  schoolId?: number | null;
  payload: T;
  createdAt?: string | null;
}

export function openRealtimeSocket<T = unknown>(
  channels: string[],
  onMessage: (message: RealtimeMessage<T>) => void,
  options: { schoolId?: number | null; onStatus?: (status: "connected" | "closed" | "error") => void } = {},
) {
  const token = getStoredToken();
  if (!token) return null;
  const wsUrl = new URL(API_URL.replace(/^http/, "ws") + "/realtime/ws");
  wsUrl.searchParams.set("token", token);
  if (channels.length) wsUrl.searchParams.set("channels", channels.join(","));
  if (options.schoolId) wsUrl.searchParams.set("school_id", String(options.schoolId));
  const socket = new WebSocket(wsUrl.toString());
  socket.onopen = () => options.onStatus?.("connected");
  socket.onclose = () => options.onStatus?.("closed");
  socket.onerror = () => options.onStatus?.("error");
  socket.onmessage = (event) => {
    try {
      onMessage(JSON.parse(event.data) as RealtimeMessage<T>);
    } catch {
      options.onStatus?.("error");
    }
  };
  return socket;
}

export async function fetchRealtimeEvents(params: {
  after_id?: number;
  school_id?: number;
  channels?: string;
} = {}) {
  const query = new URLSearchParams();
  Object.entries(params).forEach(([key, value]) => {
    if (value !== undefined) query.set(key, String(value));
  });
  const queryString = query.toString();
  return request<RealtimeMessage[]>(`/realtime/events${queryString ? `?${queryString}` : ""}`);
}

export async function fetchPlatformAnalytics(params: Record<string, string | number | undefined> = {}) {
  const query = new URLSearchParams();
  Object.entries(params).forEach(([key, value]) => {
    if (value !== undefined) query.set(key, String(value));
  });
  const queryString = query.toString();
  return request<Record<string, unknown>>(`/analytics/platform${queryString ? `?${queryString}` : ""}`);
}

export async function fetchOperationalAnalytics(params: Record<string, string | number | undefined> = {}) {
  const query = new URLSearchParams();
  Object.entries(params).forEach(([key, value]) => {
    if (value !== undefined) query.set(key, String(value));
  });
  const queryString = query.toString();
  return request<Record<string, unknown>>(`/analytics/operations${queryString ? `?${queryString}` : ""}`);
}

export async function fetchFinanceAnalytics(params: Record<string, string | number | undefined> = {}) {
  const query = new URLSearchParams();
  Object.entries(params).forEach(([key, value]) => {
    if (value !== undefined) query.set(key, String(value));
  });
  const queryString = query.toString();
  return request<Record<string, unknown>>(`/finance/analytics${queryString ? `?${queryString}` : ""}`);
}

export async function fetchAssetAnalytics(params: Record<string, string | number | undefined> = {}) {
  const query = new URLSearchParams();
  Object.entries(params).forEach(([key, value]) => {
    if (value !== undefined) query.set(key, String(value));
  });
  const queryString = query.toString();
  return request<Record<string, unknown>>(`/assets/analytics${queryString ? `?${queryString}` : ""}`);
}

export async function fetchAssets(params: Record<string, string | number | undefined> = {}) {
  const query = new URLSearchParams();
  Object.entries(params).forEach(([key, value]) => {
    if (value !== undefined) query.set(key, String(value));
  });
  const queryString = query.toString();
  return request<Array<Record<string, unknown>>>(`/assets${queryString ? `?${queryString}` : ""}`);
}

export interface FeeRecord {
  id: number;
  schoolId: number;
  studentId: number;
  studentName: string;
  month: string;
  amount: number;
  paidAmount: number;
  balanceAmount: number;
  status: "Paid" | "Pending" | "Partial" | "Overdue";
  rawStatus: string;
  paymentMode?: string | null;
  paidAt?: string | null;
  invoiceUrl: string;
  transactions: Array<{
    id: number;
    gateway: string;
    amount: number;
    currency: string;
    status: string;
    receiptNumber?: string | null;
    receiptUrl?: string | null;
    createdAt?: string | null;
    verifiedAt?: string | null;
  }>;
}

export async function fetchMyFees() {
  return request<FeeRecord[]>("/finance/my-fees");
}

export async function initiateFeePayment(feeId: number, amount?: number) {
  return request<{
    transaction: { id: number; gatewayOrderId: string; amount: number; currency: string };
    gatewayCheckout: { demoPaymentId: string; orderId: string; signatureMode: string };
  }>("/finance/payments/initiate", {
    method: "POST",
    body: JSON.stringify({ feeId, amount, gateway: "demo" }),
  });
}

export async function verifyFeePayment(transactionId: number, gatewayPaymentId: string) {
  return request<{ fee: FeeRecord; transaction: FeeRecord["transactions"][number] }>("/finance/payments/verify", {
    method: "POST",
    body: JSON.stringify({ transactionId, gatewayPaymentId, gatewaySignature: "demo" }),
  });
}

export function absoluteApiUrl(path: string) {
  return `${API_URL}${path}`;
}

export interface WorkspacePayload {
  role: UserRole;
  schoolId?: number | null;
  schoolName?: string | null;
  scope: "global" | "school";
  metrics: Array<{ label: string; value: string | number; tone?: "neutral" | "success" | "warning" }>;
  workflows: string[];
  automations: string[];
  notifications: Array<{
    id: number;
    audienceRole: string;
    title: string;
    body: string;
    deliveryStatus: string;
    createdAt?: string | null;
  }>;
}

export async function fetchWorkspace() {
  return request<WorkspacePayload>("/workspace");
}

export interface TransportRoute {
  id: number;
  school_id: number;
  vehicle: string;
  capacity: number;
  cost: number;
}

export interface StudentLocation {
  user_id: number;
  lat: number;
  lng: number;
  name?: string | null;
}

export interface OptimizedRoute {
  route_id: number | null;
  vehicle?: string | null;
  distance: number;
  cost: number;
  assigned_students: number[];
  ordered_stops: StudentLocation[];
}

export interface TransportOptimization {
  total_distance: number;
  total_cost: number;
  routes: OptimizedRoute[];
}

export async function fetchTransportRoutes() {
  return request<TransportRoute[]>("/transport/routes");
}

export async function fetchStudentLocations() {
  return request<StudentLocation[]>("/transport/locations");
}

export async function optimizeTransport(payload: Record<string, unknown> = {}) {
  return request<TransportOptimization>("/transport/optimize", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export async function askNlp(query: string) {
  return request<{ intent: string; entities: Record<string, string | number | null>; action: string; data: Record<string, unknown> }>("/nlp/query", {
    method: "POST",
    body: JSON.stringify({ query }),
  });
}

export async function chatWithNlp(payload: { message: string; recipientRole?: UserRole; schoolId?: number }) {
  return request<{
    intent: string;
    routedTo: UserRole;
    confidence: number;
    reply: string;
    suggestions: string[];
    data: Record<string, unknown>;
  }>("/nlp/chat", {
    method: "POST",
    body: JSON.stringify({
      message: payload.message,
      recipient_role: payload.recipientRole,
      school_id: payload.schoolId,
    }),
  });
}

export async function chatWithAssistant(payload: { message: string; task?: string; schoolId?: number }) {
  return request<{
    role: UserRole;
    intent: string;
    reply: string;
    suggestions: string[];
    data: Record<string, unknown>;
    safety: { blocked?: boolean; reason?: string; permissions?: string[] };
  }>("/ai/assistant", {
    method: "POST",
    body: JSON.stringify({
      message: payload.message,
      task: payload.task,
      school_id: payload.schoolId,
    }),
  });
}
