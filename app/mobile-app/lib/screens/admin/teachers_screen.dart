import 'package:flutter/material.dart';
import '../../core/theme.dart';

class TeachersScreen extends StatelessWidget {
  const TeachersScreen({super.key});

  static final _teachers = [
    {'name': 'Sarah Johnson', 'subject': 'Mathematics', 'rating': '4.8', 'classes': '6', 'status': 'Active'},
    {'name': 'Michael Brown', 'subject': 'Physics', 'rating': '4.6', 'classes': '5', 'status': 'Active'},
    {'name': 'Emily Davis', 'subject': 'English', 'rating': '4.9', 'classes': '7', 'status': 'Active'},
    {'name': 'Daniel Kim', 'subject': 'Chemistry', 'rating': '4.5', 'classes': '4', 'status': 'On Leave'},
    {'name': 'Lisa Anderson', 'subject': 'Biology', 'rating': '4.7', 'classes': '5', 'status': 'Active'},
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
              Text('Teachers', style: Theme.of(context).textTheme.headlineSmall?.copyWith(fontWeight: FontWeight.w700)),
              FilledButton.icon(onPressed: () {}, icon: const Icon(Icons.add, size: 18), label: const Text('Add')),
            ],
          ),
        ),
        Expanded(
          child: ListView.builder(
            padding: const EdgeInsets.symmetric(horizontal: 16),
            itemCount: _teachers.length,
            itemBuilder: (_, i) {
              final t = _teachers[i];
              return Card(
                margin: const EdgeInsets.only(bottom: 10),
                child: Padding(
                  padding: const EdgeInsets.all(16),
                  child: Row(
                    children: [
                      CircleAvatar(
                        radius: 24,
                        backgroundColor: const Color(0xFF8B5CF6).withValues(alpha: 0.1),
                        child: Text(t['name']![0], style: const TextStyle(color: Color(0xFF8B5CF6), fontWeight: FontWeight.w700, fontSize: 18)),
                      ),
                      const SizedBox(width: 14),
                      Expanded(
                        child: Column(
                          crossAxisAlignment: CrossAxisAlignment.start,
                          children: [
                            Text(t['name']!, style: const TextStyle(fontWeight: FontWeight.w600, fontSize: 15)),
                            const SizedBox(height: 2),
                            Text(t['subject']!, style: const TextStyle(color: AppColors.muted, fontSize: 13)),
                            const SizedBox(height: 6),
                            Row(
                              children: [
                                const Icon(Icons.star, size: 14, color: AppColors.warning),
                                const SizedBox(width: 4),
                                Text(t['rating']!, style: const TextStyle(fontSize: 12, fontWeight: FontWeight.w600)),
                                const SizedBox(width: 12),
                                Text('${t['classes']} classes', style: const TextStyle(fontSize: 12, color: AppColors.muted)),
                              ],
                            ),
                          ],
                        ),
                      ),
                      Container(
                        padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 4),
                        decoration: BoxDecoration(
                          color: (t['status'] == 'Active' ? AppColors.success : AppColors.warning).withValues(alpha: 0.1),
                          borderRadius: BorderRadius.circular(6),
                        ),
                        child: Text(t['status']!, style: TextStyle(fontSize: 11, fontWeight: FontWeight.w600, color: t['status'] == 'Active' ? AppColors.success : AppColors.warning)),
                      ),
                    ],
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
