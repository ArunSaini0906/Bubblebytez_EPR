import 'package:flutter/material.dart';
import 'package:provider/provider.dart';
import '../../core/theme.dart';
import '../../providers/auth_provider.dart';
import '../../services/api_client.dart';

class ParentPortal extends StatefulWidget {
  const ParentPortal({super.key});

  @override
  State<ParentPortal> createState() => _ParentPortalState();
}

class _ParentPortalState extends State<ParentPortal> {
  List<Map<String, dynamic>> _cards = [];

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
    } catch (_) {
      if (mounted) setState(() => _cards = []);
    }
  }

  @override
  Widget build(BuildContext context) {
    final auth = context.watch<AuthProvider>();
    final latest = _cards.isNotEmpty ? _cards.first : null;
    return Scaffold(
      appBar: AppBar(
        title: const Text('Parent Portal'),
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
            const SizedBox(height: 8),
            Text('Your child: ${latest?['studentName'] ?? 'Linked student'}', style: const TextStyle(color: AppColors.muted)),
            const SizedBox(height: 20),

            Card(
              child: Padding(
                padding: const EdgeInsets.all(16),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text('Child\'s Performance', style: Theme.of(context).textTheme.titleSmall?.copyWith(fontWeight: FontWeight.w600)),
                    const SizedBox(height: 16),
                    const _PerformanceRow('Attendance', 'Portal synced', AppColors.success),
                    _PerformanceRow('GPA', '${latest?['gpa'] ?? 'Pending'}', AppColors.primary),
                    _PerformanceRow('Grade', '${latest?['grade'] ?? 'Pending'}', AppColors.primary),
                    const _PerformanceRow('Assignments', '12/15 submitted', AppColors.warning),
                    const _PerformanceRow('Fee Status', 'Paid', AppColors.success),
                  ],
                ),
              ),
            ),
            const SizedBox(height: 16),

            Card(
              child: Padding(
                padding: const EdgeInsets.all(16),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text('Announcements', style: Theme.of(context).textTheme.titleSmall?.copyWith(fontWeight: FontWeight.w600)),
                    const SizedBox(height: 12),
                    ...['Parent-Teacher Meeting - Mar 20', 'Annual Day - Apr 5', 'Summer Vacation starts - May 1'].map(
                      (e) => Padding(
                        padding: const EdgeInsets.only(bottom: 10),
                        child: Row(
                          children: [
                            const Icon(Icons.circle, size: 6, color: AppColors.primary),
                            const SizedBox(width: 10),
                            Text(e, style: const TextStyle(fontSize: 13)),
                          ],
                        ),
                      ),
                    ),
                  ],
                ),
              ),
            ),
          ],
        ),
      ),
    );
  }
}

class _PerformanceRow extends StatelessWidget {
  final String label, value;
  final Color color;
  const _PerformanceRow(this.label, this.value, this.color);

  @override
  Widget build(BuildContext context) {
    return Padding(
      padding: const EdgeInsets.only(bottom: 12),
      child: Row(
        mainAxisAlignment: MainAxisAlignment.spaceBetween,
        children: [
          Text(label, style: const TextStyle(color: AppColors.muted, fontSize: 13)),
          Container(
            padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 4),
            decoration: BoxDecoration(color: color.withValues(alpha: 0.1), borderRadius: BorderRadius.circular(6)),
            child: Text(value, style: TextStyle(fontWeight: FontWeight.w600, fontSize: 12, color: color)),
          ),
        ],
      ),
    );
  }
}
