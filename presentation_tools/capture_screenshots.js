const fs = require("fs");
const path = require("path");
const { chromium, devices } = require("../app/node_modules/playwright");

const root = path.resolve(__dirname, "..");
const outDir = path.join(root, "presentation_output", "assets", "screenshots");
fs.mkdirSync(outDir, { recursive: true });

const API = "http://localhost:8000";

const users = {
  admin: { id: "2", name: "Institute Admin", email: "admin1.delhi@bubblebytez.local", role: "ADMIN", school_id: 1 },
  teacher: { id: "21", name: "Math Teacher", email: "teacher1.delhi@bubblebytez.local", role: "TEACHER", school_id: 1 },
  student: { id: "501", name: "Alex Thompson", email: "student01a01.delhi@bubblebytez.local", role: "STUDENT", school_id: 1 },
};

const dashboard = {
  scope: "school",
  metrics: {
    school_id: 1,
    total_students: 1000,
    active_teachers: 15,
    active_staff: 5,
    total_courses: 12,
    total_enrollments: 884,
    average_completion: 78,
    active_routes: 18,
    optimized_cost: 24650,
    optimized_distance: 348,
    total_revenue: 482000,
    pending_dues: 24500,
    salary_expenses: 186000,
  },
  course_progress: [
    { course: "Math", completion: 88 },
    { course: "Science", completion: 76 },
    { course: "English", completion: 82 },
    { course: "CS", completion: 70 },
  ],
  role_distribution: [
    { role: "Students", count: 1000 },
    { role: "Teachers", count: 15 },
    { role: "Staff", count: 5 },
    { role: "Parents", count: 500 },
  ],
};

const operationsAnalytics = {
  kpis: {
    totalInstitutes: 15,
    totalActiveStudents: 15000,
    totalTeachers: 225,
    activeUsers: 11820,
  },
  academicAnalytics: {
    classWiseAttendanceHistogram: [
      { class: "6-A", attendancePercent: 94, totalRecords: 120 },
      { class: "7-A", attendancePercent: 91, totalRecords: 118 },
      { class: "8-A", attendancePercent: 96, totalRecords: 121 },
      { class: "9-A", attendancePercent: 88, totalRecords: 110 },
      { class: "10-A", attendancePercent: 93, totalRecords: 117 },
    ],
    dailyAttendanceLineChart: [
      { date: "Mon", present: 920 },
      { date: "Tue", present: 945 },
      { date: "Wed", present: 938 },
      { date: "Thu", present: 960 },
      { date: "Fri", present: 952 },
    ],
    examPerformanceAnalytics: [
      { grade: "A", students: 310 },
      { grade: "B", students: 420 },
      { grade: "C", students: 210 },
      { grade: "D", students: 60 },
    ],
    subjectPerformanceCharts: [
      { subject: "Math", averagePercentage: 82 },
      { subject: "Science", averagePercentage: 78 },
      { subject: "English", averagePercentage: 86 },
      { subject: "CS", averagePercentage: 89 },
    ],
  },
  transportAnalytics: {
    busOccupancyChart: [
      { vehicle: "DL-01-B-2101", occupancyPercent: 92 },
      { vehicle: "DL-01-B-2102", occupancyPercent: 86 },
      { vehicle: "DL-01-B-2103", occupancyPercent: 78 },
    ],
  },
  libraryAnalytics: {
    mostIssuedBooks: [
      { title: "Physics", issues: 42 },
      { title: "Math", issues: 38 },
      { title: "English", issues: 31 },
    ],
  },
  systemAnalytics: {
    activeUsers: [
      { role: "ADMIN", count: 5 },
      { role: "TEACHER", count: 15 },
      { role: "STUDENT", count: 850 },
    ],
  },
};

const routes = [
  { id: 1, school_id: 1, vehicle: "DL-01-B-2101", capacity: 45, cost: 3200 },
  { id: 2, school_id: 1, vehicle: "DL-01-B-2102", capacity: 40, cost: 2900 },
  { id: 3, school_id: 1, vehicle: "DL-01-B-2103", capacity: 42, cost: 3100 },
];

const locations = [
  { user_id: 501, lat: 28.615, lng: 77.208, name: "Aanya Sharma" },
  { user_id: 502, lat: 28.622, lng: 77.214, name: "Rohan Mehta" },
  { user_id: 503, lat: 28.631, lng: 77.22, name: "Priya Patel" },
  { user_id: 504, lat: 28.608, lng: 77.199, name: "Ishan Verma" },
];

const optimization = {
  total_distance: 42.8,
  total_cost: 5136,
  routes: [
    {
      route_id: 1,
      vehicle: "DL-01-B-2101",
      distance: 18.4,
      cost: 2208,
      assigned_students: [501, 502],
      ordered_stops: locations.slice(0, 2),
    },
    {
      route_id: 2,
      vehicle: "DL-01-B-2102",
      distance: 24.4,
      cost: 2928,
      assigned_students: [503, 504],
      ordered_stops: locations.slice(2),
    },
  ],
};

async function mockApi(route) {
  const request = route.request();
  const url = new URL(request.url());
  const pathname = url.pathname;

  let body;
  if (pathname === "/dashboard") body = dashboard;
  else if (pathname === "/analytics/operations") body = operationsAnalytics;
  else if (pathname === "/transport/routes") body = routes;
  else if (pathname === "/transport/locations") body = locations;
  else if (pathname === "/transport/optimize") body = optimization;
  else if (pathname === "/ai/assistant") {
    body = {
      role: "ADMIN",
      intent: "assistant",
      reply: "Institute snapshot: attendance is healthy, pending fees need follow-up, and route occupancy is above 80%. Recommended next step: review defaulter risk and low attendance outliers.",
      suggestions: ["Open analytics", "Review finance", "Optimize transport"],
      data: {},
      safety: { blocked: false, permissions: ["dashboard:read"] },
    };
  } else if (pathname === "/nlp/chat" || pathname === "/nlp/query") {
    body = { intent: "dashboard_summary", routedTo: "ADMIN", confidence: 0.92, reply: "Dashboard summary generated.", suggestions: ["Review analytics"], data: {} };
  } else if (pathname === "/realtime/events") body = [];
  else body = {};

  await route.fulfill({
    status: 200,
    contentType: "application/json",
    body: JSON.stringify(body),
  });
}

async function capture(page, urlPath, fileName, user, options = {}) {
  await page.route(`${API}/**`, mockApi);
  await page.addInitScript((storedUser) => {
    localStorage.setItem("bubblebytez-token", "presentation-demo-token");
    localStorage.setItem("bubblebytez-user", JSON.stringify(storedUser));
    localStorage.setItem("bubblebytez-theme", JSON.stringify({ state: { theme: "light" } }));
  }, user);
  await page.goto(`http://127.0.0.1:5173${urlPath}`, { waitUntil: "networkidle" });
  await page.waitForTimeout(options.wait || 900);
  if (options.clickText) {
    const button = page.getByText(options.clickText, { exact: false }).first();
    if (await button.count()) {
      await button.click();
      await page.waitForTimeout(800);
    }
  }
  await page.screenshot({ path: path.join(outDir, fileName), fullPage: false });
}

(async () => {
  const chromePath = [
    "C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe",
    "C:\\Program Files (x86)\\Microsoft\\Edge\\Application\\msedge.exe",
  ].find((candidate) => fs.existsSync(candidate));
  const browser = await chromium.launch(chromePath ? { executablePath: chromePath } : {});

  const desktop = await browser.newPage({ viewport: { width: 1440, height: 900 }, deviceScaleFactor: 1 });
  await desktop.goto("http://127.0.0.1:5173/login", { waitUntil: "networkidle" });
  await desktop.waitForTimeout(700);
  await desktop.screenshot({ path: path.join(outDir, "web_login.png"), fullPage: false });
  await desktop.close();

  const adminPage = await browser.newPage({ viewport: { width: 1440, height: 900 }, deviceScaleFactor: 1 });
  await capture(adminPage, "/admin", "admin_dashboard.png", users.admin);
  await adminPage.close();

  const analyticsPage = await browser.newPage({ viewport: { width: 1440, height: 900 }, deviceScaleFactor: 1 });
  await capture(analyticsPage, "/admin/analytics", "analytics_dashboard.png", users.admin, { wait: 1100 });
  await analyticsPage.close();

  const financePage = await browser.newPage({ viewport: { width: 1440, height: 900 }, deviceScaleFactor: 1 });
  await capture(financePage, "/admin/finance", "finance_dashboard.png", users.admin);
  await financePage.close();

  const transportPage = await browser.newPage({ viewport: { width: 1440, height: 900 }, deviceScaleFactor: 1 });
  await capture(transportPage, "/admin/transport", "transport_optimization.png", users.admin, { clickText: "Optimize", wait: 900 });
  await transportPage.close();

  const teacherPage = await browser.newPage({ viewport: { width: 1440, height: 900 }, deviceScaleFactor: 1 });
  await capture(teacherPage, "/teacher", "teacher_dashboard.png", users.teacher);
  await teacherPage.close();

  const mobile = await browser.newPage({ ...devices["Pixel 5"], deviceScaleFactor: 1 });
  await capture(mobile, "/student", "mobile_student_portal.png", users.student);
  await mobile.close();

  await browser.close();
})();
