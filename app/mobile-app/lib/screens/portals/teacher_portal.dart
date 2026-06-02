import 'package:flutter/material.dart';
import 'package:go_router/go_router.dart';
import 'package:provider/provider.dart';
import '../../core/theme.dart';
import '../../providers/auth_provider.dart';

class TeacherPortal extends StatelessWidget {
  const TeacherPortal({super.key});

  @override
  Widget build(BuildContext context) {
    final auth = context.watch<AuthProvider>();
    return Scaffold(
      appBar: AppBar(
        title: const Text('Teacher Portal'),
        actions: [
          IconButton(icon: const Icon(Icons.logout), onPressed: () => auth.logout()),
        ],
      ),
      body: SingleChildScrollView(
        padding: const EdgeInsets.all(16),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Text('Welcome, ${auth.userName}', style: Theme.of(context).textTheme.headlineSmall?.copyWith(fontWeight: FontWeight.w700)),
            const SizedBox(height: 20),

            Text('Today\'s Schedule', style: Theme.of(context).textTheme.titleMedium?.copyWith(fontWeight: FontWeight.w600)),
            const SizedBox(height: 12),
            ...[
              ('8:00 AM', 'Mathematics', '10-A', AppColors.primary),
              ('9:30 AM', 'Mathematics', '11-B', const Color(0xFF8B5CF6)),
              ('11:00 AM', 'Free Period', '-', AppColors.muted),
              ('12:30 PM', 'Mathematics', '9-C', AppColors.success),
              ('2:00 PM', 'Staff Meeting', 'Hall', AppColors.warning),
            ].map((c) => Card(
              margin: const EdgeInsets.only(bottom: 8),
              child: ListTile(
                leading: Container(
                  width: 44, height: 44,
                  decoration: BoxDecoration(color: c.$4.withValues(alpha: 0.1), borderRadius: BorderRadius.circular(10)),
                  child: Center(child: Text(c.$1, style: TextStyle(fontSize: 10, fontWeight: FontWeight.w600, color: c.$4))),
                ),
                title: Text(c.$2, style: const TextStyle(fontWeight: FontWeight.w600, fontSize: 14)),
                subtitle: Text('Class: ${c.$3}', style: const TextStyle(color: AppColors.muted, fontSize: 12)),
                trailing: const Icon(Icons.chevron_right, color: AppColors.muted),
              ),
            )),

            const SizedBox(height: 24),
            Text('Quick Actions', style: Theme.of(context).textTheme.titleMedium?.copyWith(fontWeight: FontWeight.w600)),
            const SizedBox(height: 12),
            Row(
              children: [
                _ActionBtn(Icons.check_box, 'Attendance', AppColors.primary, () {}),
                const SizedBox(width: 12),
                _ActionBtn(Icons.grade, 'Grades', AppColors.success, () {}),
                const SizedBox(width: 12),
                _ActionBtn(Icons.assignment, 'Assign', AppColors.warning, () {}),
              ],
            ),
            const SizedBox(height: 12),
            Row(
              children: [
                _ActionBtn(Icons.description, 'Reports', AppColors.primary, () => context.go('/admin/reports')),
                const SizedBox(width: 12),
                _ActionBtn(Icons.auto_awesome, 'AI Help', const Color(0xFF8B5CF6), () => context.go('/admin/chatbot')),
              ],
            ),
          ],
        ),
      ),
    );
  }
}

class _ActionBtn extends StatelessWidget {
  final IconData icon;
  final String label;
  final Color color;
  final VoidCallback onTap;
  const _ActionBtn(this.icon, this.label, this.color, this.onTap);

  @override
  Widget build(BuildContext context) {
    return Expanded(
      child: GestureDetector(
        onTap: onTap,
        child: Container(
          padding: const EdgeInsets.all(16),
          decoration: BoxDecoration(color: color.withValues(alpha: 0.08), borderRadius: BorderRadius.circular(12)),
          child: Column(
            children: [
              Icon(icon, color: color, size: 28),
              const SizedBox(height: 6),
              Text(label, style: TextStyle(fontSize: 12, fontWeight: FontWeight.w600, color: color)),
            ],
          ),
        ),
      ),
    );
  }
}
