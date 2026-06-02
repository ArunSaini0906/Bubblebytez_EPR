import 'dart:math' as math;

import 'package:fl_chart/fl_chart.dart';
import 'package:flutter/material.dart';
import 'package:intl/intl.dart';
import 'package:provider/provider.dart';

import '../../core/theme.dart';
import '../../providers/auth_provider.dart';
import '../../services/api_client.dart';

class DashboardScreen extends StatefulWidget {
  const DashboardScreen({super.key});

  @override
  State<DashboardScreen> createState() => _DashboardScreenState();
}

class _DashboardScreenState extends State<DashboardScreen> {
  Map<String, dynamic>? _dashboard;
  Map<String, dynamic>? _operations;
  Map<String, dynamic>? _platform;
  List<dynamic> _events = const [];
  String _error = '';
  bool _loading = true;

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
      final auth = context.read<AuthProvider>();
      final token = auth.token;
      final dashboard = await ApiClient.dashboard(token);
      Map<String, dynamic>? operations;
      Map<String, dynamic>? platform;
      List<dynamic> events = const [];

      if (auth.role == UserRole.superAdmin) {
        platform = await ApiClient.platformAnalytics(token);
      } else {
        operations = await ApiClient.operationsAnalytics(token);
        events = await ApiClient.realtimeEvents(token,
            channels: 'analytics,attendance,finance,transport,library');
      }

      if (!mounted) return;
      setState(() {
        _dashboard = dashboard;
        _operations = operations;
        _platform = platform;
        _events = events;
      });
    } catch (error) {
      if (mounted) {
        setState(
            () => _error = error.toString().replaceFirst('Exception: ', ''));
      }
    } finally {
      if (mounted) setState(() => _loading = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    final role = context.watch<AuthProvider>().role;
    final isSuperAdmin = role == UserRole.superAdmin;
    final metrics = _asMap(_dashboard?['metrics']);
    final academic = _asMap(_operations?['academicAnalytics']);
    final finance = _asMap(_operations?['financialAnalytics']);
    final staff = _asMap(_operations?['staffAnalytics']);
    final transport = _asMap(_operations?['transportAnalytics']);
    final library = _asMap(_operations?['libraryAnalytics']);
    final system = _asMap(_operations?['systemAnalytics']);
    final ai = _asMap(_operations?['aiInsights']);
    final realtime = _asMap(_operations?['realTimeMonitoring']);
    final platformKpis = _asMap(_platform?['kpis']);
    final platformCharts = _asMap(_platform?['charts']);

    return RefreshIndicator(
      onRefresh: _load,
      child: SingleChildScrollView(
        physics: const AlwaysScrollableScrollPhysics(),
        padding: const EdgeInsets.all(16),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            _Header(
              loading: _loading,
              subtitle: isSuperAdmin
                  ? 'Platform visibility and institute health'
                  : 'Operational visibility, risks, and decisions',
              onRefresh: _load,
            ),
            if (_error.isNotEmpty) ...[
              const SizedBox(height: 12),
              _InlineAlert(
                icon: Icons.error_outline,
                title: 'Dashboard could not refresh',
                message: _error,
                color: AppColors.destructive,
              ),
            ],
            const SizedBox(height: 16),
            if (isSuperAdmin) ...[
              _PlatformKpis(kpis: platformKpis),
              const SizedBox(height: 16),
              _PlatformAnalytics(
                  charts: platformCharts,
                  institutes: _asList(_platform?['institutes'])),
            ] else ...[
              _AlertStrip(alerts: _asList(ai['anomalyAlerts'])),
              const SizedBox(height: 16),
              _ExecutiveKpis(metrics: metrics),
              const SizedBox(height: 16),
              _AttendanceSection(academic: academic, metrics: metrics),
              const SizedBox(height: 16),
              _FinanceSection(finance: finance, metrics: metrics),
              const SizedBox(height: 16),
              _AiInsightsSection(ai: ai),
              const SizedBox(height: 16),
              _AcademicSection(
                  academic: academic,
                  courseProgress: _asList(_dashboard?['course_progress'])),
              const SizedBox(height: 16),
              _StaffSection(staff: staff),
              const SizedBox(height: 16),
              _TransportLibrarySection(transport: transport, library: library),
              const SizedBox(height: 16),
              _RealtimeSection(
                  system: system, realtime: realtime, events: _events),
              const SizedBox(height: 16),
              _WorkflowSection(
                  actions: _asList(_operations?['workflowActions'])),
            ],
            const SizedBox(height: 24),
          ],
        ),
      ),
    );
  }
}

class _Header extends StatelessWidget {
  final bool loading;
  final String subtitle;
  final VoidCallback onRefresh;

  const _Header(
      {required this.loading, required this.subtitle, required this.onRefresh});

  @override
  Widget build(BuildContext context) {
    return Row(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Expanded(
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Text(
                'Admin Command Center',
                style: Theme.of(context)
                    .textTheme
                    .headlineSmall
                    ?.copyWith(fontWeight: FontWeight.w800),
              ),
              const SizedBox(height: 4),
              Text(
                loading ? 'Syncing live ERP signals' : subtitle,
                style: const TextStyle(color: AppColors.muted, fontSize: 13),
              ),
            ],
          ),
        ),
        IconButton.filledTonal(
          tooltip: 'Refresh dashboard',
          onPressed: onRefresh,
          icon: loading
              ? const SizedBox(
                  width: 18,
                  height: 18,
                  child: CircularProgressIndicator(strokeWidth: 2))
              : const Icon(Icons.refresh_rounded),
        ),
      ],
    );
  }
}

class _ExecutiveKpis extends StatelessWidget {
  final Map<String, dynamic> metrics;

  const _ExecutiveKpis({required this.metrics});

  @override
  Widget build(BuildContext context) {
    final kpis = [
      _KpiData(
          'Students',
          '${_int(metrics['total_students'])}',
          Icons.groups_rounded,
          AppColors.primary,
          '+6%',
          [8, 9, 11, 12, 14, 18, 20]),
      _KpiData(
          'Teachers',
          '${_int(metrics['active_teachers'])}',
          Icons.school_rounded,
          const Color(0xFF7C3AED),
          '+1',
          [1, 1, 1, 1, 1, 1, 1]),
      _KpiData(
          'Staff',
          '${_int(metrics['total_staff'])}',
          Icons.engineering_rounded,
          const Color(0xFF0891B2),
          'stable',
          [1, 1, 1, 1, 1, 1, 1]),
      _KpiData(
          'Classes',
          '${_int(metrics['active_classes'])}',
          Icons.meeting_room_rounded,
          AppColors.success,
          'active',
          [1, 1, 1, 1, 1, 1, 1]),
      _KpiData(
          'Today Fees',
          _inrCompact(metrics['fee_collection_today']),
          Icons.currency_rupee_rounded,
          AppColors.success,
          'INR',
          [2, 4, 3, 6, 9, 11, 15]),
      _KpiData(
          'Pending Fees',
          _inrCompact(metrics['pending_fee_amount'] ?? metrics['pending_dues']),
          Icons.warning_amber_rounded,
          AppColors.warning,
          'risk',
          [15, 12, 11, 10, 9, 8, 7]),
      _KpiData(
          'Attendance',
          '${_num(metrics['attendance_percentage']).toStringAsFixed(1)}%',
          Icons.fact_check_rounded,
          AppColors.primaryDark,
          '30d',
          [82, 88, 80, 95, 90, 80, 95]),
      _KpiData(
          'Routes',
          '${_int(metrics['transport_active_routes'] ?? metrics['active_routes'])}',
          Icons.route_rounded,
          const Color(0xFF0F766E),
          'live',
          [2, 2, 2, 3, 3, 3, 3]),
      _KpiData(
          'Library Issued',
          '${_int(metrics['library_issued_books'])}',
          Icons.local_library_rounded,
          const Color(0xFF9333EA),
          'active',
          [12, 18, 24, 29, 33, 36, 40]),
    ];

    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        const _SectionTitle(
            'Executive Summary', 'Live KPIs with operational trend hints'),
        const SizedBox(height: 10),
        GridView.builder(
          itemCount: kpis.length,
          shrinkWrap: true,
          physics: const NeverScrollableScrollPhysics(),
          gridDelegate: const SliverGridDelegateWithFixedCrossAxisCount(
            crossAxisCount: 2,
            mainAxisSpacing: 12,
            crossAxisSpacing: 12,
            childAspectRatio: 1.28,
          ),
          itemBuilder: (_, index) => _KpiCard(data: kpis[index]),
        ),
      ],
    );
  }
}

class _AttendanceSection extends StatelessWidget {
  final Map<String, dynamic> academic;
  final Map<String, dynamic> metrics;

  const _AttendanceSection({required this.academic, required this.metrics});

  @override
  Widget build(BuildContext context) {
    final trend = _last(_asList(academic['sectionWiseAttendanceTrends']), 14);
    final classRows = _asList(academic['classWiseAttendanceHistogram']);
    final attendance = _num(metrics['attendance_percentage']);

    return _Panel(
      title: 'Attendance & Engagement',
      subtitle: 'Class-wise patterns, anomaly windows, and low-attendance risk',
      child: Column(
        children: [
          Row(
            children: [
              Expanded(
                child: _Gauge(
                  value: attendance,
                  label: '30-day attendance',
                  color: attendance >= 90
                      ? AppColors.success
                      : attendance >= 80
                          ? AppColors.warning
                          : AppColors.destructive,
                ),
              ),
              const SizedBox(width: 14),
              Expanded(
                flex: 2,
                child: SizedBox(
                  height: 150,
                  child: _LineChart(
                    rows: trend,
                    valueKey: 'attendancePercent',
                    color: AppColors.primary,
                    maxY: 100,
                  ),
                ),
              ),
            ],
          ),
          const SizedBox(height: 14),
          ...classRows.take(3).map((row) {
            final item = _asMap(row);
            return _MetricBar(
              label: 'Class ${item['class'] ?? '-'}',
              value: _num(item['attendancePercent']),
              trailing: '${_int(item['totalRecords'])} records',
              color: AppColors.primary,
            );
          }),
        ],
      ),
    );
  }
}

class _FinanceSection extends StatelessWidget {
  final Map<String, dynamic> finance;
  final Map<String, dynamic> metrics;

  const _FinanceSection({required this.finance, required this.metrics});

  @override
  Widget build(BuildContext context) {
    final totals = _asMap(finance['totals']);
    final revenueRows = _asList(finance['revenueVsExpenseLineChart']);
    final forecast = _asList(finance['forecastGraph']);
    final collected = totals.isEmpty
        ? _num(metrics['total_revenue'])
        : _num(totals['collected']);
    final pending = totals.isEmpty
        ? _num(metrics['pending_dues'])
        : _num(totals['pendingDues']);
    final expenses = totals.isEmpty
        ? _num(metrics['salary_expenses'])
        : _num(totals['expenses']);

    return _Panel(
      title: 'Financial Analytics',
      subtitle: 'All values in Indian Rupees, with dues and forecast signals',
      child: Column(
        children: [
          Row(
            children: [
              Expanded(
                  child: _MiniMetric(
                      'Collected', _inrCompact(collected), AppColors.success)),
              const SizedBox(width: 10),
              Expanded(
                  child: _MiniMetric(
                      'Pending', _inrCompact(pending), AppColors.warning)),
              const SizedBox(width: 10),
              Expanded(
                  child: _MiniMetric(
                      'Expense', _inrCompact(expenses), AppColors.destructive)),
            ],
          ),
          const SizedBox(height: 16),
          SizedBox(
            height: 170,
            child: _MultiLineFinanceChart(rows: revenueRows),
          ),
          const SizedBox(height: 12),
          Align(
            alignment: Alignment.centerLeft,
            child: Text('AI forecast',
                style: Theme.of(context)
                    .textTheme
                    .titleSmall
                    ?.copyWith(fontWeight: FontWeight.w700)),
          ),
          const SizedBox(height: 8),
          ...forecast.take(3).map((row) {
            final item = _asMap(row);
            return _InsightRow(
              icon: Icons.trending_up_rounded,
              color: AppColors.success,
              title: '${item['month']} predicted collection',
              value: _inrCompact(item['predictedCollection']),
              subtitle:
                  '${_inrCompact(item['lowerBound'])} to ${_inrCompact(item['upperBound'])}',
            );
          }),
        ],
      ),
    );
  }
}

class _AiInsightsSection extends StatelessWidget {
  final Map<String, dynamic> ai;

  const _AiInsightsSection({required this.ai});

  @override
  Widget build(BuildContext context) {
    final risks = _asList(ai['riskScoringTable']);
    final recommendations = _asList(ai['recommendations']);

    return _Panel(
      title: 'AI / ML Decision Support',
      subtitle:
          '${ai['modelVersion'] ?? 'risk-v1'} scoring across attendance, marks, and fees',
      child: Column(
        children: [
          if (risks.isEmpty)
            const _EmptyState(
                'No active high-risk students in the selected window')
          else
            ...risks.take(5).map((row) {
              final item = _asMap(row);
              final score = _num(item['riskScore']);
              final color =
                  score >= 0.55 ? AppColors.destructive : AppColors.warning;
              return _RiskTile(
                name: '${item['student'] ?? 'Student'}',
                label: '${item['riskLabel'] ?? 'medium'} risk',
                score: score,
                color: color,
                meta:
                    'Attendance ${_num(item['attendance']).toStringAsFixed(0)}% | Marks ${_num(item['performance']).toStringAsFixed(0)}%',
              );
            }),
          const SizedBox(height: 10),
          ...recommendations.take(3).map((item) => _InsightRow(
                icon: Icons.auto_awesome_rounded,
                color: const Color(0xFF7C3AED),
                title: '$item',
                value: 'Action',
                subtitle: 'Recommended by analytics engine',
              )),
        ],
      ),
    );
  }
}

class _AcademicSection extends StatelessWidget {
  final Map<String, dynamic> academic;
  final List<dynamic> courseProgress;

  const _AcademicSection(
      {required this.academic, required this.courseProgress});

  @override
  Widget build(BuildContext context) {
    final subjects = _asList(academic['subjectPerformanceCharts']);
    final grades = _asList(academic['examPerformanceAnalytics']);
    final topClasses = _asList(academic['topPerformingClassChart']);

    return _Panel(
      title: 'Academic Analytics',
      subtitle:
          'Subject performance, completion progress, and drill-down signals',
      child: Column(
        children: [
          SizedBox(
            height: 190,
            child: subjects.isEmpty
                ? const _EmptyState('No subject marks available')
                : _BarChart(
                    rows: subjects,
                    labelKey: 'subject',
                    valueKey: 'averagePercentage',
                    color: AppColors.primary),
          ),
          const SizedBox(height: 14),
          Row(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Expanded(
                child: SizedBox(
                  height: 150,
                  child: _GradePie(rows: grades),
                ),
              ),
              const SizedBox(width: 14),
              Expanded(
                child: Column(
                  children: [
                    ...courseProgress.take(3).map((row) {
                      final item = _asMap(row);
                      return _MetricBar(
                        label: '${item['course'] ?? 'Course'}',
                        value: _num(item['completion']),
                        trailing:
                            '${_num(item['completion']).toStringAsFixed(0)}%',
                        color: AppColors.success,
                      );
                    }),
                    ...topClasses.take(2).map((row) {
                      final item = _asMap(row);
                      return _MetricBar(
                        label: 'Class ${item['class']} avg',
                        value: _num(item['averagePercentage']),
                        trailing:
                            '${_num(item['averagePercentage']).toStringAsFixed(0)}%',
                        color: const Color(0xFF7C3AED),
                      );
                    }),
                  ],
                ),
              ),
            ],
          ),
        ],
      ),
    );
  }
}

class _StaffSection extends StatelessWidget {
  final Map<String, dynamic> staff;

  const _StaffSection({required this.staff});

  @override
  Widget build(BuildContext context) {
    final workload = _asList(staff['workloadDistribution']);
    final attendance = _asList(staff['staffAttendance']);
    final totalAttendance = attendance.fold<int>(
        0, (sum, item) => sum + _int(_asMap(item)['count']));
    final present = attendance
        .where((item) => '${_asMap(item)['status']}'.toLowerCase() == 'present')
        .fold<int>(0, (sum, item) => sum + _int(_asMap(item)['count']));

    return _Panel(
      title: 'Teacher & Staff Monitoring',
      subtitle: 'Workload, staff attendance, and HR utilization',
      child: Column(
        children: [
          Row(
            children: [
              Expanded(
                  child: _MiniMetric('Staff Present',
                      '$present/$totalAttendance', AppColors.success)),
              const SizedBox(width: 10),
              Expanded(
                  child: _MiniMetric(
                      'Leave Queue',
                      '${_asList(staff['leaveAnalytics']).length}',
                      AppColors.warning)),
              const SizedBox(width: 10),
              Expanded(
                  child: _MiniMetric(
                      'Workload Items',
                      '${workload.fold<int>(0, (sum, item) => sum + _int(_asMap(item)['homeworkItems']))}',
                      AppColors.primary)),
            ],
          ),
          const SizedBox(height: 14),
          ...workload.take(4).map((row) {
            final item = _asMap(row);
            return _MetricBar(
              label: '${item['teacher'] ?? 'Teacher'}',
              value: math.min(100, _num(item['homeworkItems']) * 22),
              trailing: '${_int(item['homeworkItems'])} tasks',
              color: const Color(0xFF0891B2),
            );
          }),
        ],
      ),
    );
  }
}

class _TransportLibrarySection extends StatelessWidget {
  final Map<String, dynamic> transport;
  final Map<String, dynamic> library;

  const _TransportLibrarySection(
      {required this.transport, required this.library});

  @override
  Widget build(BuildContext context) {
    final buses = _asList(transport['busOccupancyChart']);
    final books = _asList(library['mostIssuedBooks']);
    final overdue = _asList(library['overdueAnalytics']).isEmpty
        ? 0
        : _int(_asMap(_asList(library['overdueAnalytics']).first)['count']);

    return _Panel(
      title: 'Transport & Library Utilization',
      subtitle: 'Route capacity, pickup visibility, and issued-book pressure',
      child: Column(
        children: [
          Row(
            children: [
              Expanded(
                  child: _MiniMetric(
                      'Active Routes',
                      '${_int(_asMap(transport['studentPickupTracking'])['activeRoutes'])}',
                      AppColors.primary)),
              const SizedBox(width: 10),
              Expanded(
                  child: _MiniMetric(
                      'Tracked Students',
                      '${_int(_asMap(transport['studentPickupTracking'])['trackedStudents'])}',
                      AppColors.success)),
              const SizedBox(width: 10),
              Expanded(
                  child: _MiniMetric(
                      'Overdue Books', '$overdue', AppColors.warning)),
            ],
          ),
          const SizedBox(height: 14),
          ...buses.take(3).map((row) {
            final item = _asMap(row);
            return _MetricBar(
              label: '${item['vehicle'] ?? 'Bus'}',
              value: _num(item['occupancyPercent']),
              trailing: '${_num(item['occupancyPercent']).toStringAsFixed(0)}%',
              color: const Color(0xFF0F766E),
            );
          }),
          const SizedBox(height: 8),
          ...books.take(4).map((row) {
            final item = _asMap(row);
            return _InsightRow(
              icon: Icons.menu_book_rounded,
              color: const Color(0xFF9333EA),
              title: '${item['title'] ?? 'Book'}',
              value: '${_int(item['issues'])} issues',
              subtitle: 'Most borrowed inventory',
            );
          }),
        ],
      ),
    );
  }
}

class _RealtimeSection extends StatelessWidget {
  final Map<String, dynamic> system;
  final Map<String, dynamic> realtime;
  final List<dynamic> events;

  const _RealtimeSection(
      {required this.system, required this.realtime, required this.events});

  @override
  Widget build(BuildContext context) {
    final stream = _asList(realtime['activityStream']).isNotEmpty
        ? _asList(realtime['activityStream'])
        : events;
    final users = _asList(system['activeUsers']);

    return _Panel(
      title: 'Real-Time Monitoring & Security',
      subtitle:
          'Live activity stream, usage, notification delivery, and API health',
      child: Column(
        children: [
          Row(
            children: [
              Expanded(
                  child: _MiniMetric(
                      'API Uptime',
                      '${_num(realtime['apiUptimePercent']).toStringAsFixed(2)}%',
                      AppColors.success)),
              const SizedBox(width: 10),
              Expanded(
                  child: _MiniMetric(
                      'Events', '${stream.length}', AppColors.primary)),
              const SizedBox(width: 10),
              Expanded(
                  child: _MiniMetric('Active Roles', '${users.length}',
                      const Color(0xFF7C3AED))),
            ],
          ),
          const SizedBox(height: 14),
          Wrap(
            spacing: 8,
            runSpacing: 8,
            children: users.map((row) {
              final item = _asMap(row);
              return _Pill('${item['role']}: ${item['count']}',
                  AppColors.primaryLight, AppColors.primaryDark);
            }).toList(),
          ),
          const SizedBox(height: 14),
          if (stream.isEmpty)
            const _EmptyState('No realtime events yet')
          else
            ...stream.take(5).map((row) {
              final item = _asMap(row);
              return _InsightRow(
                icon: _eventIcon('${item['channel']}'),
                color: _eventColor('${item['channel']}'),
                title: '${item['event'] ?? 'event'}'.replaceAll('.', ' '),
                value: '${item['channel'] ?? 'analytics'}',
                subtitle: '${item['createdAt'] ?? ''}',
              );
            }),
        ],
      ),
    );
  }
}

class _WorkflowSection extends StatelessWidget {
  final List<dynamic> actions;

  const _WorkflowSection({required this.actions});

  @override
  Widget build(BuildContext context) {
    return _Panel(
      title: 'Notifications & Workflow Actions',
      subtitle:
          'Actionable next steps generated from risk and utilization signals',
      child: actions.isEmpty
          ? const _EmptyState('No pending workflow actions')
          : Column(
              children: actions.map((row) {
                final item = _asMap(row);
                final priority = '${item['priority'] ?? 'Normal'}';
                final color = priority.toLowerCase() == 'high'
                    ? AppColors.destructive
                    : AppColors.primary;
                return _InsightRow(
                  icon: Icons.task_alt_rounded,
                  color: color,
                  title: '${item['title'] ?? 'Action'}',
                  value: priority,
                  subtitle:
                      '${item['owner'] ?? 'Owner'} | ${_int(item['count'])} items',
                );
              }).toList(),
            ),
    );
  }
}

class _AlertStrip extends StatelessWidget {
  final List<dynamic> alerts;

  const _AlertStrip({required this.alerts});

  @override
  Widget build(BuildContext context) {
    final visible = alerts.take(2).toList();
    if (visible.isEmpty) {
      return const _InlineAlert(
        icon: Icons.verified_rounded,
        title: 'No critical anomalies',
        message:
            'AI monitoring is active across attendance, finance, and operations.',
        color: AppColors.success,
      );
    }
    return Column(
      children: visible.map((row) {
        final item = _asMap(row);
        final severity = '${item['severity'] ?? 'warning'}';
        final color =
            severity == 'critical' ? AppColors.destructive : AppColors.warning;
        return Padding(
          padding: const EdgeInsets.only(bottom: 8),
          child: _InlineAlert(
            icon: Icons.notification_important_rounded,
            title: '${item['title'] ?? 'Anomaly detected'}',
            message: 'Severity: $severity | Value: ${item['value'] ?? '-'}',
            color: color,
          ),
        );
      }).toList(),
    );
  }
}

class _PlatformKpis extends StatelessWidget {
  final Map<String, dynamic> kpis;

  const _PlatformKpis({required this.kpis});

  @override
  Widget build(BuildContext context) {
    final items = [
      _KpiData(
          'Institutes',
          '${_int(kpis['totalInstitutes'])}',
          Icons.apartment_rounded,
          AppColors.primary,
          'active',
          [1, 2, 3, 4, 5]),
      _KpiData(
          'Students',
          '${_int(kpis['totalActiveStudents'])}',
          Icons.groups_rounded,
          AppColors.success,
          'total',
          [20, 40, 60, 80, 100]),
      _KpiData(
          'Teachers',
          '${_int(kpis['totalTeachers'])}',
          Icons.school_rounded,
          const Color(0xFF7C3AED),
          'faculty',
          [1, 2, 3, 4, 5]),
      _KpiData(
          'Staff',
          '${_int(kpis['totalStaff'])}',
          Icons.engineering_rounded,
          const Color(0xFF0891B2),
          'ops',
          [1, 2, 3, 4]),
    ];
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        const _SectionTitle('Platform Executive Summary',
            'Privacy-safe aggregate structure analytics'),
        const SizedBox(height: 10),
        GridView.builder(
          itemCount: items.length,
          shrinkWrap: true,
          physics: const NeverScrollableScrollPhysics(),
          gridDelegate: const SliverGridDelegateWithFixedCrossAxisCount(
            crossAxisCount: 2,
            mainAxisSpacing: 12,
            crossAxisSpacing: 12,
            childAspectRatio: 1.28,
          ),
          itemBuilder: (_, index) => _KpiCard(data: items[index]),
        ),
      ],
    );
  }
}

class _PlatformAnalytics extends StatelessWidget {
  final Map<String, dynamic> charts;
  final List<dynamic> institutes;

  const _PlatformAnalytics({required this.charts, required this.institutes});

  @override
  Widget build(BuildContext context) {
    final distribution = _asList(charts['studentDistributionPieChart']);
    final teacherAllocation = _asList(charts['teacherAllocationGraph']);
    return _Panel(
      title: 'Institute Drill-Down Analytics',
      subtitle:
          'Super admin view excludes private finance and student-level details',
      child: Column(
        children: [
          SizedBox(
            height: 180,
            child: _BarChart(
                rows: distribution,
                labelKey: 'name',
                valueKey: 'value',
                color: AppColors.primary),
          ),
          const SizedBox(height: 14),
          ...teacherAllocation.take(5).map((row) {
            final item = _asMap(row);
            return _MetricBar(
              label: '${item['school'] ?? 'School'}',
              value: math.min(100, _num(item['teachers']) * 20),
              trailing:
                  '${_int(item['teachers'])} teachers / ${_int(item['classes'])} classes',
              color: const Color(0xFF7C3AED),
            );
          }),
          const SizedBox(height: 8),
          ...institutes.take(5).map((row) {
            final item = _asMap(row);
            return _InsightRow(
              icon: Icons.apartment_rounded,
              color: AppColors.primary,
              title: '${item['name']}',
              value: '${_int(item['students'])} students',
              subtitle:
                  '${item['city']} | ${_int(item['staff'])} staff | ${_int(item['buses'])} buses',
            );
          }),
        ],
      ),
    );
  }
}

class _Panel extends StatelessWidget {
  final String title;
  final String subtitle;
  final Widget child;

  const _Panel(
      {required this.title, required this.subtitle, required this.child});

  @override
  Widget build(BuildContext context) {
    return Card(
      child: Padding(
        padding: const EdgeInsets.all(16),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            _SectionTitle(title, subtitle),
            const SizedBox(height: 14),
            child,
          ],
        ),
      ),
    );
  }
}

class _SectionTitle extends StatelessWidget {
  final String title;
  final String subtitle;

  const _SectionTitle(this.title, this.subtitle);

  @override
  Widget build(BuildContext context) {
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Text(title,
            style: Theme.of(context)
                .textTheme
                .titleMedium
                ?.copyWith(fontWeight: FontWeight.w800)),
        const SizedBox(height: 2),
        Text(subtitle,
            style: const TextStyle(color: AppColors.muted, fontSize: 12)),
      ],
    );
  }
}

class _KpiData {
  final String title;
  final String value;
  final IconData icon;
  final Color color;
  final String trend;
  final List<num> sparkline;

  const _KpiData(this.title, this.value, this.icon, this.color, this.trend,
      this.sparkline);
}

class _KpiCard extends StatelessWidget {
  final _KpiData data;

  const _KpiCard({required this.data});

  @override
  Widget build(BuildContext context) {
    return Card(
      child: Padding(
        padding: const EdgeInsets.all(12),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Row(
              children: [
                Container(
                  width: 34,
                  height: 34,
                  decoration: BoxDecoration(
                      color: data.color.withValues(alpha: 0.12),
                      borderRadius: BorderRadius.circular(8)),
                  child: Icon(data.icon, size: 18, color: data.color),
                ),
                const Spacer(),
                _Pill(
                    data.trend, data.color.withValues(alpha: 0.1), data.color),
              ],
            ),
            const Spacer(),
            SizedBox(
                height: 32,
                child: _Sparkline(values: data.sparkline, color: data.color)),
            const SizedBox(height: 4),
            Text(data.value,
                maxLines: 1,
                overflow: TextOverflow.ellipsis,
                style: const TextStyle(
                    fontSize: 21,
                    fontWeight: FontWeight.w800,
                    color: AppColors.foreground)),
            Text(data.title,
                maxLines: 1,
                overflow: TextOverflow.ellipsis,
                style: const TextStyle(fontSize: 11, color: AppColors.muted)),
          ],
        ),
      ),
    );
  }
}

class _Sparkline extends StatelessWidget {
  final List<num> values;
  final Color color;

  const _Sparkline({required this.values, required this.color});

  @override
  Widget build(BuildContext context) {
    final spots = _spots(values);
    return LineChart(
      LineChartData(
        lineBarsData: [
          LineChartBarData(
            spots: spots,
            isCurved: true,
            color: color,
            barWidth: 2,
            dotData: const FlDotData(show: false),
            belowBarData:
                BarAreaData(show: true, color: color.withValues(alpha: 0.08)),
          ),
        ],
        titlesData: const FlTitlesData(show: false),
        borderData: FlBorderData(show: false),
        gridData: const FlGridData(show: false),
        lineTouchData: const LineTouchData(enabled: false),
      ),
    );
  }
}

class _LineChart extends StatelessWidget {
  final List<dynamic> rows;
  final String valueKey;
  final Color color;
  final double? maxY;

  const _LineChart(
      {required this.rows,
      required this.valueKey,
      required this.color,
      this.maxY});

  @override
  Widget build(BuildContext context) {
    final values = rows.map((row) => _num(_asMap(row)[valueKey])).toList();
    if (values.isEmpty) return const _EmptyState('No trend data');
    return LineChart(
      LineChartData(
        minY: 0,
        maxY: maxY,
        lineBarsData: [
          LineChartBarData(
            spots: _spots(values),
            isCurved: true,
            color: color,
            barWidth: 3,
            dotData: const FlDotData(show: false),
            belowBarData:
                BarAreaData(show: true, color: color.withValues(alpha: 0.09)),
          ),
        ],
        borderData: FlBorderData(show: false),
        gridData: FlGridData(
            show: true,
            drawVerticalLine: false,
            horizontalInterval: maxY == 100 ? 25 : null),
        titlesData: const FlTitlesData(
          topTitles: AxisTitles(sideTitles: SideTitles(showTitles: false)),
          rightTitles: AxisTitles(sideTitles: SideTitles(showTitles: false)),
          bottomTitles: AxisTitles(sideTitles: SideTitles(showTitles: false)),
          leftTitles: AxisTitles(sideTitles: SideTitles(showTitles: false)),
        ),
      ),
    );
  }
}

class _MultiLineFinanceChart extends StatelessWidget {
  final List<dynamic> rows;

  const _MultiLineFinanceChart({required this.rows});

  @override
  Widget build(BuildContext context) {
    if (rows.isEmpty) return const _EmptyState('No finance trend data');
    final revenue = rows.map((row) => _num(_asMap(row)['revenue'])).toList();
    final expenses = rows.map((row) => _num(_asMap(row)['expenses'])).toList();
    final pending = rows.map((row) => _num(_asMap(row)['pending'])).toList();
    final maxValue = [...revenue, ...expenses, ...pending]
        .fold<double>(1, (max, value) => math.max(max, value));

    return LineChart(
      LineChartData(
        minY: 0,
        maxY: maxValue * 1.18,
        lineBarsData: [
          _financeLine(revenue, AppColors.success),
          _financeLine(expenses, AppColors.destructive),
          _financeLine(pending, AppColors.warning),
        ],
        borderData: FlBorderData(show: false),
        gridData: const FlGridData(show: true, drawVerticalLine: false),
        titlesData: const FlTitlesData(
          topTitles: AxisTitles(sideTitles: SideTitles(showTitles: false)),
          rightTitles: AxisTitles(sideTitles: SideTitles(showTitles: false)),
          bottomTitles: AxisTitles(sideTitles: SideTitles(showTitles: false)),
          leftTitles: AxisTitles(sideTitles: SideTitles(showTitles: false)),
        ),
      ),
    );
  }
}

LineChartBarData _financeLine(List<double> values, Color color) {
  return LineChartBarData(
    spots: _spots(values),
    isCurved: true,
    color: color,
    barWidth: 3,
    dotData: const FlDotData(show: false),
  );
}

class _BarChart extends StatelessWidget {
  final List<dynamic> rows;
  final String labelKey;
  final String valueKey;
  final Color color;

  const _BarChart(
      {required this.rows,
      required this.labelKey,
      required this.valueKey,
      required this.color});

  @override
  Widget build(BuildContext context) {
    final visible = rows.take(8).toList();
    if (visible.isEmpty) return const _EmptyState('No chart data');
    final maxValue = visible.fold<double>(
        1, (max, row) => math.max(max, _num(_asMap(row)[valueKey])));
    return BarChart(
      BarChartData(
        maxY: maxValue * 1.18,
        barGroups: List.generate(visible.length, (index) {
          final value = _num(_asMap(visible[index])[valueKey]);
          return BarChartGroupData(
            x: index,
            barRods: [
              BarChartRodData(
                  toY: value,
                  color: color,
                  width: 16,
                  borderRadius:
                      const BorderRadius.vertical(top: Radius.circular(5))),
            ],
          );
        }),
        borderData: FlBorderData(show: false),
        gridData: const FlGridData(show: true, drawVerticalLine: false),
        titlesData: FlTitlesData(
          topTitles:
              const AxisTitles(sideTitles: SideTitles(showTitles: false)),
          rightTitles:
              const AxisTitles(sideTitles: SideTitles(showTitles: false)),
          leftTitles:
              const AxisTitles(sideTitles: SideTitles(showTitles: false)),
          bottomTitles: AxisTitles(
            sideTitles: SideTitles(
              showTitles: true,
              getTitlesWidget: (value, _) {
                final index = value.toInt();
                if (index < 0 || index >= visible.length) {
                  return const SizedBox.shrink();
                }
                final label = '${_asMap(visible[index])[labelKey] ?? ''}';
                return Padding(
                  padding: const EdgeInsets.only(top: 6),
                  child: Text(label.length > 5 ? label.substring(0, 5) : label,
                      style:
                          const TextStyle(fontSize: 9, color: AppColors.muted)),
                );
              },
            ),
          ),
        ),
      ),
    );
  }
}

class _GradePie extends StatelessWidget {
  final List<dynamic> rows;

  const _GradePie({required this.rows});

  @override
  Widget build(BuildContext context) {
    if (rows.isEmpty) return const _EmptyState('No grade data');
    final colors = [
      AppColors.success,
      AppColors.primary,
      const Color(0xFF7C3AED),
      AppColors.warning,
      AppColors.destructive
    ];
    return PieChart(
      PieChartData(
        sectionsSpace: 2,
        centerSpaceRadius: 28,
        sections: List.generate(rows.length, (index) {
          final item = _asMap(rows[index]);
          return PieChartSectionData(
            value: _num(item['students']),
            title: '${item['grade']}',
            radius: 42,
            color: colors[index % colors.length],
            titleStyle: const TextStyle(
                color: Colors.white, fontSize: 11, fontWeight: FontWeight.w700),
          );
        }),
      ),
    );
  }
}

class _Gauge extends StatelessWidget {
  final double value;
  final String label;
  final Color color;

  const _Gauge({required this.value, required this.label, required this.color});

  @override
  Widget build(BuildContext context) {
    return Column(
      children: [
        SizedBox(
          width: 104,
          height: 104,
          child: Stack(
            alignment: Alignment.center,
            children: [
              SizedBox(
                width: 96,
                height: 96,
                child: CircularProgressIndicator(
                  value: (value / 100).clamp(0, 1).toDouble(),
                  strokeWidth: 10,
                  color: color,
                  backgroundColor: AppColors.border,
                ),
              ),
              Text('${value.toStringAsFixed(0)}%',
                  style: const TextStyle(
                      fontSize: 20, fontWeight: FontWeight.w800)),
            ],
          ),
        ),
        const SizedBox(height: 6),
        Text(label,
            textAlign: TextAlign.center,
            style: const TextStyle(fontSize: 11, color: AppColors.muted)),
      ],
    );
  }
}

class _RiskTile extends StatelessWidget {
  final String name;
  final String label;
  final double score;
  final Color color;
  final String meta;

  const _RiskTile(
      {required this.name,
      required this.label,
      required this.score,
      required this.color,
      required this.meta});

  @override
  Widget build(BuildContext context) {
    return Container(
      margin: const EdgeInsets.only(bottom: 10),
      padding: const EdgeInsets.all(12),
      decoration: BoxDecoration(
          color: color.withValues(alpha: 0.08),
          borderRadius: BorderRadius.circular(8),
          border: Border.all(color: color.withValues(alpha: 0.18))),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Row(
            children: [
              Expanded(
                  child: Text(name,
                      maxLines: 1,
                      overflow: TextOverflow.ellipsis,
                      style: const TextStyle(fontWeight: FontWeight.w700))),
              _Pill(label, color.withValues(alpha: 0.12), color),
            ],
          ),
          const SizedBox(height: 8),
          ClipRRect(
            borderRadius: BorderRadius.circular(999),
            child: LinearProgressIndicator(
                value: score.clamp(0, 1).toDouble(),
                minHeight: 7,
                color: color,
                backgroundColor: Colors.white),
          ),
          const SizedBox(height: 7),
          Text(meta,
              style: const TextStyle(fontSize: 11, color: AppColors.muted)),
        ],
      ),
    );
  }
}

class _MetricBar extends StatelessWidget {
  final String label;
  final double value;
  final String trailing;
  final Color color;

  const _MetricBar(
      {required this.label,
      required this.value,
      required this.trailing,
      required this.color});

  @override
  Widget build(BuildContext context) {
    return Padding(
      padding: const EdgeInsets.only(bottom: 10),
      child: Column(
        children: [
          Row(
            children: [
              Expanded(
                  child: Text(label,
                      maxLines: 1,
                      overflow: TextOverflow.ellipsis,
                      style: const TextStyle(
                          fontSize: 12, fontWeight: FontWeight.w600))),
              Text(trailing,
                  style: const TextStyle(fontSize: 11, color: AppColors.muted)),
            ],
          ),
          const SizedBox(height: 6),
          ClipRRect(
            borderRadius: BorderRadius.circular(999),
            child: LinearProgressIndicator(
                value: (value / 100).clamp(0, 1).toDouble(),
                minHeight: 8,
                color: color,
                backgroundColor: AppColors.inputBg),
          ),
        ],
      ),
    );
  }
}

class _MiniMetric extends StatelessWidget {
  final String label;
  final String value;
  final Color color;

  const _MiniMetric(this.label, this.value, this.color);

  @override
  Widget build(BuildContext context) {
    return Container(
      padding: const EdgeInsets.all(10),
      decoration: BoxDecoration(
          color: color.withValues(alpha: 0.08),
          borderRadius: BorderRadius.circular(8),
          border: Border.all(color: color.withValues(alpha: 0.16))),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Text(value,
              maxLines: 1,
              overflow: TextOverflow.ellipsis,
              style: TextStyle(
                  fontSize: 16, fontWeight: FontWeight.w800, color: color)),
          const SizedBox(height: 2),
          Text(label,
              maxLines: 1,
              overflow: TextOverflow.ellipsis,
              style: const TextStyle(fontSize: 10, color: AppColors.muted)),
        ],
      ),
    );
  }
}

class _InsightRow extends StatelessWidget {
  final IconData icon;
  final Color color;
  final String title;
  final String value;
  final String subtitle;

  const _InsightRow(
      {required this.icon,
      required this.color,
      required this.title,
      required this.value,
      required this.subtitle});

  @override
  Widget build(BuildContext context) {
    return Container(
      margin: const EdgeInsets.only(bottom: 10),
      child: Row(
        children: [
          Container(
            width: 38,
            height: 38,
            decoration: BoxDecoration(
                color: color.withValues(alpha: 0.1),
                borderRadius: BorderRadius.circular(8)),
            child: Icon(icon, color: color, size: 19),
          ),
          const SizedBox(width: 10),
          Expanded(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(title,
                    maxLines: 1,
                    overflow: TextOverflow.ellipsis,
                    style: const TextStyle(
                        fontSize: 12, fontWeight: FontWeight.w700)),
                Text(subtitle,
                    maxLines: 1,
                    overflow: TextOverflow.ellipsis,
                    style:
                        const TextStyle(fontSize: 10, color: AppColors.muted)),
              ],
            ),
          ),
          const SizedBox(width: 10),
          Text(value,
              style: TextStyle(
                  fontSize: 11, fontWeight: FontWeight.w800, color: color)),
        ],
      ),
    );
  }
}

class _InlineAlert extends StatelessWidget {
  final IconData icon;
  final String title;
  final String message;
  final Color color;

  const _InlineAlert(
      {required this.icon,
      required this.title,
      required this.message,
      required this.color});

  @override
  Widget build(BuildContext context) {
    return Container(
      padding: const EdgeInsets.all(12),
      decoration: BoxDecoration(
          color: color.withValues(alpha: 0.08),
          borderRadius: BorderRadius.circular(8),
          border: Border.all(color: color.withValues(alpha: 0.18))),
      child: Row(
        children: [
          Icon(icon, color: color, size: 20),
          const SizedBox(width: 10),
          Expanded(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(title,
                    style: TextStyle(
                        color: color,
                        fontWeight: FontWeight.w800,
                        fontSize: 12)),
                const SizedBox(height: 2),
                Text(message,
                    maxLines: 2,
                    overflow: TextOverflow.ellipsis,
                    style:
                        const TextStyle(color: AppColors.muted, fontSize: 11)),
              ],
            ),
          ),
        ],
      ),
    );
  }
}

class _Pill extends StatelessWidget {
  final String label;
  final Color background;
  final Color foreground;

  const _Pill(this.label, this.background, this.foreground);

  @override
  Widget build(BuildContext context) {
    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 4),
      decoration: BoxDecoration(
          color: background, borderRadius: BorderRadius.circular(999)),
      child: Text(label,
          maxLines: 1,
          overflow: TextOverflow.ellipsis,
          style: TextStyle(
              fontSize: 10, fontWeight: FontWeight.w700, color: foreground)),
    );
  }
}

class _EmptyState extends StatelessWidget {
  final String label;

  const _EmptyState(this.label);

  @override
  Widget build(BuildContext context) {
    return Center(
      child: Padding(
        padding: const EdgeInsets.all(16),
        child: Text(label,
            textAlign: TextAlign.center,
            style: const TextStyle(color: AppColors.muted, fontSize: 12)),
      ),
    );
  }
}

Map<String, dynamic> _asMap(dynamic value) {
  if (value is Map<String, dynamic>) return value;
  if (value is Map) return value.map((key, value) => MapEntry('$key', value));
  return <String, dynamic>{};
}

List<dynamic> _asList(dynamic value) => value is List ? value : const [];

List<dynamic> _last(List<dynamic> rows, int count) {
  if (rows.length <= count) return rows;
  return rows.skip(rows.length - count).toList();
}

double _num(dynamic value) {
  if (value is num) return value.toDouble();
  return double.tryParse('$value') ?? 0;
}

int _int(dynamic value) => _num(value).round();

String _inrCompact(dynamic value) {
  final amount = _num(value);
  if (amount >= 10000000) return '₹${(amount / 10000000).toStringAsFixed(1)}Cr';
  if (amount >= 100000) return '₹${(amount / 100000).toStringAsFixed(1)}L';
  if (amount >= 1000) return '₹${(amount / 1000).toStringAsFixed(1)}K';
  return NumberFormat.currency(locale: 'en_IN', symbol: '₹', decimalDigits: 0)
      .format(amount);
}

List<FlSpot> _spots(List<num> values) {
  final safe = values.isEmpty ? <num>[0, 0] : values;
  final spots = List.generate(
      safe.length, (index) => FlSpot(index.toDouble(), safe[index].toDouble()));
  if (spots.length == 1) return [spots.first, FlSpot(1, spots.first.y)];
  return spots;
}

IconData _eventIcon(String channel) {
  switch (channel) {
    case 'attendance':
      return Icons.fact_check_rounded;
    case 'finance':
    case 'payments':
      return Icons.currency_rupee_rounded;
    case 'transport':
      return Icons.directions_bus_rounded;
    case 'library':
      return Icons.local_library_rounded;
    default:
      return Icons.insights_rounded;
  }
}

Color _eventColor(String channel) {
  switch (channel) {
    case 'attendance':
      return AppColors.primary;
    case 'finance':
    case 'payments':
      return AppColors.success;
    case 'transport':
      return const Color(0xFF0F766E);
    case 'library':
      return const Color(0xFF9333EA);
    default:
      return const Color(0xFF7C3AED);
  }
}
