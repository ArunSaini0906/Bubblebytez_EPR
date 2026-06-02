import 'package:flutter/material.dart';
import 'package:provider/provider.dart';
import '../../core/theme.dart';
import '../../providers/auth_provider.dart';
import '../../services/api_client.dart';

class StudentPortal extends StatefulWidget {
  const StudentPortal({super.key});

  @override
  State<StudentPortal> createState() => _StudentPortalState();
}

class _StudentPortalState extends State<StudentPortal> {
  List<Map<String, dynamic>> _cards = [];
  String _error = '';

  @override
  void initState() {
    super.initState();
    Future.microtask(_load);
  }

  Future<void> _load() async {
    try {
      final token = context.read<AuthProvider>().token;
      final rows = await ApiClient.reportCards(token);
      if (!mounted) return;
      setState(() => _cards = rows.whereType<Map>().map((row) => Map<String, dynamic>.from(row)).toList());
    } catch (error) {
      if (mounted) setState(() => _error = error.toString().replaceFirst('Exception: ', ''));
    }
  }

  @override
  Widget build(BuildContext context) {
    final auth = context.watch<AuthProvider>();
    return Scaffold(
      appBar: AppBar(
        title: const Text('Student Portal'),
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

            GridView.count(
              crossAxisCount: 2, shrinkWrap: true, physics: const NeverScrollableScrollPhysics(),
              mainAxisSpacing: 12, crossAxisSpacing: 12,
              children: const [
                _PortalCard('Attendance', '94%', Icons.check_circle, AppColors.success),
                _PortalCard('GPA', '3.8', Icons.school, AppColors.primary),
                _PortalCard('Assignments', '3 Due', Icons.assignment, AppColors.warning),
                _PortalCard('Fees', 'Paid', Icons.payment, AppColors.success),
              ],
            ),
            const SizedBox(height: 24),

            Text('Report Cards', style: Theme.of(context).textTheme.titleMedium?.copyWith(fontWeight: FontWeight.w600)),
            const SizedBox(height: 12),
            if (_error.isNotEmpty)
              Text(_error, style: const TextStyle(color: AppColors.destructive, fontSize: 12))
            else if (_cards.isEmpty)
              const Card(child: ListTile(title: Text('No published report cards yet')))
            else
              ..._cards.take(3).map(
                (card) => Card(
                  margin: const EdgeInsets.only(bottom: 8),
                  child: ListTile(
                    leading: const Icon(Icons.description_outlined, color: AppColors.primary),
                    title: Text('${card['examName'] ?? 'Exam'} - Grade ${card['grade']}'),
                    subtitle: Text('${card['percentage']}% - GPA ${card['gpa']} - Rank ${card['rank'] ?? 'NA'}'),
                  ),
                ),
              ),
            const SizedBox(height: 24),

            Text('Upcoming', style: Theme.of(context).textTheme.titleMedium?.copyWith(fontWeight: FontWeight.w600)),
            const SizedBox(height: 12),
            ...['Math Exam - Mar 15', 'Science Project Due - Mar 18', 'Sports Day - Mar 22'].map(
              (e) => Card(
                margin: const EdgeInsets.only(bottom: 8),
                child: ListTile(
                  leading: Container(
                    width: 40, height: 40,
                    decoration: BoxDecoration(color: AppColors.primaryLight, borderRadius: BorderRadius.circular(8)),
                    child: const Icon(Icons.event, color: AppColors.primary, size: 20),
                  ),
                  title: Text(e, style: const TextStyle(fontSize: 14, fontWeight: FontWeight.w500)),
                ),
              ),
            ),
          ],
        ),
      ),
    );
  }
}

class _PortalCard extends StatelessWidget {
  final String title, value;
  final IconData icon;
  final Color color;
  const _PortalCard(this.title, this.value, this.icon, this.color);

  @override
  Widget build(BuildContext context) {
    return Card(
      child: Padding(
        padding: const EdgeInsets.all(16),
        child: Column(
          mainAxisAlignment: MainAxisAlignment.center,
          children: [
            Icon(icon, size: 32, color: color),
            const SizedBox(height: 8),
            Text(value, style: const TextStyle(fontSize: 22, fontWeight: FontWeight.w700, color: AppColors.foreground)),
            Text(title, style: const TextStyle(fontSize: 12, color: AppColors.muted)),
          ],
        ),
      ),
    );
  }
}
