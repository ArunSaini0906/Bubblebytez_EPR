import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../../core/theme.dart';
import '../../providers/auth_provider.dart';
import '../../services/api_client.dart';

class ChatbotScreen extends StatefulWidget {
  const ChatbotScreen({super.key});

  @override
  State<ChatbotScreen> createState() => _ChatbotScreenState();
}

class _ChatbotScreenState extends State<ChatbotScreen> {
  final _controller = TextEditingController();
  final List<Map<String, String>> _messages = [];
  bool _loading = false;

  Future<void> _send() async {
    final query = _controller.text.trim();
    if (query.isEmpty) return;

    setState(() {
      _messages.add({'role': 'You', 'text': query});
      _controller.clear();
      _loading = true;
    });

    try {
      final token = context.read<AuthProvider>().token;
      final result = await ApiClient.assistant(token, query);
      final reply = result['reply'];
      final suggestions = (result['suggestions'] as List<dynamic>?)?.join(', ') ?? '';
      if (mounted) {
        setState(() {
          _messages.add({'role': 'Bubblebytez', 'text': '$reply${suggestions.isEmpty ? '' : '\n\nSuggestions: $suggestions'}'});
        });
      }
    } catch (error) {
      if (mounted) {
        setState(() {
          _messages.add({'role': 'Bubblebytez', 'text': error.toString().replaceFirst('Exception: ', '')});
        });
      }
    } finally {
      if (mounted) setState(() => _loading = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    return Column(
      children: [
        Padding(
          padding: const EdgeInsets.all(16),
          child: Align(
            alignment: Alignment.centerLeft,
            child: Text('AI Assistant', style: Theme.of(context).textTheme.headlineSmall?.copyWith(fontWeight: FontWeight.w700)),
          ),
        ),
        Expanded(
          child: ListView.builder(
            padding: const EdgeInsets.symmetric(horizontal: 16),
            itemCount: _messages.length,
            itemBuilder: (_, index) {
              final message = _messages[index];
              final mine = message['role'] == 'You';
              return Align(
                alignment: mine ? Alignment.centerRight : Alignment.centerLeft,
                child: Container(
                  margin: const EdgeInsets.only(bottom: 10),
                  padding: const EdgeInsets.all(12),
                  constraints: const BoxConstraints(maxWidth: 320),
                  decoration: BoxDecoration(
                    color: mine ? AppColors.primary : AppColors.inputBg,
                    borderRadius: BorderRadius.circular(12),
                  ),
                  child: Text(
                    message['text'] ?? '',
                    style: TextStyle(color: mine ? Colors.white : AppColors.foreground, fontSize: 13),
                  ),
                ),
              );
            },
          ),
        ),
        if (_loading) const LinearProgressIndicator(minHeight: 2),
        SafeArea(
          top: false,
          child: Padding(
            padding: const EdgeInsets.all(12),
            child: Row(
              children: [
                Expanded(
                  child: TextField(
                    controller: _controller,
                    decoration: const InputDecoration(hintText: 'Ask your role-aware ERP assistant'),
                    onSubmitted: (_) => _send(),
                  ),
                ),
                const SizedBox(width: 8),
                FilledButton(onPressed: _loading ? null : _send, child: const Icon(Icons.send)),
              ],
            ),
          ),
        ),
      ],
    );
  }

  @override
  void dispose() {
    _controller.dispose();
    super.dispose();
  }
}
