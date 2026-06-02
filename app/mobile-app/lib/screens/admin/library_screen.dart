import 'package:flutter/material.dart';
import '../../core/theme.dart';

class LibraryScreen extends StatelessWidget {
  const LibraryScreen({super.key});

  static final _books = [
    {'title': 'Introduction to Physics', 'author': 'Dr. Richard Feynman', 'cat': 'Science', 'avail': '8/12', 'status': 'Available'},
    {'title': 'World History Vol. 1', 'author': 'Howard Zinn', 'cat': 'History', 'avail': '2/8', 'status': 'Low Stock'},
    {'title': 'Calculus Made Easy', 'author': 'S. Thompson', 'cat': 'Math', 'avail': '15/15', 'status': 'Available'},
    {'title': 'English Literature', 'author': 'Jane Austen', 'cat': 'Literature', 'avail': '0/10', 'status': 'Unavailable'},
    {'title': 'CS Basics', 'author': 'Donald Knuth', 'cat': 'Tech', 'avail': '4/6', 'status': 'Available'},
  ];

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
                mainAxisAlignment: MainAxisAlignment.spaceBetween,
                children: [
                  Text('Library', style: Theme.of(context).textTheme.headlineSmall?.copyWith(fontWeight: FontWeight.w700)),
                  FilledButton.icon(onPressed: () {}, icon: const Icon(Icons.add, size: 18), label: const Text('Add Book')),
                ],
              ),
              const SizedBox(height: 12),
              const Row(
                children: [
                  _QuickStat(Icons.menu_book, '2,450', 'Total', AppColors.primary),
                  SizedBox(width: 8),
                  _QuickStat(Icons.bookmark_added, '340', 'Issued', AppColors.warning),
                  SizedBox(width: 8),
                  _QuickStat(Icons.warning_amber, '18', 'Overdue', AppColors.destructive),
                ],
              ),
              const SizedBox(height: 12),
              const TextField(decoration: InputDecoration(hintText: 'Search books...', prefixIcon: Icon(Icons.search, size: 20))),
            ],
          ),
        ),
        Expanded(
          child: ListView.builder(
            padding: const EdgeInsets.symmetric(horizontal: 16),
            itemCount: _books.length,
            itemBuilder: (_, i) {
              final b = _books[i];
              final statusColor = b['status'] == 'Available' ? AppColors.success : b['status'] == 'Unavailable' ? AppColors.destructive : AppColors.warning;
              return Card(
                margin: const EdgeInsets.only(bottom: 10),
                child: ListTile(
                  contentPadding: const EdgeInsets.symmetric(horizontal: 16, vertical: 8),
                  leading: Container(
                    width: 44, height: 44,
                    decoration: BoxDecoration(color: AppColors.primaryLight, borderRadius: BorderRadius.circular(8)),
                    child: const Icon(Icons.menu_book, color: AppColors.primary, size: 22),
                  ),
                  title: Text(b['title']!, style: const TextStyle(fontWeight: FontWeight.w600, fontSize: 14)),
                  subtitle: Text('${b['author']} - ${b['cat']}', style: const TextStyle(color: AppColors.muted, fontSize: 12)),
                  trailing: Column(
                    mainAxisAlignment: MainAxisAlignment.center,
                    crossAxisAlignment: CrossAxisAlignment.end,
                    children: [
                      Container(
                        padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 2),
                        decoration: BoxDecoration(color: statusColor.withValues(alpha: 0.1), borderRadius: BorderRadius.circular(6)),
                        child: Text(b['status']!, style: TextStyle(fontSize: 10, fontWeight: FontWeight.w600, color: statusColor)),
                      ),
                      const SizedBox(height: 4),
                      Text(b['avail']!, style: const TextStyle(fontSize: 11, color: AppColors.muted)),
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

class _QuickStat extends StatelessWidget {
  final IconData icon;
  final String value, label;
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
