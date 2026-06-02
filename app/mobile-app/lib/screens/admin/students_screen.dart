import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../../core/theme.dart';
import '../../providers/auth_provider.dart';
import '../../services/api_client.dart';

class StudentsScreen extends StatefulWidget {
  const StudentsScreen({super.key});

  @override
  State<StudentsScreen> createState() => _StudentsScreenState();
}

class _StudentsScreenState extends State<StudentsScreen> {
  static const _bloodGroups = ['A+', 'A-', 'B+', 'B-', 'AB+', 'AB-', 'O+', 'O-'];

  final _searchController = TextEditingController();
  List<Map<String, dynamic>> _classes = [];
  final Map<int, List<Map<String, dynamic>>> _sectionsByClass = {};
  final Map<int, List<Map<String, dynamic>>> _studentsBySection = {};
  final Set<int> _loadingSections = {};
  final Set<int> _loadingStudents = {};
  bool _loadingClasses = true;
  String _query = '';
  String _token = '';
  String? _error;

  @override
  void initState() {
    super.initState();
    _searchController.addListener(() {
      setState(() => _query = _searchController.text.trim().toLowerCase());
    });
  }

  @override
  void didChangeDependencies() {
    super.didChangeDependencies();
    final token = context.watch<AuthProvider>().token;
    if (token != _token) {
      _token = token;
      _loadClasses();
    }
  }

  @override
  void dispose() {
    _searchController.dispose();
    super.dispose();
  }

  Future<void> _loadClasses() async {
    if (_token.isEmpty) return;
    setState(() {
      _loadingClasses = true;
      _error = null;
    });
    try {
      final rows = await ApiClient.classes(_token);
      if (!mounted) return;
      setState(() => _classes = _asMaps(rows));
    } catch (error) {
      if (!mounted) return;
      setState(() => _error = error.toString().replaceFirst('Exception: ', ''));
    } finally {
      if (mounted) setState(() => _loadingClasses = false);
    }
  }

  Future<void> _loadSections(int classId) async {
    if (_sectionsByClass.containsKey(classId) || _loadingSections.contains(classId)) return;
    setState(() => _loadingSections.add(classId));
    try {
      final rows = await ApiClient.sections(_token, classId);
      if (!mounted) return;
      setState(() => _sectionsByClass[classId] = _asMaps(rows));
    } catch (error) {
      _showError(error);
    } finally {
      if (mounted) setState(() => _loadingSections.remove(classId));
    }
  }

  Future<void> _loadStudents(int sectionId, {bool force = false}) async {
    if (!force && (_studentsBySection.containsKey(sectionId) || _loadingStudents.contains(sectionId))) return;
    setState(() => _loadingStudents.add(sectionId));
    try {
      final rows = await ApiClient.students(_token, sectionId: sectionId);
      if (!mounted) return;
      setState(() => _studentsBySection[sectionId] = _asMaps(rows));
    } catch (error) {
      _showError(error);
    } finally {
      if (mounted) setState(() => _loadingStudents.remove(sectionId));
    }
  }

  List<Map<String, dynamic>> _asMaps(List<dynamic> rows) {
    return rows.whereType<Map>().map((row) => Map<String, dynamic>.from(row)).toList();
  }

  int _intValue(Object? value) {
    if (value is int) return value;
    if (value is num) return value.toInt();
    return int.tryParse(value?.toString() ?? '') ?? 0;
  }

  String _text(Map<String, dynamic> row, String key, [String fallback = '']) {
    final value = row[key];
    if (value == null) return fallback;
    return value.toString();
  }

  List<Map<String, dynamic>> _filteredStudents(int sectionId) {
    final students = _studentsBySection[sectionId] ?? [];
    if (_query.isEmpty) return students;
    return students.where((student) {
      final haystack = [
        _text(student, 'name'),
        _text(student, 'studentId'),
        _text(student, 'email'),
        _text(student, 'bloodGroup'),
      ].join(' ').toLowerCase();
      return haystack.contains(_query);
    }).toList();
  }

  Future<void> _openAddStudentSheet() async {
    if (_classes.isEmpty) {
      await _loadClasses();
    }
    if (!mounted) return;

    final formKey = GlobalKey<FormState>();
    final nameController = TextEditingController();
    final emailController = TextEditingController();
    final phoneController = TextEditingController();
    final parentNameController = TextEditingController();
    final parentPhoneController = TextEditingController();
    final addressController = TextEditingController();
    int? selectedClassId;
    int? selectedSectionId;
    String? selectedBloodGroup;
    bool saving = false;

    await showModalBottomSheet<void>(
      context: context,
      isScrollControlled: true,
      backgroundColor: AppColors.surface,
      shape: const RoundedRectangleBorder(
        borderRadius: BorderRadius.vertical(top: Radius.circular(16)),
      ),
      builder: (sheetContext) {
        return StatefulBuilder(
          builder: (context, setSheetState) {
            final sections = selectedClassId == null ? <Map<String, dynamic>>[] : (_sectionsByClass[selectedClassId] ?? []);
            return SafeArea(
              child: Padding(
                padding: EdgeInsets.fromLTRB(16, 16, 16, MediaQuery.of(context).viewInsets.bottom + 16),
                child: SingleChildScrollView(
                  child: Form(
                    key: formKey,
                    child: Column(
                      mainAxisSize: MainAxisSize.min,
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        Row(
                          children: [
                            Expanded(
                              child: Text(
                                'Add Student',
                                style: Theme.of(context).textTheme.titleLarge?.copyWith(fontWeight: FontWeight.w700),
                              ),
                            ),
                            IconButton(
                              tooltip: 'Close',
                              onPressed: saving ? null : () => Navigator.pop(sheetContext),
                              icon: const Icon(Icons.close),
                            ),
                          ],
                        ),
                        const SizedBox(height: 12),
                        TextFormField(
                          controller: nameController,
                          decoration: const InputDecoration(labelText: 'Full name'),
                          validator: (value) => value == null || value.trim().isEmpty ? 'Name is required' : null,
                        ),
                        const SizedBox(height: 12),
                        TextFormField(
                          controller: emailController,
                          decoration: const InputDecoration(labelText: 'Email'),
                          keyboardType: TextInputType.emailAddress,
                        ),
                        const SizedBox(height: 12),
                        TextFormField(
                          controller: phoneController,
                          decoration: const InputDecoration(labelText: 'Phone'),
                          keyboardType: TextInputType.phone,
                        ),
                        const SizedBox(height: 12),
                        DropdownButtonFormField<int>(
                          initialValue: selectedClassId,
                          decoration: const InputDecoration(labelText: 'Class'),
                          items: _classes.map((classRow) {
                            final id = _intValue(classRow['id']);
                            return DropdownMenuItem<int>(
                              value: id,
                              child: Text(_text(classRow, 'name', 'Class $id')),
                            );
                          }).toList(),
                          validator: (value) => value == null ? 'Class is required' : null,
                          onChanged: saving
                              ? null
                              : (value) async {
                                  setSheetState(() {
                                    selectedClassId = value;
                                    selectedSectionId = null;
                                  });
                                  if (value != null) {
                                    await _loadSections(value);
                                    if (mounted) setSheetState(() {});
                                  }
                                },
                        ),
                        const SizedBox(height: 12),
                        DropdownButtonFormField<int>(
                          initialValue: selectedSectionId,
                          decoration: const InputDecoration(labelText: 'Section'),
                          items: sections.map((sectionRow) {
                            final id = _intValue(sectionRow['id']);
                            return DropdownMenuItem<int>(
                              value: id,
                              child: Text('Section ${_text(sectionRow, 'name', id.toString())}'),
                            );
                          }).toList(),
                          validator: (value) => value == null ? 'Section is required' : null,
                          onChanged: saving ? null : (value) => setSheetState(() => selectedSectionId = value),
                        ),
                        const SizedBox(height: 12),
                        DropdownButtonFormField<String>(
                          initialValue: selectedBloodGroup,
                          decoration: const InputDecoration(labelText: 'Blood group'),
                          items: _bloodGroups.map((group) => DropdownMenuItem(value: group, child: Text(group))).toList(),
                          validator: (value) => value == null ? 'Blood group is required' : null,
                          onChanged: saving ? null : (value) => setSheetState(() => selectedBloodGroup = value),
                        ),
                        const SizedBox(height: 12),
                        TextFormField(
                          controller: parentNameController,
                          decoration: const InputDecoration(labelText: 'Parent name'),
                        ),
                        const SizedBox(height: 12),
                        TextFormField(
                          controller: parentPhoneController,
                          decoration: const InputDecoration(labelText: 'Parent phone'),
                          keyboardType: TextInputType.phone,
                        ),
                        const SizedBox(height: 12),
                        TextFormField(
                          controller: addressController,
                          decoration: const InputDecoration(labelText: 'Address'),
                          minLines: 2,
                          maxLines: 3,
                        ),
                        const SizedBox(height: 16),
                        SizedBox(
                          width: double.infinity,
                          child: FilledButton.icon(
                            onPressed: saving
                                ? null
                                : () async {
                                    if (!(formKey.currentState?.validate() ?? false)) return;
                                    final navigator = Navigator.of(sheetContext);
                                    final messenger = ScaffoldMessenger.of(context);
                                    setSheetState(() => saving = true);
                                    try {
                                      await ApiClient.createStudent(_token, {
                                        'name': nameController.text.trim(),
                                        if (emailController.text.trim().isNotEmpty) 'email': emailController.text.trim(),
                                        if (phoneController.text.trim().isNotEmpty) 'phone': phoneController.text.trim(),
                                        'sectionId': selectedSectionId,
                                        'bloodGroup': selectedBloodGroup,
                                        if (parentNameController.text.trim().isNotEmpty) 'parentName': parentNameController.text.trim(),
                                        if (parentPhoneController.text.trim().isNotEmpty) 'parentPhone': parentPhoneController.text.trim(),
                                        if (addressController.text.trim().isNotEmpty) 'address': addressController.text.trim(),
                                      });
                                      if (!mounted) return;
                                      await _loadStudents(selectedSectionId!, force: true);
                                      if (!mounted) return;
                                      navigator.pop();
                                      messenger.showSnackBar(const SnackBar(content: Text('Student added')));
                                    } catch (error) {
                                      _showError(error);
                                    } finally {
                                      if (mounted) setSheetState(() => saving = false);
                                    }
                                  },
                            icon: saving
                                ? const SizedBox(
                                    height: 18,
                                    width: 18,
                                    child: CircularProgressIndicator(strokeWidth: 2),
                                  )
                                : const Icon(Icons.save_outlined, size: 18),
                            label: Text(saving ? 'Saving...' : 'Save student'),
                          ),
                        ),
                      ],
                    ),
                  ),
                ),
              ),
            );
          },
        );
      },
    );

    nameController.dispose();
    emailController.dispose();
    phoneController.dispose();
    parentNameController.dispose();
    parentPhoneController.dispose();
    addressController.dispose();
  }

  void _showError(Object error) {
    if (!mounted) return;
    final message = error.toString().replaceFirst('Exception: ', '');
    ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text(message)));
  }

  @override
  Widget build(BuildContext context) {
    return Column(
      children: [
        Padding(
          padding: const EdgeInsets.all(16),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Row(
                children: [
                  Expanded(
                    child: Text(
                      'Students',
                      style: Theme.of(context).textTheme.headlineSmall?.copyWith(fontWeight: FontWeight.w700),
                    ),
                  ),
                  IconButton.filled(
                    tooltip: 'Refresh',
                    onPressed: _loadingClasses ? null : _loadClasses,
                    icon: const Icon(Icons.refresh, size: 20),
                  ),
                  const SizedBox(width: 8),
                  FilledButton.icon(
                    onPressed: _loadingClasses ? null : _openAddStudentSheet,
                    icon: const Icon(Icons.add, size: 18),
                    label: const Text('Add'),
                  ),
                ],
              ),
              const SizedBox(height: 12),
              TextField(
                controller: _searchController,
                decoration: const InputDecoration(
                  hintText: 'Search loaded students...',
                  prefixIcon: Icon(Icons.search, size: 20),
                ),
              ),
            ],
          ),
        ),
        Expanded(child: _buildBody()),
      ],
    );
  }

  Widget _buildBody() {
    if (_loadingClasses) {
      return const Center(child: CircularProgressIndicator());
    }
    if (_error != null) {
      return _EmptyState(
        icon: Icons.cloud_off_outlined,
        title: _error!,
        actionLabel: 'Try again',
        onAction: _loadClasses,
      );
    }
    if (_classes.isEmpty) {
      return _EmptyState(
        icon: Icons.school_outlined,
        title: 'No classes configured',
        actionLabel: 'Refresh',
        onAction: _loadClasses,
      );
    }
    return RefreshIndicator(
      onRefresh: _loadClasses,
      child: ListView.separated(
        padding: const EdgeInsets.fromLTRB(16, 0, 16, 16),
        itemCount: _classes.length,
        separatorBuilder: (_, __) => const SizedBox(height: 8),
        itemBuilder: (context, index) {
          final classRow = _classes[index];
          final classId = _intValue(classRow['id']);
          final sections = _sectionsByClass[classId] ?? [];
          final isLoadingSections = _loadingSections.contains(classId);
          return Card(
            shape: RoundedRectangleBorder(
              borderRadius: BorderRadius.circular(8),
              side: const BorderSide(color: AppColors.border),
            ),
            child: ExpansionTile(
              onExpansionChanged: (expanded) {
                if (expanded) _loadSections(classId);
              },
              leading: const CircleAvatar(
                backgroundColor: AppColors.primaryLight,
                child: Icon(Icons.class_outlined, color: AppColors.primary, size: 20),
              ),
              title: Text('Class ${_text(classRow, 'name', classId.toString())}', style: const TextStyle(fontWeight: FontWeight.w700)),
              subtitle: Text(
                '${_text(classRow, 'totalStudents', '0')} students - ${_text(classRow, 'classTeacher', 'Unassigned')}',
                maxLines: 1,
                overflow: TextOverflow.ellipsis,
                style: const TextStyle(color: AppColors.muted, fontSize: 12),
              ),
              children: [
                if (isLoadingSections)
                  const Padding(
                    padding: EdgeInsets.all(16),
                    child: LinearProgressIndicator(minHeight: 2),
                  )
                else if (sections.isEmpty)
                  const Padding(
                    padding: EdgeInsets.all(16),
                    child: Text('No sections configured', style: TextStyle(color: AppColors.muted)),
                  )
                else
                  ...sections.map(_buildSectionTile),
              ],
            ),
          );
        },
      ),
    );
  }

  Widget _buildSectionTile(Map<String, dynamic> sectionRow) {
    final sectionId = _intValue(sectionRow['id']);
    final students = _filteredStudents(sectionId);
    final isLoadingStudents = _loadingStudents.contains(sectionId);
    return Padding(
      padding: const EdgeInsets.only(left: 8, right: 8, bottom: 8),
      child: DecoratedBox(
        decoration: BoxDecoration(
          border: Border.all(color: AppColors.border),
          borderRadius: BorderRadius.circular(8),
        ),
        child: ExpansionTile(
          onExpansionChanged: (expanded) {
            if (expanded) _loadStudents(sectionId);
          },
          leading: const Icon(Icons.view_list_outlined, color: AppColors.primary),
          title: Text('Section ${_text(sectionRow, 'name', sectionId.toString())}', style: const TextStyle(fontWeight: FontWeight.w600)),
          subtitle: Text('${_text(sectionRow, 'totalStudents', '0')} students', style: const TextStyle(color: AppColors.muted, fontSize: 12)),
          children: [
            if (isLoadingStudents)
              const Padding(
                padding: EdgeInsets.all(16),
                child: LinearProgressIndicator(minHeight: 2),
              )
            else if (students.isEmpty)
              const Padding(
                padding: EdgeInsets.all(16),
                child: Text('No loaded students match this view', style: TextStyle(color: AppColors.muted)),
              )
            else
              ...students.map((student) => _StudentTile(student: student)),
          ],
        ),
      ),
    );
  }
}

class _StudentTile extends StatelessWidget {
  final Map<String, dynamic> student;

  const _StudentTile({required this.student});

  String _text(String key, [String fallback = '']) {
    final value = student[key];
    if (value == null) return fallback;
    return value.toString();
  }

  @override
  Widget build(BuildContext context) {
    final name = _text('name', 'Unnamed Student');
    final status = _text('status', 'Active');
    final fees = _text('fees', _text('feesStatus', 'Pending'));
    final bloodGroup = _text('bloodGroup');
    return ListTile(
      contentPadding: const EdgeInsets.symmetric(horizontal: 16, vertical: 6),
      leading: CircleAvatar(
        backgroundColor: AppColors.primaryLight,
        child: Text(name.isEmpty ? '?' : name[0].toUpperCase(), style: const TextStyle(color: AppColors.primary, fontWeight: FontWeight.w700)),
      ),
      title: Text(name, style: const TextStyle(fontWeight: FontWeight.w600, fontSize: 14)),
      subtitle: Text(
        '${_text('studentId')} - Roll ${_text('rollNo')} - ${bloodGroup.isEmpty ? 'Blood group pending' : bloodGroup}',
        maxLines: 2,
        overflow: TextOverflow.ellipsis,
        style: const TextStyle(color: AppColors.muted, fontSize: 12),
      ),
      trailing: Wrap(
        direction: Axis.vertical,
        spacing: 4,
        crossAxisAlignment: WrapCrossAlignment.end,
        children: [
          _Badge(status, status == 'Active' ? AppColors.success : AppColors.warning),
          _Badge(fees, fees == 'Paid' || fees == 'paid' ? AppColors.success : AppColors.warning),
        ],
      ),
    );
  }
}

class _Badge extends StatelessWidget {
  final String text;
  final Color color;

  const _Badge(this.text, this.color);

  @override
  Widget build(BuildContext context) {
    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 2),
      decoration: BoxDecoration(color: color.withValues(alpha: 0.1), borderRadius: BorderRadius.circular(6)),
      child: Text(text, style: TextStyle(fontSize: 10, fontWeight: FontWeight.w600, color: color)),
    );
  }
}

class _EmptyState extends StatelessWidget {
  final IconData icon;
  final String title;
  final String actionLabel;
  final VoidCallback onAction;

  const _EmptyState({
    required this.icon,
    required this.title,
    required this.actionLabel,
    required this.onAction,
  });

  @override
  Widget build(BuildContext context) {
    return Center(
      child: Padding(
        padding: const EdgeInsets.all(24),
        child: Column(
          mainAxisSize: MainAxisSize.min,
          children: [
            Icon(icon, color: AppColors.muted, size: 36),
            const SizedBox(height: 12),
            Text(title, textAlign: TextAlign.center, style: const TextStyle(color: AppColors.muted)),
            const SizedBox(height: 12),
            OutlinedButton(onPressed: onAction, child: Text(actionLabel)),
          ],
        ),
      ),
    );
  }
}
