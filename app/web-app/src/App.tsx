import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { BrowserRouter, Route, Routes, Navigate } from "react-router-dom";
import { Toaster as Sonner } from "@/components/ui/sonner";
import { Toaster } from "@/components/ui/toaster";
import { TooltipProvider } from "@/components/ui/tooltip";

import Login from "./auth/Login";
import Signup from "./auth/Signup";
import ForgotPassword from "./auth/ForgotPassword";
import ResetPassword from "./auth/ResetPassword";
import ProtectedRoute from "./auth/ProtectedRoute";
import RoleLayout from "./layouts/RoleLayout";
import { SubscriptionGuard } from "./components/SubscriptionGuard";
import { FeatureGate } from "./components/FeatureGate";
import RoleChatbot from "./pages/RoleChatbot";

// Public pages
import LandingPage from "./pages/LandingPage";
import Onboarding from "./pages/Onboarding";

// Existing pages
import Dashboard from "./pages/Dashboard";
import SuperAdminInstitutes from "./pages/SuperAdminInstitutes";
import Teachers from "./pages/Teachers";
import Staff from "./pages/Staff";
import Finance from "./pages/Finance";
import Academics from "./pages/Academics";
import Library from "./pages/Library";
import Transport from "./pages/Transport";
import Analytics from "./pages/Analytics";
import SettingsPage from "./pages/Settings";
import EnterpriseWorkspace from "./pages/EnterpriseWorkspace";

// Class-wise student browsing
import ClassList from "./pages/ClassList";
import ClassStudents from "./pages/ClassStudents";
import StudentDetail from "./pages/StudentDetail";

// Admin add forms
import AddStudent from "./pages/admin/AddStudent";
import AddTeacher from "./pages/admin/AddTeacher";
import AddStaff from "./pages/admin/AddStaff";

// Admin Finance
import FinanceHub from "./pages/admin/finance/FinanceHub";
import FeeManagement from "./pages/admin/finance/FeeManagement";
import FeeCollection from "./pages/admin/finance/FeeCollection";
import SalaryPayments from "./pages/admin/finance/SalaryPayments";
import ExpenseTracking from "./pages/admin/finance/ExpenseTracking";
import FinancialReports from "./pages/admin/finance/FinancialReports";
import Liabilities from "./pages/admin/finance/Liabilities";
import Billing from "./pages/admin/Billing";

// Teacher pages
import TeacherDashboard from "./pages/teacher/TeacherDashboard";
import TeacherClasses from "./pages/teacher/TeacherClasses";
import TeacherAttendance from "./pages/teacher/TeacherAttendance";
import TeacherAssignments from "./pages/teacher/TeacherAssignments";

// Student pages
import StudentDashboard from "./pages/student/StudentDashboard";
import StudentAttendance from "./pages/student/StudentAttendance";
import StudentHomework from "./pages/student/StudentHomework";
import StudentExams from "./pages/student/StudentExams";
import StudentResults from "./pages/student/StudentResults";
import StudentTimetable from "./pages/student/StudentTimetable";

// Staff pages
import StaffDashboard from "./pages/staff/StaffDashboard";
import StaffTransport from "./pages/staff/StaffTransport";
import StaffLogistics from "./pages/staff/StaffLogistics";
import StaffReports from "./pages/staff/StaffReports";

// Parent pages
import ParentDashboard from "./pages/parent/ParentDashboard";
import ParentAttendance from "./pages/parent/ParentAttendance";
import ParentFees from "./pages/parent/ParentFees";
import ParentResults from "./pages/parent/ParentResults";
import ParentNotifications from "./pages/parent/ParentNotifications";

import Unauthorized from "./pages/Unauthorized";
import NotFound from "./pages/NotFound";

const queryClient = new QueryClient();

const App = () => (
  <QueryClientProvider client={queryClient}>
    <TooltipProvider>
      <Toaster />
      <Sonner />
      <BrowserRouter>
        <Routes>
          {/* Public */}
          <Route path="/" element={<LandingPage />} />
          <Route path="/onboarding" element={<Onboarding />} />
          <Route path="/login" element={<Login />} />
          <Route path="/signup" element={<Signup />} />
          <Route path="/forgot-password" element={<ForgotPassword />} />
          <Route path="/reset-password" element={<ResetPassword />} />
          <Route path="/unauthorized" element={<Unauthorized />} />

          <Route element={<ProtectedRoute allowedRoles={["ADMIN", "PRINCIPAL", "MANAGEMENT", "TEACHER", "ACCOUNTANT", "HR", "STUDENT", "STAFF", "TRANSPORT_MANAGER", "BUS_OPERATOR", "PARENT", "LIBRARIAN", "SECURITY_GUARD"]} />}>
            <Route element={<RoleLayout />}>
              <Route path="/chatbot" element={<RoleChatbot />} />
            </Route>
          </Route>

          {/* Super admin platform portal */}
          <Route element={<ProtectedRoute allowedRoles={["SUPER_ADMIN"]} />}>
            <Route element={<RoleLayout />}>
              <Route path="/super-admin" element={<Navigate to="/super-admin/institutes" replace />} />
              <Route path="/super-admin/institutes" element={<SuperAdminInstitutes />} />
            </Route>
          </Route>

          {/* Enterprise role dashboards */}
          <Route element={<ProtectedRoute allowedRoles={["PRINCIPAL", "MANAGEMENT", "ACCOUNTANT", "HR", "LIBRARIAN", "TRANSPORT_MANAGER", "SECURITY_GUARD"]} />}>
            <Route element={<RoleLayout />}>
              <Route path="/principal" element={<EnterpriseWorkspace />} />
              <Route path="/management" element={<EnterpriseWorkspace />} />
              <Route path="/accountant" element={<EnterpriseWorkspace />} />
              <Route path="/hr" element={<EnterpriseWorkspace />} />
              <Route path="/librarian" element={<EnterpriseWorkspace />} />
              <Route path="/transport-manager" element={<EnterpriseWorkspace />} />
              <Route path="/security" element={<EnterpriseWorkspace />} />
            </Route>
          </Route>

          {/* Shared library route */}
          <Route element={<ProtectedRoute allowedRoles={["ADMIN", "LIBRARIAN"]} />}>
            <Route element={<RoleLayout />}>
              <Route path="/admin/library" element={<SubscriptionGuard><FeatureGate feature="library"><Library /></FeatureGate></SubscriptionGuard>} />
            </Route>
          </Route>

          {/* Shared academic monitoring routes */}
          <Route element={<ProtectedRoute allowedRoles={["ADMIN", "PRINCIPAL", "MANAGEMENT"]} />}>
            <Route element={<RoleLayout />}>
              <Route path="/admin/students" element={<SubscriptionGuard><ClassList /></SubscriptionGuard>} />
              <Route path="/admin/students/class/:className" element={<SubscriptionGuard><ClassStudents /></SubscriptionGuard>} />
              <Route path="/admin/students/detail/:studentId" element={<SubscriptionGuard><StudentDetail /></SubscriptionGuard>} />
              <Route path="/admin/teachers" element={<SubscriptionGuard><Teachers /></SubscriptionGuard>} />
              <Route path="/admin/analytics" element={<SubscriptionGuard><FeatureGate feature="analytics"><Analytics /></FeatureGate></SubscriptionGuard>} />
            </Route>
          </Route>

          {/* Shared finance routes */}
          <Route element={<ProtectedRoute allowedRoles={["ADMIN", "ACCOUNTANT", "PRINCIPAL", "MANAGEMENT"]} />}>
            <Route element={<RoleLayout />}>
              <Route path="/admin/finance" element={<SubscriptionGuard><FeatureGate feature="finance"><FinanceHub /></FeatureGate></SubscriptionGuard>} />
              <Route path="/admin/finance/fees" element={<SubscriptionGuard><FeatureGate feature="finance"><FeeManagement /></FeatureGate></SubscriptionGuard>} />
              <Route path="/admin/finance/collection" element={<SubscriptionGuard><FeatureGate feature="finance"><FeeCollection /></FeatureGate></SubscriptionGuard>} />
              <Route path="/admin/finance/salaries" element={<SubscriptionGuard><FeatureGate feature="finance"><SalaryPayments /></FeatureGate></SubscriptionGuard>} />
              <Route path="/admin/finance/expenses" element={<SubscriptionGuard><FeatureGate feature="finance"><ExpenseTracking /></FeatureGate></SubscriptionGuard>} />
              <Route path="/admin/finance/reports" element={<SubscriptionGuard><FeatureGate feature="finance"><FinancialReports /></FeatureGate></SubscriptionGuard>} />
            </Route>
          </Route>

          {/* Shared staff and transport operations */}
          <Route element={<ProtectedRoute allowedRoles={["ADMIN", "HR", "PRINCIPAL"]} />}>
            <Route element={<RoleLayout />}>
              <Route path="/admin/staff" element={<SubscriptionGuard><Staff /></SubscriptionGuard>} />
            </Route>
          </Route>
          <Route element={<ProtectedRoute allowedRoles={["ADMIN", "TRANSPORT_MANAGER"]} />}>
            <Route element={<RoleLayout />}>
              <Route path="/admin/transport" element={<SubscriptionGuard><Transport /></SubscriptionGuard>} />
            </Route>
          </Route>

          {/* Admin routes */}
          <Route element={<ProtectedRoute allowedRoles={["ADMIN"]} />}>
            <Route element={<RoleLayout />}>
              <Route path="/admin" element={<SubscriptionGuard><Dashboard /></SubscriptionGuard>} />
              <Route path="/admin/students" element={<SubscriptionGuard><ClassList /></SubscriptionGuard>} />
              <Route path="/admin/students/class/:className" element={<SubscriptionGuard><ClassStudents /></SubscriptionGuard>} />
              <Route path="/admin/students/detail/:studentId" element={<SubscriptionGuard><StudentDetail /></SubscriptionGuard>} />
              <Route path="/admin/students/new" element={<SubscriptionGuard><AddStudent /></SubscriptionGuard>} />
              <Route path="/admin/teachers" element={<SubscriptionGuard><Teachers /></SubscriptionGuard>} />
              <Route path="/admin/teachers/new" element={<SubscriptionGuard><AddTeacher /></SubscriptionGuard>} />
              <Route path="/admin/staff" element={<SubscriptionGuard><Staff /></SubscriptionGuard>} />
              <Route path="/admin/staff/new" element={<SubscriptionGuard><AddStaff /></SubscriptionGuard>} />
              <Route path="/admin/finance" element={<SubscriptionGuard><FeatureGate feature="finance"><FinanceHub /></FeatureGate></SubscriptionGuard>} />
              <Route path="/admin/finance/fees" element={<SubscriptionGuard><FeatureGate feature="finance"><FeeManagement /></FeatureGate></SubscriptionGuard>} />
              <Route path="/admin/finance/collection" element={<SubscriptionGuard><FeatureGate feature="finance"><FeeCollection /></FeatureGate></SubscriptionGuard>} />
              <Route path="/admin/finance/salaries" element={<SubscriptionGuard><FeatureGate feature="finance"><SalaryPayments /></FeatureGate></SubscriptionGuard>} />
              <Route path="/admin/finance/expenses" element={<SubscriptionGuard><FeatureGate feature="finance"><ExpenseTracking /></FeatureGate></SubscriptionGuard>} />
              <Route path="/admin/finance/reports" element={<SubscriptionGuard><FeatureGate feature="finance"><FinancialReports /></FeatureGate></SubscriptionGuard>} />
              <Route path="/admin/liabilities" element={<SubscriptionGuard><FeatureGate feature="finance"><Liabilities /></FeatureGate></SubscriptionGuard>} />
              <Route path="/admin/academics" element={<SubscriptionGuard><Academics /></SubscriptionGuard>} />
              <Route path="/admin/transport" element={<SubscriptionGuard><Transport /></SubscriptionGuard>} />
              <Route path="/admin/analytics" element={<SubscriptionGuard><FeatureGate feature="analytics"><Analytics /></FeatureGate></SubscriptionGuard>} />
              <Route path="/admin/settings" element={<SubscriptionGuard><SettingsPage /></SubscriptionGuard>} />
              <Route path="/admin/billing" element={<Billing />} />
            </Route>
          </Route>

          {/* Teacher routes */}
          <Route element={<ProtectedRoute allowedRoles={["TEACHER"]} />}>
            <Route element={<RoleLayout />}>
              <Route path="/teacher" element={<TeacherDashboard />} />
              <Route path="/teacher/classes" element={<TeacherClasses />} />
              <Route path="/teacher/attendance" element={<TeacherAttendance />} />
              <Route path="/teacher/assignments" element={<FeatureGate feature="assignments"><TeacherAssignments /></FeatureGate>} />
              <Route path="/teacher/students" element={<ClassList />} />
              <Route path="/teacher/students/class/:className" element={<ClassStudents />} />
              <Route path="/teacher/students/detail/:studentId" element={<StudentDetail />} />
            </Route>
          </Route>

          {/* Student routes */}
          <Route element={<ProtectedRoute allowedRoles={["STUDENT"]} />}>
            <Route element={<RoleLayout />}>
              <Route path="/student" element={<StudentDashboard />} />
              <Route path="/student/attendance" element={<StudentAttendance />} />
              <Route path="/student/homework" element={<StudentHomework />} />
              <Route path="/student/exams" element={<FeatureGate feature="exams"><StudentExams /></FeatureGate>} />
              <Route path="/student/results" element={<StudentResults />} />
              <Route path="/student/timetable" element={<StudentTimetable />} />
            </Route>
          </Route>

          {/* Staff routes */}
          <Route element={<ProtectedRoute allowedRoles={["STAFF", "BUS_OPERATOR", "HR", "ACCOUNTANT", "TRANSPORT_MANAGER", "SECURITY_GUARD"]} />}>
            <Route element={<RoleLayout />}>
              <Route path="/staff" element={<StaffDashboard />} />
              <Route path="/staff/transport" element={<StaffTransport />} />
              <Route path="/staff/logistics" element={<StaffLogistics />} />
              <Route path="/staff/reports" element={<StaffReports />} />
            </Route>
          </Route>

          {/* Parent routes */}
          <Route element={<ProtectedRoute allowedRoles={["PARENT"]} />}>
            <Route element={<RoleLayout />}>
              <Route path="/parent" element={<ParentDashboard />} />
              <Route path="/parent/attendance" element={<ParentAttendance />} />
              <Route path="/parent/fees" element={<ParentFees />} />
              <Route path="/parent/results" element={<ParentResults />} />
              <Route path="/parent/notifications" element={<ParentNotifications />} />
            </Route>
          </Route>

          <Route path="*" element={<NotFound />} />
        </Routes>
      </BrowserRouter>
    </TooltipProvider>
  </QueryClientProvider>
);

export default App;
