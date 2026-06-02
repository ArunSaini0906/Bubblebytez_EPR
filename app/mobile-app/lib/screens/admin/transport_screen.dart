import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../../core/theme.dart';
import '../../providers/auth_provider.dart';
import '../../services/api_client.dart';

class TransportScreen extends StatefulWidget {
  const TransportScreen({super.key});

  @override
  State<TransportScreen> createState() => _TransportScreenState();
}

class _TransportScreenState extends State<TransportScreen> {
  List<dynamic> _routes = [];
  Map<String, dynamic>? _optimization;
  bool _loading = true;
  bool _optimizing = false;
  String _error = '';

  @override
  void initState() {
    super.initState();
    _load();
  }

  Future<void> _load() async {
    setState(() {
      _loading = true;
      _error = '';
    });
    try {
      final token = context.read<AuthProvider>().token;
      final routes = await ApiClient.transportRoutes(token);
      if (mounted) setState(() => _routes = routes);
    } catch (error) {
      if (mounted) setState(() => _error = error.toString().replaceFirst('Exception: ', ''));
    } finally {
      if (mounted) setState(() => _loading = false);
    }
  }

  Future<void> _optimize() async {
    setState(() {
      _optimizing = true;
      _error = '';
    });
    try {
      final token = context.read<AuthProvider>().token;
      final result = await ApiClient.optimizeTransport(token, capacity: 40);
      if (mounted) setState(() => _optimization = result);
    } catch (error) {
      if (mounted) setState(() => _error = error.toString().replaceFirst('Exception: ', ''));
    } finally {
      if (mounted) setState(() => _optimizing = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    final optimizedRoutes = (_optimization?['routes'] as List<dynamic>?) ?? [];

    return RefreshIndicator(
      onRefresh: _load,
      child: ListView(
        padding: const EdgeInsets.all(16),
        children: [
          Row(
            mainAxisAlignment: MainAxisAlignment.spaceBetween,
            children: [
              Text('Transport', style: Theme.of(context).textTheme.headlineSmall?.copyWith(fontWeight: FontWeight.w700)),
              FilledButton.icon(
                onPressed: _optimizing ? null : _optimize,
                icon: const Icon(Icons.route, size: 18),
                label: Text(_optimizing ? 'Optimizing' : 'Optimize'),
              ),
            ],
          ),
          const SizedBox(height: 12),
          Row(
            children: [
              _QuickStat(Icons.directions_bus, '${_routes.length}', 'Buses', AppColors.primary),
              const SizedBox(width: 8),
              _QuickStat(Icons.route, '${optimizedRoutes.length}', 'Plans', AppColors.success),
              const SizedBox(width: 8),
              _QuickStat(Icons.payments, '₹${_optimization?['total_cost'] ?? 0}', 'Cost', AppColors.warning),
            ],
          ),
          if (_error.isNotEmpty) ...[
            const SizedBox(height: 12),
            Text(_error, style: const TextStyle(color: AppColors.destructive, fontSize: 13)),
          ],
          const SizedBox(height: 16),
          if (_loading)
            const Center(child: Padding(padding: EdgeInsets.all(32), child: CircularProgressIndicator()))
          else
            ..._routes.map((item) {
              final route = item as Map<String, dynamic>;
              return Card(
                margin: const EdgeInsets.only(bottom: 10),
                child: Padding(
                  padding: const EdgeInsets.all(16),
                  child: Row(
                    mainAxisAlignment: MainAxisAlignment.spaceBetween,
                    children: [
                      Column(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          Text('${route['vehicle']}', style: const TextStyle(fontWeight: FontWeight.w600, fontSize: 15)),
                          const SizedBox(height: 6),
                          Text('Capacity ${route['capacity']} - Base ₹${route['cost']}', style: const TextStyle(color: AppColors.muted, fontSize: 12)),
                        ],
                      ),
                      const Icon(Icons.chevron_right, color: AppColors.muted),
                    ],
                  ),
                ),
              );
            }),
          if (optimizedRoutes.isNotEmpty) ...[
            const SizedBox(height: 16),
            Text('Optimized Assignments', style: Theme.of(context).textTheme.titleSmall?.copyWith(fontWeight: FontWeight.w600)),
            const SizedBox(height: 8),
            ...optimizedRoutes.map((item) {
              final route = item as Map<String, dynamic>;
              final students = (route['assigned_students'] as List<dynamic>? ?? []).join(', ');
              return Card(
                margin: const EdgeInsets.only(bottom: 10),
                child: ListTile(
                  leading: const Icon(Icons.alt_route, color: AppColors.primary),
                  title: Text('${route['vehicle'] ?? 'Dynamic route'}'),
                  subtitle: Text('Students: ${students.isEmpty ? 'none' : students}'),
                  trailing: Text('${route['distance']} km'),
                ),
              );
            }),
          ],
        ],
      ),
    );
  }
}

class _QuickStat extends StatelessWidget {
  final IconData icon;
  final String value;
  final String label;
  final Color color;
  const _QuickStat(this.icon, this.value, this.label, this.color);

  @override
  Widget build(BuildContext context) {
    return Expanded(
      child: Container(
        padding: const EdgeInsets.all(12),
        decoration: BoxDecoration(color: color.withValues(alpha: 0.08), borderRadius: BorderRadius.circular(10)),
        child: Column(
          children: [
            Icon(icon, size: 18, color: color),
            const SizedBox(height: 4),
            Text(value, style: TextStyle(fontWeight: FontWeight.w700, color: color)),
            Text(label, style: const TextStyle(fontSize: 10, color: AppColors.muted)),
          ],
        ),
      ),
    );
  }
}
