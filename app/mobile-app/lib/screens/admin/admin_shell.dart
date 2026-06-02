import 'package:flutter/material.dart';
import 'package:go_router/go_router.dart';
import 'package:provider/provider.dart';
import '../../core/theme.dart';
import '../../providers/auth_provider.dart';

class AdminShell extends StatefulWidget {
  final Widget child;
  const AdminShell({super.key, required this.child});

  @override
  State<AdminShell> createState() => _AdminShellState();
}

class _AdminShellState extends State<AdminShell> {
  int _currentIndex = 0;

  @override
  Widget build(BuildContext context) {
    final auth = context.watch<AuthProvider>();
    final tabs = _tabsFor(auth.role);
    final selectedIndex = _currentIndex.clamp(0, tabs.length - 1).toInt();

    return Scaffold(
      appBar: AppBar(
        title: Text(
          'Bubblebytez',
          style: Theme.of(context).textTheme.titleMedium?.copyWith(fontWeight: FontWeight.w700),
        ),
        leading: Padding(
          padding: const EdgeInsets.all(8),
          child: Container(
            decoration: BoxDecoration(
              color: AppColors.primary,
              borderRadius: BorderRadius.circular(10),
            ),
            child: Padding(
              padding: const EdgeInsets.all(4),
              child: Image.asset('assets/logo.png', fit: BoxFit.contain),
            ),
          ),
        ),
        actions: [
          IconButton(
            icon: const Badge(
              smallSize: 8,
              child: Icon(Icons.notifications_outlined),
            ),
            onPressed: () {},
          ),
          Padding(
            padding: const EdgeInsets.only(right: 12),
            child: GestureDetector(
              onTap: () => _showProfileMenu(context, auth),
              child: CircleAvatar(
                radius: 16,
                backgroundColor: AppColors.primaryLight,
                child: Text(
                  auth.userName.isNotEmpty ? auth.userName[0] : 'U',
                  style: const TextStyle(color: AppColors.primary, fontWeight: FontWeight.w600, fontSize: 14),
                ),
              ),
            ),
          ),
        ],
      ),
      body: widget.child,
      bottomNavigationBar: NavigationBar(
        selectedIndex: selectedIndex,
        onDestinationSelected: (i) {
          setState(() => _currentIndex = i);
          if (i < tabs.length - 1) {
            context.go(tabs[i].path);
          } else {
            _showMoreMenu(context, auth.role);
          }
        },
        destinations: tabs.map((t) => NavigationDestination(
          icon: Icon(t.icon),
          label: t.label,
        )).toList(),
      ),
    );
  }

  List<({String path, String label, IconData icon})> _tabsFor(UserRole? role) {
    if (role == UserRole.superAdmin) {
      return [
        (path: '/admin/dashboard', label: 'Dashboard', icon: Icons.dashboard_rounded),
        (path: '/admin/chatbot', label: 'AI', icon: Icons.chat_bubble_outline),
        (path: '/admin/more', label: 'More', icon: Icons.more_horiz_rounded),
      ];
    }
    return [
      (path: '/admin/dashboard', label: 'Dashboard', icon: Icons.dashboard_rounded),
      (path: '/admin/students', label: 'Students', icon: Icons.people_rounded),
      (path: '/admin/reports', label: 'Reports', icon: Icons.description_rounded),
      (path: '/admin/finance', label: 'Finance', icon: Icons.account_balance_wallet_rounded),
      (path: '/admin/more', label: 'More', icon: Icons.more_horiz_rounded),
    ];
  }

  void _showMoreMenu(BuildContext context, UserRole? role) {
    final superAdmin = role == UserRole.superAdmin;
    showModalBottomSheet(
      context: context,
      shape: const RoundedRectangleBorder(
        borderRadius: BorderRadius.vertical(top: Radius.circular(20)),
      ),
      builder: (_) => Padding(
        padding: const EdgeInsets.all(24),
        child: Column(
          mainAxisSize: MainAxisSize.min,
          children: [
            if (!superAdmin) _moreItem(Icons.school, 'Teachers', () { Navigator.pop(context); context.go('/admin/teachers'); }),
            if (!superAdmin) _moreItem(Icons.engineering, 'Staff', () { Navigator.pop(context); context.go('/admin/staff'); }),
            if (!superAdmin) _moreItem(Icons.directions_bus, 'Transport', () { Navigator.pop(context); context.go('/admin/transport'); }),
            if (!superAdmin) _moreItem(Icons.menu_book, 'Library', () { Navigator.pop(context); context.go('/admin/library'); }),
            _moreItem(Icons.chat_bubble_outline, 'AI Assistant', () { Navigator.pop(context); context.go('/admin/chatbot'); }),
            const SizedBox(height: 8),
          ],
        ),
      ),
    );
  }

  Widget _moreItem(IconData icon, String label, VoidCallback onTap) {
    return ListTile(
      leading: Container(
        width: 40, height: 40,
        decoration: BoxDecoration(color: AppColors.primaryLight, borderRadius: BorderRadius.circular(10)),
        child: Icon(icon, color: AppColors.primary, size: 20),
      ),
      title: Text(label, style: const TextStyle(fontWeight: FontWeight.w500)),
      trailing: const Icon(Icons.chevron_right, color: AppColors.muted),
      onTap: onTap,
    );
  }

  void _showProfileMenu(BuildContext context, AuthProvider auth) {
    showModalBottomSheet(
      context: context,
      shape: const RoundedRectangleBorder(
        borderRadius: BorderRadius.vertical(top: Radius.circular(20)),
      ),
      builder: (_) => Padding(
        padding: const EdgeInsets.all(24),
        child: Column(
          mainAxisSize: MainAxisSize.min,
          children: [
            CircleAvatar(
              radius: 32,
              backgroundColor: AppColors.primaryLight,
              child: Text(auth.userName[0], style: const TextStyle(fontSize: 24, color: AppColors.primary, fontWeight: FontWeight.w700)),
            ),
            const SizedBox(height: 12),
            Text(auth.userName, style: Theme.of(context).textTheme.titleMedium?.copyWith(fontWeight: FontWeight.w600)),
            Text(auth.email, style: const TextStyle(color: AppColors.muted, fontSize: 13)),
            const SizedBox(height: 24),
            SizedBox(
              width: double.infinity,
              child: OutlinedButton.icon(
                onPressed: () {
                  Navigator.pop(context);
                  auth.logout();
                },
                icon: const Icon(Icons.logout, size: 18),
                label: const Text('Sign Out'),
                style: OutlinedButton.styleFrom(foregroundColor: AppColors.destructive),
              ),
            ),
            const SizedBox(height: 8),
          ],
        ),
      ),
    );
  }
}
