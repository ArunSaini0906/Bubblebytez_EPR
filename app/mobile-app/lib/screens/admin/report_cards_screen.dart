import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../../core/theme.dart';
import '../../providers/auth_provider.dart';
import '../../services/api_client.dart';

class ReportCardsScreen extends StatefulWidget {
  const ReportCardsScreen({super.key});

  @override
  State<ReportCardsScreen> createState() => _ReportCardsScreenState();
}

class _ReportCardsScreenState extends State<ReportCardsScreen> {
  final _subjectController = TextEditingController(text: 'Mathematics');
  final _examNameController = TextEditingController(text: 'Term 1 Assessment');
  List<Map<String, dynamic>> _classes = [];
  List<Map<String, dynamic>> _sections = [];
  List<Map<String, dynamic>> _students = [];
  List<Map<String, dynamic>> _cards = [];
  final Map<int, TextEditingController> _markControllers = {};
  int? _classId;
  int? _sectionId;
  int? _examId;
  bool _loading = false;
  String _status = '';

  @override
  void initState() {
    super.initState();
    _loadClasses();
  }

  @override
  void dispose() {
    _subjectController.dispose();
    _examNameController.dispose();
    for (final controller in _markControllers.values) {
      controller.dispose();
    }
    super.dispose();
  }

  String get _token => context.read<AuthProvider>().token;

  Future<void> _loadClasses() async {
    setState(() => _loading = true);
    try {
      final rows = await ApiClient.classes(_token);
      if (!mounted) return;
      setState(() {
        _classes = _maps(rows);
        _status = 'Select a class and section to enter marks.';
      });
    } catch (error) {
      _setError(error);
    } finally {
      if (mounted) setState(() => _loading = false);
    }
  }

  Future<void> _loadSections(int classId) async {
    final rows = await ApiClient.sections(_token, classId);
    if (!mounted) return;
    setState(() {
      _sections = _maps(rows);
      _students = [];
      _sectionId = null;
      _examId = null;
      _cards = [];
    });
  }

  Future<void> _loadStudents(int sectionId) async {
    final rows = await ApiClient.students(_token, sectionId: sectionId);
    if (!mounted) return;
    for (final controller in _markControllers.values) {
      controller.dispose();
    }
    _markControllers.clear();
    final students = _maps(rows);
    for (final student in students) {
      _markControllers[_int(student['id'])] = TextEditingController(text: '75');
    }
    setState(() {
      _students = students;
      _examId = null;
      _cards = [];
      _status = 'Preview totals update as marks change.';
    });
  }

  Future<void> _createExamAndSaveMarks() async {
    if (_sectionId == null || _students.isEmpty) return;
    setState(() => _loading = true);
    try {
      final exam = await ApiClient.createExam(_token, {
        'sectionId': _sectionId,
        'name': _examNameController.text.trim(),
        'term': 'term-1',
        'maxMarks': 100,
        'status': 'draft',
      });
      final examId = _int(exam['id']);
      final subject = _subjectController.text.trim();
      final marks = _students.map((student) {
        final id = _int(student['id']);
        final value = double.tryParse(_markControllers[id]?.text.trim() ?? '') ?? 0;
        return {
          'studentId': id,
          'subject': subject.isEmpty ? 'Mathematics' : subject,
          'marksObtained': value,
          'maxMarks': 100,
        };
      }).toList();
      await ApiClient.saveMarks(_token, examId, marks);
      if (!mounted) return;
      setState(() {
        _examId = examId;
        _status = 'Marks saved. Generate report cards when ready.';
      });
    } catch (error) {
      _setError(error);
    } finally {
      if (mounted) setState(() => _loading = false);
    }
  }

  Future<void> _generateReports() async {
    final examId = _examId;
    if (examId == null) return;
    setState(() => _loading = true);
    try {
      final result = await ApiClient.generateReportCards(_token, examId);
      final cards = await ApiClient.reportCards(_token, examId: examId);
      if (!mounted) return;
      setState(() {
        _cards = _maps(cards);
        _status = 'Generated ${result['generated']} published report cards.';
      });
    } catch (error) {
      _setError(error);
    } finally {
      if (mounted) setState(() => _loading = false);
    }
  }

  List<Map<String, dynamic>> _maps(List<dynamic> rows) {
    return rows.whereType<Map>().map((row) => Map<String, dynamic>.from(row)).toList();
  }

  int _int(Object? value) {
    if (value is int) return value;
    if (value is num) return value.toInt();
    return int.tryParse(value?.toString() ?? '') ?? 0;
  }

  double _markFor(int studentId) {
    return double.tryParse(_markControllers[studentId]?.text.trim() ?? '') ?? 0;
  }

  void _setError(Object error) {
    if (!mounted) return;
    setState(() => _status = error.toString().replaceFirst('Exception: ', ''));
  }

  @override
  Widget build(BuildContext context) {
    final total = _students.fold<double>(0, (sum, student) => sum + _markFor(_int(student['id'])));
    final average = _students.isEmpty ? 0 : total / _students.length;
    return RefreshIndicator(
      onRefresh: _loadClasses,
      child: ListView(
        padding: const EdgeInsets.all(16),
        children: [
          Text('Report Cards', style: Theme.of(context).textTheme.headlineSmall?.copyWith(fontWeight: FontWeight.w700)),
          const SizedBox(height: 4),
          Text(_status, style: const TextStyle(color: AppColors.muted, fontSize: 13)),
          if (_loading) const Padding(padding: EdgeInsets.symmetric(vertical: 12), child: LinearProgressIndicator(minHeight: 2)),
          const SizedBox(height: 12),
          DropdownButtonFormField<int>(
            value: _classId,
            decoration: const InputDecoration(labelText: 'Class'),
            items: _classes.map((item) => DropdownMenuItem<int>(value: _int(item['id']), child: Text('Class ${item['name']}'))).toList(),
            onChanged: (value) {
              setState(() => _classId = value);
              if (value != null) _loadSections(value);
            },
          ),
          const SizedBox(height: 12),
          DropdownButtonFormField<int>(
            value: _sectionId,
            decoration: const InputDecoration(labelText: 'Section'),
            items: _sections.map((item) => DropdownMenuItem<int>(value: _int(item['id']), child: Text('Section ${item['name']}'))).toList(),
            onChanged: (value) {
              setState(() => _sectionId = value);
              if (value != null) _loadStudents(value);
            },
          ),
          const SizedBox(height: 12),
          TextField(controller: _examNameController, decoration: const InputDecoration(labelText: 'Exam name')),
          const SizedBox(height: 12),
          TextField(controller: _subjectController, decoration: const InputDecoration(labelText: 'Subject')),
          const SizedBox(height: 16),
          Card(
            child: Padding(
              padding: const EdgeInsets.all(14),
              child: Row(
                children: [
                  Expanded(child: _Metric(label: 'Students', value: '${_students.length}')),
                  Expanded(child: _Metric(label: 'Average', value: average.toStringAsFixed(1))),
                  Expanded(child: _Metric(label: 'Grade', value: average >= 90 ? 'A+' : average >= 80 ? 'A' : average >= 70 ? 'B+' : average >= 60 ? 'B' : 'C')),
                ],
              ),
            ),
          ),
          const SizedBox(height: 8),
          ..._students.map((student) {
            final id = _int(student['id']);
            return Card(
              margin: const EdgeInsets.only(bottom: 8),
              child: ListTile(
                title: Text('${student['name']}', style: const TextStyle(fontWeight: FontWeight.w600)),
                subtitle: Text('Roll ${student['rollNo']}'),
                trailing: SizedBox(
                  width: 82,
                  child: TextField(
                    controller: _markControllers[id],
                    keyboardType: TextInputType.number,
                    textAlign: TextAlign.center,
                    decoration: const InputDecoration(isDense: true, suffixText: '/100'),
                    onChanged: (_) => setState(() {}),
                  ),
                ),
              ),
            );
          }),
          const SizedBox(height: 8),
          FilledButton.icon(
            onPressed: _loading || _students.isEmpty ? null : _createExamAndSaveMarks,
            icon: const Icon(Icons.save_outlined, size: 18),
            label: const Text('Save Marks'),
          ),
          const SizedBox(height: 8),
          FilledButton.icon(
            onPressed: _loading || _examId == null ? null : _generateReports,
            icon: const Icon(Icons.picture_as_pdf_outlined, size: 18),
            label: const Text('Generate Report Cards'),
          ),
          const SizedBox(height: 16),
          ..._cards.map((card) => Card(
                margin: const EdgeInsets.only(bottom: 8),
                child: ListTile(
                  leading: const Icon(Icons.description_outlined, color: AppColors.primary),
                  title: Text('${card['studentName'] ?? 'Student'}'),
                  subtitle: Text('Grade ${card['grade']} - ${card['percentage']}% - Rank ${card['rank'] ?? 'NA'}'),
                  trailing: const Icon(Icons.download_outlined),
                ),
              )),
        ],
      ),
    );
  }
}

class _Metric extends StatelessWidget {
  final String label;
  final String value;

  const _Metric({required this.label, required this.value});

  @override
  Widget build(BuildContext context) {
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Text(value, style: const TextStyle(fontSize: 20, fontWeight: FontWeight.w700)),
        Text(label, style: const TextStyle(color: AppColors.muted, fontSize: 11)),
      ],
    );
  }
}
