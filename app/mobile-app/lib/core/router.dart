import 'package:go_router/go_router.dart';
import '../providers/auth_provider.dart';
import '../screens/auth/login_screen.dart';
import '../screens/admin/admin_shell.dart';
import '../screens/admin/dashboard_screen.dart';
import '../screens/admin/students_screen.dart';
import '../screens/admin/teachers_screen.dart';
import '../screens/admin/staff_screen.dart';
import '../screens/admin/finance_screen.dart';
import '../screens/admin/library_screen.dart';
import '../screens/admin/transport_screen.dart';
import '../screens/admin/chatbot_screen.dart';
import '../screens/admin/report_cards_screen.dart';
import '../screens/portals/student_portal.dart';
import '../screens/portals/parent_portal.dart';
import '../screens/portals/teacher_portal.dart';

class AppRouter {
  static GoRouter router(AuthProvider auth) {
    return GoRouter(
      initialLocation: '/login',
      redirect: (context, state) {
        if (auth.restoring) return null;
        final loggedIn = auth.isLoggedIn;
        final loggingIn = state.matchedLocation == '/login';

        if (!loggedIn && !loggingIn) return '/login';
        if (loggedIn && loggingIn) {
          switch (auth.role) {
            case UserRole.admin:
            case UserRole.staff:
            case UserRole.superAdmin:
            case UserRole.librarian:
            case UserRole.accountant:
            case UserRole.hr:
            case UserRole.transportManager:
              return '/admin/dashboard';
            case UserRole.student:
              return '/portal/student';
            case UserRole.parent:
              return '/portal/parent';
            case UserRole.teacher:
              return '/portal/teacher';
            default:
              return '/admin/dashboard';
          }
        }
        return null;
      },
      routes: [
        GoRoute(path: '/login', builder: (_, __) => const LoginScreen()),

        // Admin shell with bottom nav
        ShellRoute(
          builder: (_, __, child) => AdminShell(child: child),
          routes: [
            GoRoute(path: '/admin/dashboard', builder: (_, __) => const DashboardScreen()),
            GoRoute(path: '/admin/students', builder: (_, __) => const StudentsScreen()),
            GoRoute(path: '/admin/teachers', builder: (_, __) => const TeachersScreen()),
            GoRoute(path: '/admin/staff', builder: (_, __) => const StaffScreen()),
            GoRoute(path: '/admin/finance', builder: (_, __) => const FinanceScreen()),
            GoRoute(path: '/admin/library', builder: (_, __) => const LibraryScreen()),
            GoRoute(path: '/admin/transport', builder: (_, __) => const TransportScreen()),
            GoRoute(path: '/admin/chatbot', builder: (_, __) => const ChatbotScreen()),
            GoRoute(path: '/admin/reports', builder: (_, __) => const ReportCardsScreen()),
          ],
        ),

        // Portal routes
        GoRoute(path: '/portal/student', builder: (_, __) => const StudentPortal()),
        GoRoute(path: '/portal/parent', builder: (_, __) => const ParentPortal()),
        GoRoute(path: '/portal/teacher', builder: (_, __) => const TeacherPortal()),
      ],
    );
  }
}
