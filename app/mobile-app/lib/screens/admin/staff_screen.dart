import 'package:flutter/material.dart';
import '../../core/theme.dart';

class StaffScreen extends StatelessWidget {
  const StaffScreen({super.key});

  static final _staff = [
    {'name': 'Robert Wilson', 'role': 'Lab Assistant', 'dept': 'Science', 'status': 'Active'},
    {'name': 'Maria Garcia', 'role': 'Librarian', 'dept': 'Library', 'status': 'Active'},
    {'name': 'James Brown', 'role': 'IT Support', 'dept': 'Technology', 'status': 'On Leave'},
    {'name': 'Linda Chen', 'role': 'Receptionist', 'dept': 'Admin', 'status': 'Active'},
    {'name': 'Ahmed Hassan', 'role': 'Security', 'dept': 'Operations', 'status': 'Active'},
    {'name': 'Susan Park', 'role': 'Nurse', 'dept': 'Health', 'status': 'Active'},
  ];

  @override
  Widget build(BuildContext context) {
    return Column(
      children: [
        Padding(
          padding: const EdgeInsets.all(16),
          child: Row(
            mainAxisAlignment: MainAxisAlignment.spaceBetween,
            children: [
              Text('Staff', style: Theme.of(context).textTheme.headlineSmall?.copyWith(fontWeight: FontWeight.w700)),
              FilledButton.icon(onPressed: () {}, icon: const Icon(Icons.add, size: 18), label: const Text('Add')),
            ],
          ),
        ),
        Expanded(
          child: ListView.builder(
            padding: const EdgeInsets.symmetric(horizontal: 16),
            itemCount: _staff.length,
            itemBuilder: (_, i) {
              final s = _staff[i];
              return Card(
                margin: const EdgeInsets.only(bottom: 10),
                child: ListTile(
                  contentPadding: const EdgeInsets.symmetric(horizontal: 16, vertical: 8),
                  leading: CircleAvatar(
                    backgroundColor: const Color(0xFFEC4899).withValues(alpha: 0.1),
                    child: const Icon(Icons.engineering, color: Color(0xFFEC4899), size: 20),
                  ),
                  title: Text(s['name']!, style: const TextStyle(fontWeight: FontWeight.w600, fontSize: 14)),
                  subtitle: Text('${s['role']} - ${s['dept']}', style: const TextStyle(color: AppColors.muted, fontSize: 12)),
                  trailing: Container(
                    padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 4),
                    decoration: BoxDecoration(
                      color: (s['status'] == 'Active' ? AppColors.success : AppColors.warning).withValues(alpha: 0.1),
                      borderRadius: BorderRadius.circular(6),
                    ),
                    child: Text(s['status']!, style: TextStyle(fontSize: 11, fontWeight: FontWeight.w600, color: s['status'] == 'Active' ? AppColors.success : AppColors.warning)),
                  ),
                ),
              );
            },
          ),
        ),
      ],
    );
  }
}
