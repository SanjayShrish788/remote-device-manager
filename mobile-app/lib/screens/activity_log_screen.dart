import 'package:flutter/material.dart';

import '../models/activity_log.dart';
import '../services/app_config.dart';
import '../services/firestore_service.dart';
import '../utils/relative_time.dart';

class ActivityLogScreen extends StatelessWidget {
  const ActivityLogScreen({super.key});

  IconData _iconFor(String action) {
    switch (action) {
      case 'shutdown':
        return Icons.power_settings_new;
      case 'restart':
        return Icons.restart_alt;
      case 'sleep':
        return Icons.bedtime;
      case 'lock':
        return Icons.lock;
      default:
        return Icons.bolt;
    }
  }

  @override
  Widget build(BuildContext context) {
    final firestoreService = FirestoreService();

    return Scaffold(
      appBar: AppBar(title: const Text('Activity Log')),
      body: StreamBuilder<List<ActivityLog>>(
        stream: firestoreService.watchActivityLogs(kDeviceId),
        builder: (context, snapshot) {
          if (snapshot.connectionState == ConnectionState.waiting) {
            return const Center(child: CircularProgressIndicator());
          }

          if (snapshot.hasError) {
            return Center(
              child: Padding(
                padding: const EdgeInsets.all(24),
                child: Text(
                  'Could not load activity log:\n${snapshot.error}',
                  textAlign: TextAlign.center,
                  style: const TextStyle(color: Colors.red),
                ),
              ),
            );
          }

          final logs = snapshot.data ?? [];
          if (logs.isEmpty) {
            return const Center(
              child: Padding(
                padding: EdgeInsets.all(24),
                child: Text(
                  'No activity yet. Actions you send will show up here once '
                  'the agent processes them.',
                  textAlign: TextAlign.center,
                ),
              ),
            );
          }

          return ListView.separated(
            itemCount: logs.length,
            separatorBuilder: (_, _) => const Divider(height: 1),
            itemBuilder: (context, index) {
              final log = logs[index];
              return ListTile(
                leading: Icon(
                  _iconFor(log.action),
                  color: log.succeeded ? Colors.green : Colors.red,
                ),
                title: Text(
                  '${log.action} - ${log.succeeded ? "succeeded" : "failed"}',
                ),
                subtitle: log.details != null ? Text(log.details!) : null,
                trailing: Text(formatRelativeTime(log.timestamp)),
              );
            },
          );
        },
      ),
    );
  }
}
